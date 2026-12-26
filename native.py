# SPDX-License-Identifier: Apache-2.0
"""Build both 12X vendor components against a local donor and compare installed bytes."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from build import ROOT, KIT
from port52 import need, sha
from tools.erofs import FS
from tools.donor import LOCK

WAVE="5bad1dec66a2bfbf38bf2bf1aa8312b1c4367fab79bb07bb0481aad600b22b50"
TOUCH="81b233080b090de48b89752f5137a1185ed074703d86e695727319fd2db7422e"
LDC="be11afd13312f18ac6c947ecb3659de9836d94725948398b68f85738945aa198"

def header(data):
    need(hashlib.sha256(data).hexdigest()==WAVE,"use matching OEM AW8697 firmware")
    lines=['#define API_HASH "ea8742d6993e1a82917da38b9938e537aa7fcb54"']
    check,addr=struct.unpack_from(">HH",data)
    need(sum(data[2:])&65535==check and addr==2048,"bad waveform table")
    pos=49
    for i in range(11):
        a,b=struct.unpack_from(">HH",data,5+i*4)
        need(a+4-addr==pos,"non-contiguous data")
        pos=b+5-addr
        raw=data[a+4-addr:pos]
        need(96<len(raw)==b+1-a and len(raw)<1024,"wave size")
        lines.append('static const unsigned char wave%d[]={%s};'%(i,','.join(map(str,raw))))
    need(pos==len(data),"trailing wave data")
    props=json.loads((ROOT/"configs/properties.json").read_text())["system_ext"]["set"]
    for name,value in props.items():
        if name.startswith("sys.haptic.") and re.fullmatch(r"[0-9]+,[0-9]+",value):
            idx=int(value.split(",")[0])
            need(idx<11,name)
            lines.append("#define OEM_"+name[11:].upper().replace(".","_")+" "+str(idx))
    lines.append("static const struct {const unsigned char *pcm; int size;} waves[]={"+
                 ",".join("{wave%d,sizeof(wave%d)}"%(i,i) for i in range(11))+"};")
    return "\n".join(lines)+"\n"

def build(vendor,system,clang,out):
    vendor,system,clang,out=map(lambda p:Path(p).resolve(),(vendor,system,clang,out))
    need(sha(vendor)==KIT["images"]["vendor.img"][1],"vendor baseline")
    need(sha(system)==LOCK["upper"]["system"],"venice system")
    out.mkdir(parents=True,exist_ok=False)
    with vendor.open("rb") as f:
        f.seek(196464640)
        (out/"waves28.h").write_text(header(f.read(3622)))
    fs=FS(system)
    binder=out/"libbinder_ndk.so"
    binder.write_bytes(fs.tbl["system/lib64/libbinder_ndk.so"].read())
    fs.b.close()
    touch=out/"psyche-touch"
    ldc=out/"libmiphone_preview_ldc.so"
    common=["-O2","-Wall","-Werror","-Wl,-z,relro,-z,now,-z,max-page-size=16384"]
    subprocess.run([clang,"--target=aarch64-linux-android34","-std=c17","-D_GNU_SOURCE",
        "-fPIE","-pie","-fstack-protector-strong","-D_FORTIFY_SOURCE=2",*common,"-Wextra",
        "-Wl,--no-undefined","-s","-I",out,ROOT/"board/psyche_haptics33.c",binder,
        "-llog","-lm","-o",touch],check=True)
    subprocess.run([clang,"--target=aarch64-linux-android31","-shared","-fPIC",*common,
        "-fno-exceptions","-fno-rtti","-Wl,-soname,"+ldc.name,"-s",ROOT/"board/psyche_preview25.cpp",
        "-llog","-o",ldc],check=True)
    with vendor.open("rb") as f:
        for file,offset,want in [(touch,3641344,TOUCH),(ldc,1534750720,LDC)]:
            f.seek(offset)
            print(file.name,sha(file))
            need(sha(file)==want and file.read_bytes()==f.read(file.stat().st_size),file.name)

if __name__=="__main__":
    build(*sys.argv[1:])
