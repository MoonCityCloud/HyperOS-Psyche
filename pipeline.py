# SPDX-License-Identifier: Apache-2.0
"""Offline ENG52 build. This entry point never accesses a handset."""
import argparse
import json
from pathlib import Path
import re
import shutil
from build import KIT, PACK, TOOLS, layout, members, verify
from port52 import need, sha, bundle, VERSION, REFKEY
from tools import camera, legacy
import framework
import native
import sign

def run(donor, board, kit, tools, clang, out, reference=False, key=None, tag=None, notes=None):
    avb=tools/"avbtool.py"
    need(sha(avb)==TOOLS["avbtool.py"],"unexpected avbtool")
    need(clang.is_file(),"NDK r29 clang")
    if reference:
        need(not (key or tag or notes),"reference mode does not accept custom signing inputs")
        tag,notes,trust="ENG52",PACK/"README.txt",REFKEY
        for name in ("vbmeta.img","vbmeta_system.img"):
            need(sha(board/"reference"/name)==KIT["images"][name][1],name)
    else:
        need(key and key.is_file() and tag and tag!="ENG52" and re.fullmatch("ENG[0-9]{2,5}",tag),
             "use --key and a new --tag")
        need(notes and tag in notes.read_text(encoding="utf-8-sig") and
             VERSION in notes.read_text(encoding="utf-8-sig"),"include version and tag in --notes")
    verify(kit)
    for name,target,want in framework.external():
        need(sha(board/"files"/name/target)==want,target)
    out.mkdir(parents=True,exist_ok=False)
    apk=out/"MiuiCamera.apk"
    framework.source_camera(donor,apk)
    jar=camera.build(apk,tools,out/"camera")
    legacy.build(tools,out/"legacy")
    legacy_name=Path(framework.LEGACY).name
    shutil.copyfile(out/"legacy"/legacy_name,jar.parent/legacy_name)
    native.build(board/"hardware/vendor.img",donor/"system.img",clang,out/"native")
    images=out/"images"
    framework.build(donor,board,jar,images,avb,reference)
    if not reference:
        trust=sign.sign(images,avb,key)
    bundle(None,images,out/"full",avb,trust,PACK/"install.c",clang.resolve(),tag,VERSION,
           notes,kit=kit.resolve(),layout=layout(),extras=members(kit))
    print((out/"full/SHA256.txt").read_text())

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("donor","board","kit","tools","clang","out"):
        cli.add_argument(k,type=Path)
    group=cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--reference",action="store_true")
    group.add_argument("--key",type=Path)
    cli.add_argument("--tag")
    cli.add_argument("--notes",type=Path)
    run(**vars(cli.parse_args()))
