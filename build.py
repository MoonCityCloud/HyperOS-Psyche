# SPDX-License-Identifier: Apache-2.0
"""Source-based ENG52 FULL assembly. Does not invoke adb, fastboot or flash anything."""
import argparse
import hashlib
import json
from pathlib import Path
from port52 import (need, sha, template, movebytes, image, bundle,
                    ENTRY, META, VERSION, REFKEY, SB)

ROOT = Path(__file__).resolve().parent
PACK = ROOT/"packaging"
KIT = json.loads((ROOT/"configs/kit.json").read_text())
TOOLS = json.loads((ROOT/"configs/toolchain.json").read_text())

def layout():
    ps = (PACK/"install.ps1").read_text(encoding="utf-8-sig").replace("\n","\r\n")
    i = ps.index("[",ps.index("$layout = ConvertFrom-Json"))
    j = ps.index("\r\n'@", i)
    rows = json.loads(ps[i:j])
    need(len(rows)==23 and rows[-1][:3]==["super",961762829,SB],"layout")
    expected = ''.join('{"%s",%dULL,%dULL,"%s"},\n'%tuple(r) for r in rows)
    need((PACK/"parts.h").read_text()==expected,"parts.h inconsistent with install.ps1")
    return rows,ps,i,j

def export(ref, out):
    out = Path(out)
    with template(ref) as (z,rows,*_):
        need(rows==layout()[0],"unexpected release")
        out.mkdir(parents=True, exist_ok=False)
        (out/"images").mkdir()
        (out/"platform-tools").mkdir()
        for name,offset,n,want in rows[:17]:
            z.fp.seek(offset)
            with (out/image(name)).open("xb") as f:
                need(movebytes(z.fp,f,n)==want,name)
        z.fp.seek(rows[-1][1])
        (out/"super.header").write_bytes(z.fp.read(1048576))
        for member in KIT["tools"]:
            (out/member).write_bytes(z.read(member))
    verify(out)

def verify(kit):
    rows = layout()[0]
    for name,_,n,want in rows[:17]:
        p=kit/image(name)
        need(p.stat().st_size==n and sha(p)==want, name)
    for name,digest in {"super.header":KIT["header"],**KIT["tools"]}.items():
        need(sha(kit/name)==digest,name)
    print("KIT OK: 17 firmware files, LP header, 6 platform-tools files",flush=True)

def members(kit):
    for name in KIT["tools"]:
        data=(kit/name).read_bytes()
        need(hashlib.sha256(data).hexdigest()==KIT["tools"][name],name)
        yield name,data
    for name in (ENTRY, ENTRY.replace("update-binary","updater-script"), META, "README.txt",
                 "SHA256SUMS.txt","verify.cmd","flash.cmd","install.ps1"):
        data=b""
        if name==META or name.endswith(("updater-script",".cmd")):
            data=(PACK/Path(name).name).read_text(encoding="utf8").encode()
            if name.endswith(".cmd"): data=data.replace(b"\n",b"\r\n")
        yield name,data

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="command",required=True)
    e=commands.add_parser("export-kit")
    e.add_argument("zip",type=Path)
    e.add_argument("kit",type=Path)
    v=commands.add_parser("verify-kit")
    v.add_argument("kit",type=Path)
    a=commands.add_parser("assemble")
    for k in ("kit","images","output","avbtool","clang"):
        a.add_argument(k,type=Path)
    a.add_argument("--tag",default="ENG52")
    a.add_argument("--version",default=VERSION)
    a.add_argument("--trust",default=REFKEY)
    a.add_argument("--notes",type=Path,default=PACK/"README.txt")
    args=cli.parse_args()
    if args.command=="export-kit":
        return export(args.zip,args.kit)
    verify(args.kit)
    if args.command=="verify-kit":
        return
    need(sha(args.avbtool)==TOOLS["avbtool.py"],"unexpected avbtool")
    if args.tag!="ENG52":
        need(args.notes!=PACK/"README.txt" and args.trust!=REFKEY,"provide your own build notes and key digest")
    bundle(None,args.images,args.output,args.avbtool,args.trust,PACK/"install.c",
           args.clang.resolve(),args.tag,args.version,args.notes,kit=args.kit.resolve(),
           layout=layout(),extras=members(args.kit))

if __name__=="__main__":
    main()
