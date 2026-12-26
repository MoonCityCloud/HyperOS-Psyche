# SPDX-License-Identifier: Apache-2.0
"""Build the local compatibility JAR from a separately supplied, original camera."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APK = "e1f4c6a49190e97955c73178419c88aa2abcd88fbaf33c8b12587e6214736d43"
JAR = "ff31d6fd2ac71f81fe5f7cd57a80efa78d76624eb065ca80eba31af9984a78b1"

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def build(apk, tools, output):
    apk, tools, output = (Path(p).resolve() for p in (apk,tools,output))
    if digest(apk) != APK:
        raise ValueError("Expected the original Xiaomi 6.8.003520.2 APK")
    locks=json.loads((ROOT/"configs/toolchain.json").read_text())
    align = tools/("zipalign.exe" if os.name=="nt" else "zipalign")
    jars=["dexlib2-2.5.2.jar","guava-32.1.3-android.jar","failureaccess-1.0.1.jar"]
    for name in jars+["android.jar","d8.jar"]:
        if digest(tools/name)!=locks[name]:
            raise ValueError("Check "+name+" against configs/toolchain.json")
    if not align.is_file():
        raise FileNotFoundError(align)
    if os.name=="nt":
        for name in ("zipalign.exe","libwinpthread-1.dll"):
            if digest(tools/name)!=locks[name]:
                raise ValueError("Check "+name+" against configs/toolchain.json")
    output.mkdir(parents=True,exist_ok=False)
    def run(*args):
        subprocess.run(args,cwd=output,check=True)
    for d in ("eng39","eng44","eng52"):
        (output/d).mkdir()
    src=ROOT/"camera/src"
    shutil.copyfile(ROOT/"camera/base.txt", output/"eng39/profile-official.txt")
    shutil.copyfile(ROOT/"camera/types.txt",output/"eng44/types.txt")
    with zipfile.ZipFile(apk) as a:
        for i in (1,2,3,5,10):
            k="classes.dex" if i==1 else f"classes{i}.dex"
            (output/("camera.dex" if i==1 else k)).write_bytes(a.read(k))
    runtime=["com/mi/device/psyche/internal/Watermark47","Sh/h","Sh/D","Sh/Link50",
             "com/mi/device/psyche/internal/Lens52","com/mi/device/psyche/internal/Preview52",
             "zi/e","com/mi/device/psyche/internal/Frame49"]
    sources=sorted(k for k in src.rglob("*.java") if k.name!="ProfileBuilder52.java")
    run("javac","-encoding","utf-8","--release","11","-cp",tools/"android.jar","-d","eng52",*sources)
    run("java","-cp",tools/"d8.jar","com.android.tools.r8.D8","--release","--min-api","34",
        "--output","eng52/meta.jar",*["eng52/"+k+".class" for k in runtime])
    with zipfile.ZipFile(output/"eng52/meta.jar") as z:
        (output/"eng52/meta.dex").write_bytes(z.read("classes.dex"))
    cp=os.pathsep.join(["eng52"]+[str(tools/j) for j in jars])
    run("javac","-encoding","utf-8","--release","17","-cp",cp,"-d","eng52",src/"ProfileBuilder52.java")
    run("java","-cp",cp,"ProfileBuilder52")
    with zipfile.ZipFile(output/"raw.jar","x") as z:
        info=zipfile.ZipInfo("classes.dex",(2009,1,1,0,0,0))
        info.create_system=0
        z.writestr(info,(output/"eng52/profile.dex").read_bytes())
    run(align,"4","raw.jar","psyche68.jar")
    actual=digest(output/"psyche68.jar")
    print("psyche68.jar",actual)
    if actual!=JAR:
        raise ValueError("JAR differs from ENG52. Check JDK, D8 and zipalign.")
    return output/"psyche68.jar"

if __name__=="__main__":
    build(*sys.argv[1:])
