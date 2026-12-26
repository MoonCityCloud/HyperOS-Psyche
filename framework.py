# SPDX-License-Identifier: Apache-2.0
"""Rebuild the four ENG52 logical images using stock venice EROFS and a local BSP."""
import argparse
import hashlib
import json
from pathlib import Path as P
import shutil
import stat
import struct
import subprocess
import sys

from build import KIT, ROOT, TOOLS
from port52 import need, sha, HW, UP, LP, movebytes
from tools.donor import LOCK
from tools.erofs import FS, align, area, h, u

PLAN=json.loads((ROOT/"configs/upper.json").read_text())
CAMERA="priv-app/MiuiCam12X/MiuiCam12X.apk"
STOCK="priv-app/MiuiCamera/MiuiCamera.apk"
JAR="framework/psyche68.jar"
LEGACY="framework/psyche-camera-compat.jar"
OPT="etc/permissions/miui-cameraopt.xml"
RC="etc/init/init.launch_boost.rc"
REM="etc/removable_apk_info.xml"
COMPAT="etc/permissions/psyche-camera-compat.xml"
MOVE="data-app/MIUIScreenRecorder"
TARGET="app/MIUIScreenRecorder"

def digest(b):
    return hashlib.sha256(b).hexdigest()

def checksum(b):
    # EROFS superblock CRC32C with a zeroed checksum field.
    crc=0xffffffff
    for v in b[1024:1028]+bytes(4)+b[1032:4096]:
        crc ^= v
        for i in range(8):
            crc=(crc>>1) ^ (0x82f63b78 if crc&1 else 0)
    return crc

def external():
    for name,plan in PLAN.items():
        for path,want in plan["files"].items():
            if path.endswith("/build.prop") or path in (CAMERA,JAR,LEGACY,OPT,RC,REM,COMPAT):
                continue
            yield name,path,want

def export(base, dest):
    """Export only the externally supplied board inputs. No donor or personal files."""
    dest.mkdir(parents=True,exist_ok=False)
    for n in HW+UP+("vbmeta","vbmeta_system"):
        src=base/(n+".img")
        need(sha(src)==KIT["images"][src.name][1],n)
        if n in UP:
            f=FS(src)
            for part,key,want in external():
                if part!=n: continue
                data=f.tbl[key].read()
                need(digest(data)==want,key)
                dst=dest/"files"/n/key
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes(data)
            f.b.close()
        else:
            d=dest/("reference" if n.startswith("vbmeta") else "hardware")
            d.mkdir(exist_ok=True)
            shutil.copyfile(src,d/src.name)
    print("Board inputs",len(list(external())),"files and 5 hardware images; 2 reference signatures")

def source_camera(donor, dest):
    path=donor/"product.img"
    need(sha(path)==LOCK["upper"]["product"],"product.img")
    f=FS(path)
    data=f.tbl[STOCK].read()
    need(digest(data)==PLAN["product"]["files"][CAMERA],STOCK)
    with dest.open("xb") as w: w.write(data)
    f.b.close()

def properties(raw, name):
    rule=json.loads((ROOT/"configs/properties.json").read_text())[name]
    lines=[]
    seen=set()
    for line in raw.decode().splitlines():
        if line.startswith("#") or "=" not in line:
            lines.append(line)
            continue
        k,_,v=line.partition("=")
        k=k.strip()
        if k in seen or k in rule["remove"]: continue
        seen.add(k)
        lines.append(k+"="+rule["set"].get(k,v))
    lines.extend(k+"="+rule["set"][k] for k in rule["append"])
    return ("\n".join(lines)+"\n").encode()

