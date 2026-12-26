# SPDX-License-Identifier: Apache-2.0
"""Check patches, or build in an explicitly supplied clean upstream checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
LOCK=json.loads((ROOT/"configs/kernel.json").read_text())
PATCHES=[("wwan.patch",""),("psyche-ufs43.patch",""),
         ("camera35.patch","psyche/external/ext-camera")]

def check(tree,build=False,jobs=4):
    tree=tree.resolve()
    for name,digest in LOCK["source"].items():
        if hashlib.sha256((tree/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("unexpected input "+name)
    def git(*args):
        return subprocess.check_output(["git","-C",tree,*args],text=True).strip()
    if build:
        if git("rev-parse","HEAD")!=LOCK["commit"] or git("status","--porcelain") or (tree/"out").exists():
            raise ValueError("use a fresh detached checkout of "+LOCK["commit"])
    for dry in ([True,False] if build else [True]):
        for filename,directory in PATCHES:
            opts=["--directory="+directory] if directory else []
            git("apply",*(["--check"] if dry else []),*opts,ROOT/"kernel"/filename)
            print("checked" if dry else "applied",filename)
    if build:
        env=dict(os.environ,JOBS=str(jobs),KBUILD_BUILD_USER="psyche",KBUILD_BUILD_HOST="builder",
                 KBUILD_BUILD_TIMESTAMP="Fri Dec 18 00:00:00 UTC 2026")
        subprocess.run(["bash","./build-psyche.sh"],cwd=tree,env=env,check=True)
        if (tree/"out/kernel/include/config/kernel.release").read_text().strip()!=LOCK["release"]:
            raise ValueError("release differs")
        for file,key in (("out/Image","image"),("out/kernel/.config","config"),("out/kernel/Module.symvers","symvers")):
            actual=hashlib.sha256((tree/file).read_bytes()).hexdigest()
            print(file,actual, "matches" if actual==LOCK[key] else "differs from ENG43")
            if actual!=LOCK[key]: raise ValueError("Do not substitute this build into the pinned hardware profile")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tree",type=Path)
    cli.add_argument("--build",action="store_true",help="modifies a clean disposable source tree")
    cli.add_argument("--jobs",type=int,default=4)
    check(**vars(cli.parse_args()))
