# SPDX-License-Identifier: Apache-2.0
import hashlib
from pathlib import Path
import re
import struct
import tempfile
import unittest

import build
import framework
import inputs
import native
import port52
import verify_custom
from tools import donor, camera

class TestBuild(unittest.TestCase):
    def test_custom_layout(self):
        rows=build.layout()[0]
        with self.assertRaises(ValueError): verify_custom.check_layout(rows)
        for row in rows:
            if row[0] in ("vbmeta_a","vbmeta_system_a"):
                row[3]=hashlib.sha256(row[0].encode()).hexdigest()
        verify_custom.check_layout(rows)
        rows[-1][1]+=1
        with self.assertRaises(ValueError): verify_custom.check_layout(rows)
        rows[-1][1]-=1
        rows[0][3]="0"*64
        with self.assertRaises(ValueError): verify_custom.check_layout(rows)

    def test_custom_notes(self):
        text="ENG1052 FULL\n仅作测试\n"
        expected=text.replace("\n","\r\n").encode("utf-8-sig")
        for src in (text.encode(),text.encode("utf-8-sig"),expected,expected[3:]):
            verify_custom.check_notes(src,expected)
        for bad in (expected[3:],text.encode("utf-8-sig"),expected+b"x"):
            with self.assertRaises(ValueError): verify_custom.check_notes(text.encode(),bad)

    def test_documented_inputs_and_links(self):
        path=build.ROOT/"docs/INPUTS.md"
        self.assertEqual(path.read_text(encoding="utf-8"),"\n".join(inputs.manifest())+"\n")
        for doc in [build.ROOT/"README.md",*(build.ROOT/"docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)",doc.read_text(encoding="utf-8")):
                if link.startswith(("https://","#")): continue
                target=(doc.parent/link.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(build.ROOT) and target.is_file(),link)

    def test_ranges(self):
        rows=build.layout()[0]
        pos=0
        self.assertEqual(len({r[0] for r in rows}),23)
        for name,offset,size,digest in rows:
            self.assertEqual(offset,pos+30+len(port52.image(name))+20)
            self.assertRegex(digest,"^[a-f0-9]{64}$")
            pos=offset+size
        self.assertEqual([r[0] for r in rows[-6:]],
                         ["dtbo_a","vendor_boot_a","boot_a","vbmeta_system_a","vbmeta_a","super"])
        self.assertEqual(pos,10088568333)

    def test_extent_geometry(self):
        end=1048576
        for name,(start,n) in port52.LP.items():
            self.assertGreaterEqual(start,end)
            self.assertEqual(start%1048576,0)
            self.assertEqual(n,build.KIT["images"][name+".img"][0])
            end=start+n
        self.assertLessEqual(end,port52.SB)
        for name,h in port52.LOCK.items():
            self.assertEqual(h,build.KIT["images"][name+".img"][1])

    def test_inputs(self):
        self.assertEqual(set(port52.UP),set(donor.LOCK["upper"]))
        self.assertEqual(set(port52.UP),set(framework.PLAN))
        self.assertEqual(len(list(framework.external())),19)
        self.assertEqual(framework.PLAN["product"]["files"][framework.CAMERA],camera.APK)
        self.assertEqual(framework.PLAN["system_ext"]["files"][framework.JAR],camera.JAR)
        for plan in framework.PLAN.values():
            for key in [*plan["remove"],*plan["files"],*plan["allocate"],*plan["add"]]:
                self.assertFalse(Path(key).is_absolute() or ".." in Path(key).parts)
        code=(build.PACK/"install.c").read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(hashlib.sha256(code).hexdigest(),port52.C_HASH)

    def test_reject_untrusted_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            fake=Path(d)/"bad.zip"
            fake.write_bytes(b"not a ROM")
            for fn in (port52.split,donor.extract):
                with self.assertRaises(ValueError): fn(fake,Path(d)/"out")
                self.assertFalse((Path(d)/"out").exists())
            with self.assertRaises(ValueError): native.header(fake.read_bytes())
            with self.assertRaises(ValueError): camera.build(fake,d,Path(d)/"out")
        with self.assertRaises(ValueError): donor.fields(b"\x0a\x03ab")

    def test_directory(self):
        data=framework.directory([(b"x",55,1),(b".",1,2),(b"..",2,2)])
        self.assertEqual(struct.unpack_from("<QHB",data,0),(1,36,2))
        self.assertEqual(data[36:],b"...x")
        with self.assertRaises(ValueError): framework.pack([(b"x"*4096,1,1)])

if __name__=="__main__":
    unittest.main()