def materialize(name, key, fs, board, jar):
    if key.endswith("/build.prop"): return properties(fs.tbl[key].read(),name)
    if key==JAR: return jar.read_bytes()
    if key==LEGACY: return (jar.parent/P(LEGACY).name).read_bytes()
    if key==CAMERA: return fs.tbl[STOCK].read()
    if key==COMPAT:
        return (b'<permissions>\n    <library name="libcamera_ispinterface_jni.xiaomi.so" '
                b'file="/product/framework/psyche-camera-compat.jar" />\n</permissions>\n')
    if key==REM:
        return b"\n".join(x for x in fs.tbl[key].read().split(b"\n")
                          if b"<item>com.miui.screenrecorder</item>" not in x)
    if key==OPT:
        return fs.tbl[key].read().replace(b'<permissions>',b'<permissions>\n     <library name="psyche.camera68" file="/system_ext/framework/psyche68.jar" />').replace(
            b'name="miui-cameraopt"',b'name="miui-cameraopt" dependency="psyche.camera68"')
    if key==RC:
        raw=fs.tbl[key].read()
        before=raw[:raw.index(b"# Start iorapd when")].replace(b"    class main\n",b"    disabled  \n")
        return (before+b"# Xiaomi 12X 6.18: no /dev/iorap_dev. Do not start the prereader here.\n").ljust(len(raw)-1,b" ")+b"\n"
    return (board/"files"/name/key).read_bytes()

def pack(entries):
    # Order names within each 4 KiB directory block and preserve literal .. entries.
    heads,body=bytearray(),bytearray()
    for leaf,nid,kind in sorted(entries):
        heads+=struct.pack("<QHBB",nid,12*len(entries)+len(body),kind,0)
        body+=leaf
    need(len(heads)+len(body)<=4096,"directory overflow")
    return bytes(heads+body)

def directory(entries):
    out=bytearray()
    block=[]
    size=0
    for row in sorted(entries):
        cost=len(row[0])+12
        if size+cost>4096:
            out+=pack(block).ljust(4096,b"\0")
            block=[]
            size=0
        block.append(row)
        size+=cost
    return bytes(out)+pack(block)

def patch_framework(b, inode, nid):
    # Insertion into the second existing block avoids relocating the inline tail.
    pos=(inode.raw+1)*4096
    block=b[pos:pos+4096]
    count=h(block,8)//12
    items=[]
    for j in range(count):
        node,start,typ=struct.unpack_from("<QHB",block,j*12)
        end=h(block,12*(j+1)+8) if j+1<count else 4096
        items.append((block[start:end].rstrip(b"\0"),node,typ))
    need(items[0][0]<b"psyche68.jar"<items[-1][0],"framework directory")
    b[pos:pos+4096]=pack(items+[(b"psyche68.jar",nid,1)]).ljust(4096,b"\0")

