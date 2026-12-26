# SPDX-License-Identifier: Apache-2.0
# port52.py | Python 3.11+ | offline | no device commands
import sys, os, re, json, hashlib, struct, subprocess, zipfile, stat
from pathlib import Path as P
from contextlib import contextmanager, nullcontext

BASE = "e5dff4ebb50229dcde5b860dfbbeba1a5a4ae0d0cb4e19074d1259faebb9b056"
VERSION = "OS4.0.100.1.XLDCNXM Beta"
LP = {"mi_ext":(1048576,181817344),"odm":(183500800,35651584),
      "product":(219152384,5027811328),"system":(5247074304,977866752),
      "system_ext":(6225395712,816181248),"vendor":(7042236416,1658847232)}
UP = ("mi_ext","product","system","system_ext")
HW = ("boot","dtbo","vendor_boot","odm","vendor")
SB = 9126805504
ENTRY = "META-INF/com/google/android/update-binary"
META = "META-INF/com/android/metadata"
C_HASH = "fd0a7a62b515a36bcf493a119b9397c3f92748f5bfa51ea9909c1465a388bd41"
BLOCK = 4 << 20
def need(ok, why):
    if not ok: raise ValueError(why)

def sha(path):
    with P(path).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def movebytes(src,dst,size,zeros=False):
    digest = hashlib.sha256()
    while size:
        data = src.read(min(BLOCK,size))
        need(data,"short input")
        if zeros: need(data.count(0)==len(data),"unexpected LP gap data")
        if dst is not None: need(dst.write(data)==len(data),"short write")
        digest.update(data)
        size -= len(data)
    return digest.hexdigest()

def localoff(z,item):
    z.fp.seek(item.header_offset)
    h=z.fp.read(30)
    need(h[:4]==b"PK\x03\x04" and item.compress_type==0 and item.flag_bits==0,"not raw")
    a,b=struct.unpack_from("<HH",h,26)
    need(z.fp.read(a)==item.filename.encode("ascii"),"local name mismatch")
    return item.header_offset+30+a+b

def image(name): return "images/"+name.removesuffix("_a")+".img"

@contextmanager
def template(path):
    with P(path).open("rb") as f:
        need(hashlib.file_digest(f,"sha256").hexdigest()==BASE,"need the exact ENG52 FULL ZIP")
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            ps=z.read("install.ps1").decode("utf-8-sig")
            i=ps.index("[",ps.index("$layout = ConvertFrom-Json"))
            j=ps.index("\r\n'@",i)
            rows=json.loads(ps[i:j])
            need(len(rows)==23 and rows[-1][:3]==["super",961762829,SB],"wrong reference layout")
            for name,offset,n,_ in rows:
                item=z.getinfo(image(name))
                need(item.file_size==n and localoff(z,item)==offset,name)
            yield z,rows,ps,i,j

def split(ref,out):
    out=P(out)
    with template(ref) as (z,rows,*_):
        out.mkdir(parents=True,exist_ok=False)
        f=z.fp
        for name,off,n,want in rows[17:22]:
            f.seek(off)
            with (out/P(image(name)).name).open("xb") as fw:
                need(movebytes(f,fw,n)==want,name)
        start=rows[-1][1]
        for name,(off,n) in LP.items():
            f.seek(start+off)
            with (out/(name+".img")).open("xb") as fw:
                print(name,n,movebytes(f,fw,n),flush=True)
        rec={p.name:[p.stat().st_size,sha(p)] for p in sorted(out.glob("*.img"))}
        (out/"base.json").write_text(json.dumps(rec,indent=2),encoding="utf8")

def scan(root):
    need(os.name=="posix" and hasattr(os,"listxattr"),"use Linux mounts with xattrs")
    root=P(root)
    items={}
    def visit(path):
        s=path.lstat()
        val=None
        if stat.S_ISREG(s.st_mode): val=sha(path)
        elif stat.S_ISLNK(s.st_mode): val=os.readlink(path)
        elif not stat.S_ISDIR(s.st_mode): raise ValueError(str(path))
        xs={k:os.getxattr(path,k,follow_symlinks=False).hex()
            for k in os.listxattr(path,follow_symlinks=False)}
        items[path.relative_to(root).as_posix()]=[s.st_mode,s.st_uid,s.st_gid,xs,val]
        if stat.S_ISDIR(s.st_mode):
            for c in sorted(path.iterdir()): visit(c)
    for name in UP:
        d=root/name
        need(d.is_dir() and not d.is_symlink() and any(d.iterdir()),str(d))
        visit(d)
    return items

def plan(old,port,new,output):
    a,b,c=map(scan,(old,port,new))
    diff={}
    for k in sorted(set(a)|set(b)|set(c)):
        x,y,z=a.get(k),b.get(k),c.get(k)
        if y==x or y==z: continue
        op=("conflict" if z!=x else "remove" if y is None
            else "add" if x is None else "modify")
        diff[k]={"op":op,"old":x,"port":y,"new":z}
    with P(output).open("x",encoding="utf8") as f:
        json.dump(diff,f,indent=2,ensure_ascii=True)
    print("review",len(diff),"conflicts",sum(v["op"]=="conflict" for v in diff.values()))

