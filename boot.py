# SPDX-License-Identifier: Apache-2.0
"""Recreate the fixed boot v3 image with the supported Linux Image and local ramdisk."""
from pathlib import Path
import argparse
import json
import struct
import subprocess
import sys
from build import TOOLS, ROOT
from port52 import need, sha, LOCK

HASHES={"header":"7ce7d644023ac10b5b0bd8ff795e288c999aeb7fdabf05262c4f8f0021152944",
        "ramdisk":"b98f02606b2d6518e012b73356b1df23e183dd0251756cfdb0a6d03275560e1b",
        "Image":json.loads((ROOT/"configs/kernel.json").read_text())["image"]}
SALT="113e26358880917d5e08d0be740868e38afd6ec2d7b02584c94683a76da9fafb"

def split(boot,out):
    need(sha(boot)==LOCK["boot"],"boot input")
    out.mkdir(parents=True,exist_ok=False)
    with boot.open("rb") as f:
        header=f.read(4096)
        k,r=struct.unpack_from("<II",header,8)
        (out/"header").write_bytes(header)
        (out/"Image").write_bytes(f.read(k))
        f.seek(4096+(k+4095)//4096*4096)
        (out/"ramdisk").write_bytes(f.read(r))
    for name,digest in HASHES.items(): need(sha(out/name)==digest,name)

def build(inputs,kernel,avbtool,out):
    need(sha(avbtool)==TOOLS["avbtool.py"],"avbtool")
    with out.open("xb") as f:
        for name,digest in HASHES.items():
            p=kernel if name=="Image" else inputs/name
            need(sha(p)==digest,name)
        for p in (inputs/"header",kernel,inputs/"ramdisk"):
            f.write(p.read_bytes())
            f.write(bytes(-f.tell()%4096))
    subprocess.run([sys.executable,avbtool,"add_hash_footer","--partition_name","boot",
        "--partition_size","201326592","--image",out,"--hash_algorithm","sha256","--salt",SALT,
        "--prop","com.android.build.boot.fingerprint:Xiaomi/psyche/psyche:17/CP2A.260605.016/OS4.0.100.1.XLDCNXM:user/test-keys",
        "--prop","com.android.build.boot.os_version:17"],check=True)
    need(sha(out)==LOCK["boot"],"boot output")
    print("boot",sha(out))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(required=True)
    for label,func,paths in (("split",split,("boot","out")),("build",build,("inputs","kernel","avbtool","out"))):
        p=sub.add_parser(label)
        for k in paths: p.add_argument(k,type=Path)
        p.set_defaults(func=func)
    args=vars(parser.parse_args())
    args.pop("func")(**args)
