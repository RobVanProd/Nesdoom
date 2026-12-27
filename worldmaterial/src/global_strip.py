"""Offline exact disassembly of the existing V21 source-derived strip
selectors. Used only to build a spatially coherent transition codebook.
No game state is replayed or baked into local view rows."""
from pathlib import Path
import re,numpy as np
class GlobalStrip:
 def __init__(self,rom,build):
  self.raw=Path(rom).read_bytes()[16:16+1048576];B=Path(build);I=np.load(B/'appearance-training.npz');self.cols=I['columns'];self.cells={int(c):i for i,c in enumerate(I['cells'])};self.bank=np.fromfile(B/'desc-bank.bin',np.uint8);self.slot=np.fromfile(B/'desc-slot.bin',np.uint8);self.dense=np.fromfile(B/'dense-group.bin',np.uint8);r=(B/'region.inc').read_text()
  for name in ('denseBanks','densePages','singleBank','singlePage','patchBank','patchPage'):
   setattr(self,name,tuple(map(int,re.search(r'^'+name+r': .byte (.*)$',r,re.M)[1].split(','))))
 def at(self,b,o):
  return self.raw[(b&127)*8192+o]
 def row(self,x,y):
  ix=int((x+800)//32);iy=int((-2016-y)//32);idx=self.cells.get(iy*160+ix,-1)
  if idx<0:return None
  bank,slot=map(int,(self.bank[idx],self.slot[idx]));s=[]
  if bank&128:
   b=bank&127;group=int(self.dense[(b-14)*32+slot]);pb=self.denseBanks[group];p=(self.densePages[group]-160)*256
   for j in range(256):
    a=self.at(b,slot*256+j);s.append((self.at(pb,p+a),self.at(pb,p+256+a)))
  else:
   for j in range(64):
    i=self.at(bank,slot*128+2*j)+256*self.at(bank,slot*128+2*j+1)
    for k in range(4):
     pos=71*8192+i*8+2*k;s.append((self.raw[pos],self.raw[pos+1]))
  return s
 def resolve(self,x,y,d,lo,hi):
  if hi&192==64:
   xx=int((x+800)%32*8)//32;yy=int((-2016-y)%32*8)//32
   phase=0 if 3<=xx<5 and 3<=yy<5 else 1+(yy//2//2)*2+(xx//2//2)
   b=self.patchBank[hi&63];p=(self.patchPage[hi&63]-128)*256
   lo,hi=self.at(b,p+phase*256+lo),self.at(b,p+(phase+5)*256+lo)
  elif hi&128:
   if not hi&64:
    b=self.singleBank[hi&15];p=(self.singlePage[hi&15]-128)*256
    off=4 if self.at(b,p+lo)&d else 2
    lo,hi=self.at(b,p+off*256+lo),self.at(b,p+(off+1)*256+lo)
   else:
    ptr=(hi&3)*256+lo;lo0=self.at(125,ptr);hi0=self.at(125,1024+ptr);p=(hi0-128)*256+lo0
    lo,hi,n=[self.at(125,p+j)for j in range(3)]
    for j in range(n):
     if not self.at(125,p+3+j*3)&d:
      lo,hi=self.at(125,p+4+j*3),self.at(125,p+5+j*3);break
  return lo+256*(hi&31)
 def appearances(self,x,y,d,angles):
  row=self.row(x,y)
  if row is None:return None
  return np.array([self.resolve(x,y,d,*row[int(k)&255])for k in angles],np.uint16)
