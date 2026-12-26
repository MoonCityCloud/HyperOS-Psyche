# SPDX-License-Identifier: Apache-2.0
"""Offline extraction of the four framework partitions in the pinned full OTA."""
import bz2
import hashlib
import json
import lzma
from pathlib import Path
import struct
import zipfile
from concurrent.futures import ThreadPoolExecutor

LOCK = json.loads((Path(__file__).resolve().parents[1]/'configs/donor.json').read_text())

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def fields(raw):
    pos, out = 0, {}
    def var():
        nonlocal pos
        n = 0
        for shift in range(0,70,7):
            byte = raw[pos]
            pos += 1
            n |= (byte & 127) << shift
            if byte < 128:
                return n
        raise ValueError("invalid varint")
    while pos < len(raw):
        key = var()
        wire = key & 7
        if wire == 0:
            value = var()
        else:
            require(wire in (1,2,5),"unsupported protobuf field")
            size = var() if wire == 2 else (8 if wire == 1 else 4)
            value = raw[pos:pos+size]
            pos += size
            require(len(value)==size,"truncated field")
        out.setdefault(key >> 3, []).append(value)
    return out

def extract(ota, out):
    ota, out = Path(ota), Path(out)
    with ota.open("rb") as f:
        require(hashlib.file_digest(f,"sha256").hexdigest()==LOCK["sha256"],"not the supported venice OTA")
    with zipfile.ZipFile(ota) as z:
        item = z.getinfo("payload.bin")
        require(item.compress_type==0,"compressed payload")
        z.fp.seek(item.header_offset)
        start = item.header_offset + 30 + sum(struct.unpack_from("<HH",z.fp.read(30),26))
        z.fp.seek(start)
        magic,ver,n,sign=struct.unpack(">4sQQI",z.fp.read(24))
        require(magic==b"CrAU" and ver==2 and n<16777216,"wrong payload")
        m=fields(z.fp.read(n))
        require(m.get(3,[4096])==[4096],"block size")
        data=start+24+n+sign
    parts={p[1][0].decode():p for p in map(fields,m[13])}
    out.mkdir(parents=True,exist_ok=False)
    def decode(op):
        begin,end,offset,length,typ,expected = op
        with ota.open("rb") as f:
            f.seek(data+offset)
            b=f.read(length)
        require(len(b)==length and hashlib.sha256(b).digest()==expected,"operation hash")
        raw={0:lambda x:x,1:bz2.decompress,8:lzma.decompress}[typ](b)
        require(len(raw)==end-begin,"extent length")
        return raw
    for name, expected in LOCK["upper"].items():
        p=parts[name]
        info=fields(p[7][0])
        require(info[2][0].hex()==expected,name)
        jobs=[]
        for op in map(fields,p[8]):
            require(len(op[6])==1,"multiple extents")
            ext=fields(op[6][0])
            a=ext.get(1,[0])[0]*4096
            jobs.append((a,a+ext[2][0]*4096,op.get(2,[0])[0],op[3][0],op.get(1,[0])[0],op[8][0]))
        jobs.sort()
        h=hashlib.sha256()
        tmp=out/(name+".part")
        with tmp.open("xb") as w, ThreadPoolExecutor(4) as pool:
            for i in range(0,len(jobs),12):
                chunk=jobs[i:i+12]
                for op,buf in zip(chunk,pool.map(decode,chunk)):
                    require(w.tell()==op[0],"gap or overlap")
                    w.write(buf)
                    h.update(buf)
            require(w.tell()==info[1][0] and h.hexdigest()==expected,name+" digest")
        tmp.rename(out/(name+".img"))
        print(name,h.hexdigest(),flush=True)

if __name__=="__main__":
    import sys
    extract(*sys.argv[1:])
