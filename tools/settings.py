# SPDX-License-Identifier: Apache-2.0
"""Retarget an existing ENG38 device-info overlay to the pinned Settings resources."""
import hashlib,struct,sys,zipfile
from pathlib import Path
if not __debug__: raise RuntimeError('Do not use python -O')
def attrs(t):
 pos=8;items=[]
 while pos<len(t):
  typ,h,size=struct.unpack_from('<HHI',t,pos)
  assert 8<=size<=len(t)-pos
  if typ==0x102:
   off,a,count=struct.unpack_from('<3H',t,pos+24);assert a==20
   item=[]
   for i in range(count):
    j=pos+h+off+i*a;item.append((j,t[j+15],struct.unpack_from('<I',t,j+16)[0]))
   items.append(item)
  pos+=size
 return items
name='res/layout/miui_all_specs.xml'

def update(settings,overlay,out):
 for p,h in [(settings,'df4503cb2d36c88b8882f8d900290607e798532fea80d4f4e758517c8852e5a8'),
             (overlay,'7006ea0ca621074966cfd538bbeb81b902372c2c6a91e817cb89a1e4246dcd4f')]:
  with Path(p).open('rb') as f:
   if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise ValueError('unexpected input '+str(p))
 with zipfile.ZipFile(settings) as z:stock=z.read(name)
 with zipfile.ZipFile(overlay) as rro:
  buf=bytearray(rro.read(name))
  cnt=0
  for x,y in zip(attrs(stock),attrs(buf)[:11],strict=True):
   for (_,a,b),(j,m,n) in zip(x,y,strict=True):
    if a==1 and b>>24==0x7f:
     assert m==7 and n>>24==2
     target=0x02000000|(b&0xffffff)
     if n!=target:cnt+=1
     struct.pack_into('<I',buf,j+16,target)
    else:assert a==m and b==n,(a,b,m,n)
  print('updated',cnt)
  old='com.selenopolis.psyche.deviceinfo'.encode('utf-16-le')
  alt='com.selenopolis.psyche.specsos4cn'.encode('utf-16-le')
  assert len(old)==len(alt)
  with zipfile.ZipFile(out,'x') as z:
   for n in rro.namelist():
    if n.startswith('META-INF'):continue
    blob=buf if n==name else rro.read(n).replace(old,alt)
    z.writestr(n,blob)

if __name__=='__main__':update(*sys.argv[1:])
