# SPDX-License-Identifier: Apache-2.0
"""Replay the ENG45/46 decoder policy on the exact 12X XML input."""
from pathlib import Path
import xml.etree.ElementTree as ET
import sys,hashlib
if not __debug__: raise RuntimeError('Do not use python -O')
def sha(data):return hashlib.sha256(data).hexdigest()

def rank(text):
 fresh=text
 for name,rank in [('c2.qti.hevc.decoder','2048'),('c2.qti.hevc.decoder.low_latency','2049')]:
  old=('        <MediaCodec name="'+name+'" rank="1" type="video/hevc">').encode()
  assert fresh.count(old)==1
  fresh=fresh.replace(old,old[3:].replace(b'rank="1"',('rank="'+rank+'"').encode()))
 assert len(text)==len(fresh)
 x=ET.fromstring(text);y=ET.fromstring(fresh)
 changed=[]
 for l,r in zip(x.iter(),y.iter(),strict=True):
  assert l.tag==r.tag and l.text==r.text
  if l.attrib!=r.attrib:
   assert l.attrib['rank']=='1' and int(r.attrib['rank'])==2048+len(changed) and l.attrib==dict(r.attrib,rank='1')
   changed.append(l.attrib['name'])
 assert changed==['c2.qti.hevc.decoder','c2.qti.hevc.decoder.low_latency']
 return fresh

def change(text):
 assert sha(text)=='22679aab7954fca3c2b86240aba002fc36ed2551271060d22f18d37bceca74ae'
 # 135 x 300 blocks per frame at 90 fps. 4K30 remains above this limit.
 added=b'        <MediaCodec name="c2.android.hevc.decoder" type="video/hevc" update="true"><Variant name="!slow-cpu"><Limit name="blocks-per-second" range="1-3645000" /></Variant></MediaCodec>\n'
 before=b'    </Decoders>'
 assert text.count(before)==1
 fresh=text.replace(before,added+before)
 # Make room using indentation only. No inode or metadata changes.
 count=len(added)
 out=[]
 for l in fresh.splitlines(True):
  if count and l.startswith(b'            <'):
   n=min(4,count);count-=n;l=l[n:]
  out.append(l)
 fresh=b''.join(out)
 assert count==0 and len(text)==len(fresh)
 original=ET.fromstring(text);updated=ET.fromstring(fresh)
 addedNode=updated.find('Decoders')[-1]
 assert addedNode.attrib==dict(name='c2.android.hevc.decoder',type='video/hevc',update='true')
 assert addedNode.find('Variant').attrib==dict(name='!slow-cpu') and addedNode.find('Variant/Limit').attrib==dict(name='blocks-per-second',range='1-3645000')
 updated.find('Decoders').remove(addedNode)
 assert [(n.tag,n.attrib) for n in original.iter()]==[(n.tag,n.attrib) for n in updated.iter()]
 return fresh

def patch(src,dest):
 data=Path(src).read_bytes()
 if sha(data)!='2c1010a7b8b9f0b3bd33389f2ede8a6886c6973bdacb4d852b8aba9118463a21':raise ValueError('expected pre-ENG45 codec XML')
 result=change(rank(data))
 assert sha(result)=='422ea003f5974a7a8bb4ddf1ac94c55a15aee6e845a6deb34dc4f541e7d751d9'
 with Path(dest).open('xb') as f: f.write(result)

if __name__=='__main__':patch(*sys.argv[1:])
