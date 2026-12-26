# SPDX-License-Identifier: Apache-2.0
"""Limited reader for the hash-locked EROFS images used here."""
if not __debug__: raise RuntimeError("Do not use python -O")
import struct, mmap
from pathlib import Path
u=lambda b,i=0:struct.unpack_from('<I',b,i)[0]
h=lambda b,i=0:struct.unpack_from('<H',b,i)[0]
def align(x,k=4096):return (x+k-1)//k*k
class Inode:
 def __init__(self,fs,nid):
  self.fs=fs;self.nid=nid;self.addr=pos=fs.meta+nid*32
  b=fs.b
  fmt,xa,self.mode=struct.unpack_from('<HHH',b,pos)
  self.fmt=fmt;self.layout=fmt>>1
  self.size=u(b,pos+8)
  self.raw=u(b,pos+16)
  self.isize=32 if fmt&1==0 else 64
  self.end=pos+self.isize+(12+4*(xa-1) if xa else 0)
 def __repr__(self):return f'{self.nid} {self.fmt} {self.size} {self.raw} {self.end}'
 def read(self):
  b=self.fs.b
  if self.layout==0:return b[self.raw*4096:self.raw*4096+self.size]
  if self.layout==2:
   tail=self.size%4096
   return b[self.raw*4096:self.raw*4096+self.size-tail]+b[self.end:self.end+tail]
  return self.compressed()
 def compressed(self):
  raise ValueError('compressed '+str(self))
 def iterdir(self):
  d=self.read()
  for i in range(0,self.size,4096):
   blk=d[i:i+4096]
   count=h(blk,8)//12
   assert count>0
   for j in range(count):
    nid,s,t=struct.unpack_from('<QHB',blk,12*j)
    end=h(blk,12*(j+1)+8) if j<count-1 else len(blk)
    name=blk[s:end].rstrip(b'\0').decode()
    assert name and '/' not in name and '\\' not in name and ':' not in name
    if name not in ('.','..'):yield name,nid,t
class FS:
 def __init__(self,name,write=False):
  self.name=name
  f=open(name,'r+b' if write else 'rb')
  self.b=b=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_WRITE if write else mmap.ACCESS_READ);f.close()
  assert u(b,1024)==0xe0f5e1e2 and b[1036]==12
  self.meta=u(b,1064)*4096;self.root=h(b,1038)
  self.tbl={}
  self.walk('',self.root,2)
 def walk(self,path,nid,t):
  assert path not in self.tbl and len(path)<4096
  obj=self.tbl[path]=Inode(self,nid)
  if t==2:
   ents=list(obj.iterdir())
   for name,nid,t in ents:
    self.walk((path+'/'+name).lstrip('/'),nid,t)

import lz4.block, stat
def heads(n):
 b=n.fs.b
 assert n.layout==3
 pos=align(n.end,8)
 adv=u(b,pos+4)
 assert adv in (0,1),adv
 pos+=8
 nidx=(n.size+4095)//4096
 lead=(32-pos%32)%32//4
 body=(max(0,nidx-lead)//16)*16 if adv else 0
 i=0;ret=[]
 while i<nidx:
  num,w=(16,14) if lead<=i<lead+body else (2,16)
  pk=32 if num==16 else 8
  bits=int.from_bytes(b[pos:pos+pk-4],'little')
  block=u(b,pos+pk-4)
  for j in range(min(num,nidx-i)):
   typ=bits>>12&3
   shift=bits&4095
   if typ!=2:
    logical=(i+j)*4096+shift
    if logical<n.size:
     ret.append((logical,typ))
   bits>>=w
  if i==0: base=block+1
  i+=num;pos+=pk
 assert ret[0][0]==0 and len(ret)==n.raw,(n,len(ret),ret[:3],ret[-3:])
 return base,ret
def compressed(n):
 b=n.fs.b
 base,ret=heads(n)
 ret.append((n.size,0))
 raw=bytearray()
 for j,(off,t) in enumerate(ret[:-1]):
  chunk=b[(base+j)*4096:(base+j+1)*4096]
  L=ret[j+1][0]-off
  if t==0: data=chunk[:L]
  elif t==1:data=lz4.block.decompress(chunk.lstrip(b'\0'),uncompressed_size=L)
  else:raise Exception(t)
  assert len(data)==L,(n,off,L,len(data))
  raw+=data
 assert len(raw)==n.size
 return bytes(raw)
Inode.compressed=compressed
Inode.heads=heads

def area(n):
 if n.layout==3:return n.heads()[0],n.raw
 if n.layout==2:return n.raw,n.size//4096
 if n.layout==0 and (stat.S_ISREG(n.mode) or stat.S_ISDIR(n.mode) or stat.S_ISLNK(n.mode)):return n.raw,align(n.size)//4096
 return 0,0