# Only for this exact 12X hardware baseline; firmware and all five HW images stay pinned.
LOCK = {
 "boot":"98112d9aabe724c4dec7ca6c2c2c320af56054060c5e65a06f8aa941852f5822",
 "vendor_boot":"9fc1ba4fedbd14b6e210b697836e8e32eb841f25c87b71b19ed9ccff3804c276",
 "dtbo":"a58d4e780448ef6a7aade704d4e27b993e8e7d9863175ef4002d614a7c15b1e9",
 "odm":"3f7ba97714b74d77169f36eba91ce527a930ea260917068f2722e43701877fe4",
 "vendor":"49b78f1ecc032168ed4e4b8590817ef71f6f62d65a5424f8f69b2bdb0c927e2d"}
REFKEY="81f0e665ccbdbc9eeb52f83f375250828fc3f897da0931fa7665d29ce0df9c57"

def check_chain(src,tool,trust,work):
    def avb(*args):
        return subprocess.check_output([sys.executable,tool,*args],text=True,cwd=work)
    files={k:src/(k+".img") for k in HW+UP+("vbmeta","vbmeta_system")}
    for k,p in files.items():
        need(p.is_file() and not p.is_symlink(),k)
        if k in LP: need(p.stat().st_size==LP[k][1],k+" partition size")
    hashes={k:sha(p) for k,p in files.items()}
    for k in HW: need(hashes[k]==LOCK[k],k+" hardware baseline changed")
    for k,want in (("vbmeta_system",UP),("vbmeta",HW+("vbmeta_system",))):
        p=files[k]
        b=p.read_bytes()
        need(len(b)==131072 and b[:4]==b"AVB0",k)
        start=256+struct.unpack_from(">Q",b,12)[0]
        off,n=struct.unpack_from(">QQ",b,64)
        pub=b[start+off:start+off+n]
        need(n==len(pub)==1032 and hashlib.sha256(pub).hexdigest()==trust,"untrusted key")
        rb,flags,loc=struct.unpack_from(">QII",b,112)
        need(flags==loc==0 and rb>=(1685577600 if k=="vbmeta_system" else 0),"AVB header")
        desc=avb("info_image","--image",p)
        names=re.findall(r"Partition Name:\s+(\S+)",desc)
        need(sorted(names)==sorted(want) and "SHA256_RSA4096" in desc,"AVB descriptors")
        need(not re.search(r"Flags:\s+[1-9]",desc),"AVB flags")
        if k=="vbmeta_system":
            (work/"system.avbpubkey").write_bytes(pub)
            avb("verify_image","--image",p)
        else:
            avb("verify_image","--image",p,"--expected_chain_partition",
                "vbmeta_system:1:system.avbpubkey")
    digest=avb("calculate_vbmeta_digest","--image",files["vbmeta"],
               "--hash_algorithm","sha256").strip()
    need(re.fullmatch("[0-9a-f]{64}",digest),"AVB digest")
    print("AVB",digest,flush=True)
    return hashes,digest

