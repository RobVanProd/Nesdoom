"""Exact native world-space plane selector calculation, independent
from actual read-only 6502 RAM. This keeps native plane geometry,
floor palette identity, pair indexing, and world UV/phase intact."""
import re
from pathlib import Path
import numpy as np
class Planetables:
 def __init__(self,build):
  self.B=Path(build);self.C=np.load(self.B/'appearance-training.npz')['columns'];self.M=np.fromfile(self.B/'free-art1.bin',np.uint8);text=(self.B/'region.inc').read_text()+'\n'+(self.B/'tables.inc').read_text()
  def seq(k):
   # 16 rows of .byte after each 256-entry label.
   s=re.search(r'^'+k+r':\s*\n((?:\s*\.byte[^\n]+\n)+)',text,re.M)[1];v=np.array([int(x)for x in re.findall(r'\d+',s)],np.int32);assert len(v)==256,(k,len(v));return v
  self.U=[seq('floor1U'),seq('floor2U')];self.V=[seq('floor1V'),seq('floor2V')];self.D=[seq('floor1D'),seq('floor2D')];self.E=[seq('floor1E'),seq('floor2E')];self.T=[seq('exFloor16'),seq('exFloor17')];self.AP=[seq('exFloorApply16'),seq('exFloorApply17')]
 def select(self,ids,fx,fy,yaw,col):
  ids=np.asarray(ids,dtype=int);fx=np.asarray(fx,dtype=int);fy=np.asarray(fy,dtype=int);yaw=np.asarray(yaw,dtype=int);col=np.asarray(col,dtype=int);q=self.C[ids].copy();pair=col//2
  for k in range(2):
   row=16+k;use=(self.M[ids]&(1<<(row-12)))!=0
   u=(self.U[k][yaw]+fx+2*self.D[k][yaw]*pair)&255;v=(self.V[k][yaw]+fy+2*self.E[k][yaw]*pair)&255
   t=self.T[k][(v&240)|(u>>4)];z=self.AP[k][(q[...,row]&192)|t]
   q[...,row]=np.where(use,z,q[...,row])
  return q
