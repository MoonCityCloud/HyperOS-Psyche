# SPDX-License-Identifier: Apache-2.0
"""Sign the nine footer-bearing images. Never uses the release signing key."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
from port52 import HW, UP, REFKEY, need, sha, check_chain, LOCK
from build import TOOLS

def sign(images,avbtool,key,root_index=0,system_index=1685577600):
    images,tool,key=map(Path.resolve,(images,avbtool,key))
    need(sha(tool)==TOOLS["avbtool.py"],"unrecognized avbtool")
    need(system_index>=1685577600 and root_index>=0,"rollback index")
    need(key.is_file() and not key.is_relative_to(images),"keep the key outside images/")
    for k in ("vbmeta","vbmeta_system"):
        dest=images/(k+".img")
        need(not dest.exists() and not dest.is_symlink(),"refusing to overwrite "+k)
    for k in HW+UP:
        path=images/(k+".img")
        need(path.is_file() and not path.is_symlink(),k)
        if k in HW: need(sha(path)==LOCK[k],k)
    def run(*args):
        subprocess.run([sys.executable,tool,*args],check=True,cwd=work)
    with tempfile.TemporaryDirectory(dir=images) as tmp:
        work=Path(tmp)
        pub=work/"public.avbpubkey"
        run("extract_public_key","--key",key,"--output",pub)
        trust=sha(pub)
        need(pub.stat().st_size==1032 and trust!=REFKEY,"supply an independent RSA-4096 key")
        def make(name,index,parts,*opts):
            args=["make_vbmeta_image","--key",key,"--algorithm","SHA256_RSA4096",
                  "--rollback_index",str(index),"--flags","0","--padding_size","131072",
                  "--output",work/(name+".img"),*opts]
            for part in parts:
                args.extend(["--include_descriptors_from_image",images/(part+".img")])
            run(*args)
        make("vbmeta_system",system_index,UP)
        make("vbmeta",root_index,HW,"--chain_partition","vbmeta_system:1:public.avbpubkey")
        for k in ("vbmeta_system","vbmeta"):
            (work/(k+".img")).rename(images/(k+".img"))
        check_chain(images,tool,trust,work)
    print("AVB public key SHA-256",trust)
    return trust

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for p in ("images","avbtool","key"):
        cli.add_argument(p,type=Path)
    cli.add_argument("--root-index",type=int,default=0)
    cli.add_argument("--system-index",type=int,default=1685577600)
    sign(**vars(cli.parse_args()))
