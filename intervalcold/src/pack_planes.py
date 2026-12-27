"""Factor exact common original G plane selectors separately from
V37 native physical wall microprograms. No merged full-column atlas.
Three banks of shared 256-direction legacy plane-profile rows; one
bank of 18 selector pages, source/G category masks, lower floor mask
and sparse upper mask iteration. Embed one source plane shape ID in
each existing upper strip group's unused 16th selector page.
"""
import argparse,sys,json,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,'worldmaterial/src');from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('data');p.add_argument('vocab');p.add_argument('parentrom');p.add_argument('parentgeometry');p.add_argument('parentbuild');a=p.parse_args()
D=Path(a.data);V=Path(a.vocab);BG=Path(a.parentgeometry);B=Path(a.parentbuild);L=json.load(open(D/'layout.json'));C=np.load(V/'columns.npy');G=GlobalStrip(a.parentrom,BG);GC=np.load(B/'columns.npy');cat=np.load(B/'categories.npy');GT=np.load(BG/'appearance-training.npz');ci={int(c):i for i,c in enumerate(GT['cells'])};st=np.load(BG/'raw-state-rows.npy');GM=np.fromfile(BG/'free-art1.bin',np.uint8)
rows=np.arange(18);k=cat[rows[None,:],C[:,:18]&63];SM={};maskID=np.array([SM.setdefault(bytes(q),len(SM))for q in k],np.uint8);assert len(SM)<=256
S=np.array([np.frombuffer(q,np.uint8) for q,i in sorted(SM.items(),key=lambda z:z[1])]);wallID=SM[bytes([3]*18)]
# Shape selector metadata stored in genuinely unused dictionary row.
for g,b in enumerate(L['topBank']):
 pth=D/f'bank-{b:03}.bin';z=bytearray(pth.read_bytes());q=maskID[256*g:256*(g+1)];off=(g&1)*4096+15*256;assert z[off:off+len(q)]==b'\xff'*len(q);z[off:off+len(q)]=q.tobytes();pth.write_bytes(z)
GP={};GR={};row_ids=[]
for j in range(24):
 ix=71+j%6;iy=13+j//6;c=ix+160*iy;xx=ix*32-800;yy=-2016-iy*32
 for ph,(dx,dy)in enumerate([(16,16),(4,4),(24,4),(4,24),(24,24)]):
  for d in (0,1):
   q=np.array([G.resolve(xx+dx,yy-dy,d,int(v)&255,int(v)>>8)for v in st[ci[c]]]);v=GC[q];k=cat[rows[None,:],v&63];m=GM[q]&48
   gi=np.array([GP.setdefault((np.where(bb!=3,aa,0).tobytes(),np.where(bb!=3,bb,0).tobytes(),int(mm)),len(GP))for aa,bb,mm in zip(v,k,m)],np.uint8)
   row_ids.append(GR.setdefault(gi.tobytes(),len(GR)))
assert len(GP)<=256 and len(GR)<=96 and len(row_ids)==240
grows=[np.frombuffer(q,np.uint8)for q,i in sorted(GR.items(),key=lambda z:z[1])]
base=max(L['allocated_banks'])+1;assert base==115 and base+3<=118
for b in range(3):
 z=np.full((32,256),255,np.uint8)
 for i,q in enumerate(grows[b*32:(b+1)*32]):z[i]=q
 (D/f'bank-{base+b:03}.bin').write_bytes(z.tobytes())
pv=[];pk=[];pm=[]
for (v,k,m),i in sorted(GP.items(),key=lambda q:q[1]):pv.append(np.frombuffer(v,np.uint8));pk.append(np.frombuffer(k,np.uint8));pm.append(m)
P=np.array(pv);K=np.array(pk);PM=np.array(pm,np.uint8);Z=np.zeros((32,256),np.uint8)
Z[:18,:len(P)]=P.T
def masks(q,d):
 mask=np.sum((q[:,:15]==d).astype(np.uint16)*(1<<np.arange(15)),axis=1);return mask&255,mask>>8
def put(i,v):Z[i,:len(v)]=v
for i,q,d in [(18,S,1),(20,S,2),(22,K,1),(24,K,2)]:
 lo,hi=masks(q,d);put(i,lo);put(i+1,hi)
def bottom(q):return np.sum(q[:,15:18]*(1<<np.arange(0,6,2)),axis=1)
put(26,bottom(S));put(27,bottom(K));put(28,PM)
for i in range(1,256):Z[29,i]=(i&-i).bit_length()-1;Z[30,i]=i&(i-1)
for r in range(15):Z[31,r]=(0x5c60+32*r)&255;Z[31,16+r]=(0x5c60+32*r)>>8
(D/f'bank-{base+3:03}.bin').write_bytes(Z.tobytes())
def asm(n,z):return n+':\n'+''.join(' .byte '+','.join('$%02x'%(int(x)&255)for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
with (D/'tables.inc').open('a')as f:f.write(asm('gRowIDs',row_ids)+asm('topBank',L['topBank'])+asm('gRayOff',[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]))
with (D/'config.inc').open('a')as f:f.write(f'GROWBASE={base}\nGPLANEBANK={base+3}\nWALLMASK={wallID}\n')
L.update(allocated_banks=sorted(L['allocated_banks']+list(range(base,base+4))),allocated_bytes=L['allocated_bytes']+32768,exact_sparse_common_plane=True,g_profile_bank=base+3,g_row_base=base,g_profile_count=len(GP),g_row_count=len(GR),source_plane_mask_count=len(S),all_wall_mask=wallID)
(D/'layout.json').write_text(json.dumps(L,indent=2));print('G profiles',len(GP),'rows',len(GR),'source physical masks',len(S),'allocated bytes',L['allocated_bytes'],flush=True)