def build_native(work,cfile,clang,rows,tag,version):
    h=''.join('{"%s",%dULL,%dULL,"%s"},\n'%tuple(r) for r in rows)
    (work/"parts.h").write_bytes(h.encode("ascii"))
    c=P(cfile).read_bytes().replace(b"\r\n",b"\n")
    need(hashlib.sha256(c).hexdigest()==C_HASH,"wrong install.c revision")
    c=c.replace(b"ENG52 FULL",(tag+" FULL").encode()).replace(VERSION.encode(),version.encode())
    (work/"install.c").write_bytes(c)
    subprocess.run([clang,"--target=aarch64-linux-android30","-static","-O3","-s",
        "-Wall","-Werror","-ffunction-sections","-Wl,--gc-sections",
        "-Wl,-z,max-page-size=16384",str(work/"install.c"),"-o",str(work/"update-binary")],
        check=True)
    elf=(work/"update-binary").read_bytes()
    need(elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",elf,18)[0]==183,"not ARM64")
    return elf

def bundle(ref,src,out,tool,trust,cfile,clang,tag,version,readme,*,kit=None,layout=None,extras=None):
    need(re.fullmatch(r"ENG[0-9]{2,5}",tag),"tag")
    need(re.fullmatch(r"OS4\.0\.[0-9]{1,5}\.[0-9]{1,4}\.XLDCNXM( Beta)?",version),"version")
    notes=P(readme).read_bytes()
    if kit:
        notes=notes.decode("utf-8-sig").replace("\r\n","\n").replace("\n","\r\n").encode("utf-8-sig")
    need(tag in notes.decode("utf-8-sig") and version.encode() in notes,"write a matching README")
    work=P(out).resolve()
    src=P(src).resolve()
    work.mkdir(parents=True,exist_ok=False)
    hashes,digest=check_chain(src,P(tool).resolve(),trust,work)
    if tag=="ENG52":
        need(version==VERSION and trust==REFKEY and
             digest=="a6aa82e179c2181b4b2a2c3eb9dad753deb8b0ab8e6555509a130a2c2e50dc6d",
             "reserved reference build")
    else:
        need(digest!="a6aa82e179c2181b4b2a2c3eb9dad753deb8b0ab8e6555509a130a2c2e50dc6d",
             "refusing to relabel an unchanged build")
    tmp=work/"build.partial"
    source=nullcontext((None,*layout)) if kit else template(ref)
    with source as (z,rows,ps,i,j), zipfile.ZipFile(tmp,"x",allowZip64=True) as dest:
        def gap(w,cursor,size):
            if kit:
                while size:
                    n=min(size,BLOCK)
                    need(w.write(bytes(n))==n,"gap write")
                    size-=n
            else:
                z.fp.seek(offset+cursor)
                movebytes(z.fp,w,size,True)
        original=[row[:] for row in rows]
        for idx,(name,offset,n,old) in enumerate(original):
            item=zipfile.ZipInfo(image(name),(2026,12,26,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            with dest.open(item,"w",force_zip64=True) as w:
                pos=dest.fp.tell()
                if idx<17:
                    if kit:
                        with (kit/image(name)).open("rb") as f:
                            h=movebytes(f,w,n)
                            need(not f.read(1),name)
                    else:
                        z.fp.seek(offset)
                        h=movebytes(z.fp,w,n)
                    need(h==old,name)
                elif name!="super":
                    k=name.removesuffix("_a")
                    with (src/(k+".img")).open("rb") as f:
                        h=movebytes(f,w,n)
                        need(not f.read(1) and h==hashes[k],name)
                else:
                    if kit:
                        with (kit/"super.header").open("rb") as f:
                            header=movebytes(f,w,1048576)
                            need(header=="bb7c1cf2dd1b930a0b9d4187922cdb5f4067f2f65ef7c502870c7dd463c826f9","LP metadata")
                    else:
                        z.fp.seek(offset)
                        movebytes(z.fp,w,1048576)
                    cursor=1048576
                    for k,(at,size) in LP.items():
                        need(at>=cursor and at+size<=n,k)
                        gap(w,cursor,at-cursor)
                        with (src/(k+".img")).open("rb") as f:
                            need(movebytes(f,w,size)==hashes[k] and not f.read(1),k)
                        cursor=at+size
                    gap(w,cursor,n-cursor)
            need(item.file_size==item.compress_size==n and pos==offset,name+" layout")
            if name=="super":
                dest.fp.flush()
                with tmp.open("rb") as f:
                    f.seek(pos)
                    h=movebytes(f,None,n)
            rows[idx]=[name,pos,n,h]
        if tag=="ENG52": need(rows==original,"baseline round-trip failed")
        elf=build_native(work,cfile,clang,rows,tag,version)
        ps=ps[:i]+json.dumps(rows,indent=1).replace("\n","\r\n")+ps[j:]
        ps=ps.replace("ENG52 FULL",tag+" FULL").replace(VERSION,version)
        sums=''.join(h+'  '+image(k)+'\n' for k,off,n,h in rows).encode()
        edits={ENTRY:elf,"SHA256SUMS.txt":sums,"README.txt":notes,
               "install.ps1":ps.encode("utf-8-sig")}
        if not kit:
            extras=((name,z.read(name)) for name in z.namelist() if not name.startswith("images/"))
        for name,raw in extras:
            if name==META: edits[name]=raw.replace(VERSION.encode(),version.encode())
            raw=edits.get(name,raw)
            copy=zipfile.ZipInfo(name,(2026,12,26,0,0,0))
            copy.create_system=3
            copy.external_attr=(0o100755 if name==ENTRY else 0o100644)<<16
            dest.writestr(copy,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(tmp) as z:
        need(len(set(z.namelist()))==len(z.infolist())==37,"member count")
        for k,off,n,h in rows:
            item=z.getinfo(image(k))
            need(item.file_size==item.compress_size==n and localoff(z,item)==off,k)
            with z.open(item) as r:
                need(movebytes(r,None,n)==h and not r.read(1),k)
        for k,v in edits.items(): need(z.read(k)==v,k)
        for k in z.namelist():
            if not k.startswith("images/"): z.read(k)
    if tag=="ENG52": need(sha(tmp)==BASE,"reference ZIP differs; check toolchain and metadata")
    (work/"layout.json").write_text(json.dumps(rows,indent=2),encoding="ascii")
    (work/"images.json").write_text(json.dumps(hashes,indent=2),encoding="ascii")
    result=work/("psyche_CN_A_"+tag+"_FULL_CANDIDATE.zip")
    need(not result.exists(),"existing result")
    tmp.rename(result)
    (work/"SHA256.txt").write_text(sha(result)+"  "+result.name+"\n",encoding="ascii")
    print(result)

if __name__=="__main__":
    {"split":split,"plan":plan,"bundle":bundle}[sys.argv[1]](*sys.argv[2:])
