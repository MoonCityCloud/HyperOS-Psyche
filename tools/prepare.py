# SPDX-License-Identifier: Apache-2.0
"""Collect and verify the Windows reference tools. Network access is opt-in."""
import argparse
import base64
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

LOCK=json.loads((Path(__file__).resolve().parents[1]/"configs/toolchain.json").read_text())
SDK={"android.jar":"platforms/android-36/android.jar","d8.jar":"build-tools/35.0.0/lib/d8.jar",
     "zipalign.exe":"build-tools/35.0.0/zipalign.exe",
     "libwinpthread-1.dll":"build-tools/35.0.0/libwinpthread-1.dll"}
URL={"guava-32.1.3-android.jar":"com/google/guava/guava/32.1.3-android/",
     "failureaccess-1.0.1.jar":"com/google/guava/failureaccess/1.0.1/",
     "dexlib2-2.5.2.jar":"org/smali/dexlib2/2.5.2/"}
AVB="https://android.googlesource.com/platform/external/avb/+/android16-release/avbtool.py?format=TEXT"

def fetch(url):
    return subprocess.check_output(["curl","-fsSL","--proto","=https","--proto-redir","=https",
                                   "--max-time","120","--retry","2",url])

def stage(out,sdk=None,downloads=None,fetch_missing=False):
    out.mkdir(exist_ok=True,parents=True)
    for name,want in LOCK.items():
        dest=out/name
        if dest.is_file():
            data=dest.read_bytes()
        elif name in SDK and sdk:
            data=(sdk/SDK[name]).read_bytes()
        elif name in SDK and downloads:
            archive,member=(("platform-36_r02.zip","android-36/android.jar") if name=="android.jar"
                            else ("build-tools_r35_windows.zip","android-15/"+SDK[name].split("/",2)[2]))
            with zipfile.ZipFile(downloads/archive) as z: data=z.read(member)
        elif downloads and (downloads/name).is_file():
            data=(downloads/name).read_bytes()
        elif fetch_missing and name=="avbtool.py":
            data=base64.b64decode(fetch(AVB))
        elif fetch_missing and name in URL:
            try:
                data=fetch("https://repo.maven.apache.org/maven2/"+URL[name]+name)
            except subprocess.CalledProcessError:
                data=fetch("https://maven-central.storage-download.googleapis.com/maven2/"+URL[name]+name)
        else:
            raise FileNotFoundError(name+" not supplied")
        if hashlib.sha256(data).hexdigest()!=want: raise ValueError("mismatched "+name)
        if not dest.exists():
            with dest.open("xb") as f: f.write(data)
        print("OK",name,flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--sdk",type=Path)
    cli.add_argument("--downloads",type=Path)
    cli.add_argument("--fetch-missing",action="store_true",help="allow curl for Maven dependencies and avbtool")
    stage(**vars(cli.parse_args()))