def render(name, fs, plan, board, jar, output):
    count=u(fs.b,1060)
    total=plan["blocks"]
    need(fs.meta==0 and count<total and checksum(fs.b)==u(fs.b,1028),"source superblock")
    gone={k for k in fs.tbl if any(k==d or k.startswith(d+"/") for d in plan["remove"])}
    need(set(plan["remove"])<=gone,"missing removals")
    add=plan["add"]
    nodes={k:v.nid for k,v in fs.tbl.items() if k not in gone}
    modes={k:fs.tbl[k].mode for k in nodes}
    if name=="product":
        for k in list(nodes):
            if k==MOVE or k.startswith(MOVE+"/"):
                alt=TARGET+k[len(MOVE):]
                nodes[alt]=nodes.pop(k)
                modes[alt]=modes.pop(k)
    for path,v in add.items():
        need(path not in nodes,path)
        nodes[path]=v["nid"]
        modes[path]=v["mode"]
    with P(fs.name).open("rb") as src,output.open("xb") as dest:
        movebytes(src,dest,count*4096)
        dest.truncate(total*4096)
    f=FS(output,write=True)
    b=f.b
    def put(offset,num,fmt="<I"):
        struct.pack_into(fmt,b,offset,num)
    free=set()
    used=set()
    for k,v in fs.tbl.items():
        start,n=area(v)
        if n: need(start>0 and start+n<=count,k)
        (free if k in gone or k in plan["allocate"] and k!=REM else used).update(range(start,start+n))
    for block in free-used:
        b[block*4096:(block+1)*4096]=bytes(4096)
    put(1060,total)
    put(1040,len(nodes),"<Q")
    for k,v in add.items():
        pos=nodes[k]*32
        need(count*4096<=pos<total*4096-48,k)
        # Compact inode with one shared SELinux xattr inherited from the locked image.
        struct.pack_into("<4H5I2H",b,pos,0,2,v["mode"],1,0,0,0,v["ino"],0,0,0)
        struct.pack_into("<IB7xI",b,pos+32,0xfffff7ff,1,v["xattr"])
    if name=="product":
        put(fs.tbl[MOVE].end+12,nodes["app"],"<Q")
    if name=="system_ext":
        patch_framework(b,fs.tbl["framework"],nodes[JAR])
        v=fs.tbl[OPT]
        b[v.end:v.end+v.size]=bytes(v.size)
    def kind(mode):
        return {stat.S_IFDIR:2,stat.S_IFREG:1,stat.S_IFLNK:7}[stat.S_IFMT(mode)]
    written=set()
    for k in sorted(set(plan["allocate"])|set(plan["files"])):
        pos=nodes[k]*32
        if stat.S_ISDIR(modes[k]):
            rows=[(p.rpartition("/")[2].encode(),nid,kind(modes[p]))
                  for p,nid in nodes.items() if p and p.rpartition("/")[0]==k]
            data=directory([(b".",nodes[k],2),(b"..",nodes[k.rpartition("/")[0]],2)]+rows)
            put(pos+6,2+sum(t==2 for _,_,t in rows),"<H")
        elif stat.S_ISLNK(modes[k]):
            data=add[k]["target"].encode()
        else:
            data=materialize(name,k,fs,board,jar)
            need(digest(data)==plan["files"][k],name+"/"+k+" content mismatch")
        if k==RC:
            v=fs.tbl[k]
            need(v.layout==2 and len(data)==v.size<4096,k)
            b[v.end:v.end+v.size]=data
            continue
        start=plan["allocate"][k]
        end=start+align(len(data))//4096
        need(0<start<end<=total and written.isdisjoint(range(start,end)) and used.isdisjoint(range(start,end)),k)
        written.update(range(start,end))
        put(pos,0,"<H")
        put(pos+8,len(data))
        put(pos+16,start)
        b[start*4096:start*4096+len(data)]=data
    put(1028,checksum(b))
    b.flush()
    b.close()
    final=FS(output)
    need(nodes.keys()==final.tbl.keys() and checksum(final.b)==u(final.b,1028),name+" directory tree")
    for k,want in plan["files"].items():
        need(digest(final.tbl[k].read())==want,k)
    final.b.close()

def rebuild(name, donor, board, jar, out, tool):
    recipe=PLAN[name]
    path=donor/(name+".img")
    need(sha(path)==LOCK["upper"][name],name+" donor")
    target=out/path.name
    fs=FS(path)
    render(name,fs,recipe,board,jar,target)
    fs.b.close()
    args=["add_hashtree_footer","--partition_name",name,"--partition_size",str(LP[name][1]),
          "--image",target,"--hash_algorithm","sha256","--salt",recipe["salt"],"--do_not_generate_fec"]
    for k,v in recipe["avb_props"].items(): args+=["--prop",k+":"+v]
    subprocess.run([sys.executable,tool,*args],check=True)
    actual=sha(target)
    print(name,actual,flush=True)
    need(actual==KIT["images"][target.name][1],name+" rebuilt image differs")

def build(donor,board,jar,out,tool,reference=False):
    need(sha(tool)==TOOLS["avbtool.py"],"avbtool")
    for n,k,want in external():
        need(sha(board/"files"/n/k)==want,k)
    need(sha(jar)==PLAN["system_ext"]["files"][JAR],"build the matching camera library")
    need(sha(jar.parent/P(LEGACY).name)==PLAN["product"]["files"][LEGACY],"build the legacy library")
    out.mkdir(parents=True,exist_ok=False)
    for n in UP: rebuild(n,donor,board,jar,out,tool)
    for n in HW+(("vbmeta","vbmeta_system") if reference else ()):
        name=n+".img"
        src=board/("reference" if n.startswith("vbmeta") else "hardware")/name
        shutil.copyfile(src,out/name)
        need(sha(out/name)==KIT["images"][name][1],name)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(required=True)
    for command,fn,paths in [("export-board",export,("base","dest")),
                             ("camera-apk",source_camera,("donor","dest")),
                             ("build",build,("donor","board","jar","out","tool"))]:
        p=sub.add_parser(command)
        for path in paths: p.add_argument(path,type=P)
        if fn==build: p.add_argument("--reference",action="store_true")
        p.set_defaults(func=fn)
    args=vars(cli.parse_args())
    args.pop("func")(**args)
