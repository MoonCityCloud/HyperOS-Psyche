# SPDX-License-Identifier: Apache-2.0
"""Print the input manifest for the checked-in profile, without reading any local ROM."""
import framework
from build import layout, KIT
from port52 import HW, image

def manifest():
    yield "# 输入清单 / Input manifest\n"
    yield "按相对路径准备文件，所有摘要均为 SHA-256。原版签名只在复现原包时需要。\n"
    yield "Supply these files locally. All hashes use SHA-256. Only reference/ is optional for independent signing.\n"
    def section(title):
        return ["## "+title+"\n","| Relative path | SHA-256 |","| --- | --- |"]
    def row(k,h):
        return "| `"+k+"` | `"+h+"` |"
    yield from section("BSP")
    for k in HW+("vbmeta","vbmeta_system"):
        name=k+".img"
        yield row(("hardware/" if k in HW else "reference/")+name,KIT["images"][name][1])
    for n,k,want in framework.external(): yield row("files/"+n+"/"+k,want)
    yield ""
    yield from section("Kit")
    for k,_,_,want in layout()[0][:17]: yield row(image(k),want)
    for k,want in {"super.header":KIT["header"],**KIT["tools"]}.items(): yield row(k,want)
    yield "\n`super.header` is the first 1,048,576 bytes of the raw ENG52 super image. The Windows files use Android Platform-Tools 36.0.0.\n"
    yield "仅适用于本项目的国行 A 槽布局。固件文件名省略 `_a`，目标分区仍由 [parts.h](../packaging/parts.h) 指定。"

if __name__=="__main__":
    print("\n".join(manifest()))
