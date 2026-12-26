# SPDX-License-Identifier: Apache-2.0
"""Cross-check a separately signed ENG52 rebuild against the reference layout.

Read-only host checks. The digest printed by the signer must be checked separately
against the builder's trusted AVB public key. This is not a flash authorization.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from build import KIT, PACK, layout
from port52 import ENTRY, META, VERSION, image, localoff, movebytes, need, sha


def check_layout(rows):
    original=layout()[0]
    need(len(rows)==len(original),"partition count")
    for old,new in zip(original,rows,strict=True):
        name=old[0]
        need(len(new)==4 and old[:3]==new[:3],name+" geometry")
        need(re.fullmatch("[0-9a-f]{64}",new[3]),name+" hash format")
        changed=name in ("vbmeta_a","vbmeta_system_a")
        need((old[3]!=new[3])==changed,name+" unexpected digest")


def check_notes(text,archived):
    # The archive always carries one BOM and CRLF, regardless of the host.
    source=text.decode("utf-8-sig").replace("\r\n","\n")
    need(archived==source.replace("\n","\r\n").encode("utf-8-sig"),"README bytes")


def verify(out,tag,notes):
    need(tag!="ENG52" and re.fullmatch(r"ENG[0-9]{2,5}",tag),"custom build tag")
    rows=json.loads((out/"layout.json").read_bytes())
    check_layout(rows)
    archive=out/("psyche_CN_A_"+tag+"_FULL_CANDIDATE.zip")
    digest=sha(archive)
    need((out/"SHA256.txt").read_text().strip()==digest+"  "+archive.name,"archive digest")
    names=[image(row[0]) for row in rows]+list(KIT["tools"])+[
        ENTRY,ENTRY.replace("update-binary","updater-script"),META,
        "README.txt","SHA256SUMS.txt","verify.cmd","flash.cmd","install.ps1"]
    with zipfile.ZipFile(archive) as z:
        need(z.namelist()==names,"unexpected ZIP members or order")
        for k,offset,n,want in rows:
            item=z.getinfo(image(k))
            need(item.file_size==item.compress_size==n and localoff(z,item)==offset,k+" layout")
            with z.open(item) as f:
                need(movebytes(f,None,n)==want and not f.read(1),k+" contents")
        sums="".join(h+"  "+image(k)+"\n" for k,_,_,h in rows)
        need(z.read("SHA256SUMS.txt")==sums.encode(),"embedded image digests")
        for name,want in KIT["tools"].items():
            need(hashlib.sha256(z.read(name)).hexdigest()==want,name)
        for name in ("verify.cmd","flash.cmd",META,ENTRY.replace("update-binary","updater-script")):
            raw=(PACK/Path(name).name).read_text(encoding="utf-8")
            if name.endswith(".cmd"):
                raw=raw.replace("\n","\r\n")
            need(z.read(name)==raw.encode(),name)
        installer=z.read(ENTRY)
        need(installer==(out/"update-binary").read_bytes() and (tag+" FULL").encode() in installer,
             "native installer")
        ps=z.read("install.ps1").decode("utf-8-sig")
        _,template,start,end=layout()
        expected=template[:start]+json.dumps(rows,indent=1).replace("\n","\r\n")+template[end:]
        need(ps==expected.replace("ENG52 FULL",tag+" FULL"),"Windows installer")
        supplied=notes.read_bytes()
        need(tag.encode() in supplied and VERSION.encode() in supplied,"notes identity")
        check_notes(supplied,z.read("README.txt"))
    print("Verified",len(names),"entries and",len(rows),"images.",digest)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path,help="The custom pipeline's full/ directory")
    cli.add_argument("tag")
    cli.add_argument("notes",type=Path,help="The exact UTF-8 source passed to --notes")
    verify(**vars(cli.parse_args()))
