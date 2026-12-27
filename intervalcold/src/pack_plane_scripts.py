"""Generate *native* sparse plane delta scripts for every reachable
source plane template/G profile combination. No full merged-column
dictionary. Each script consists solely of real LDA #selector, STA
ExRAM-row,X and RTS (X is actual screen column). Source wall selectors
are never touched. Original G lower plane phase is factored separately.
"""
import argparse,sys,json,collections,struct
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('data');p.add_argument('compiled');p.add_argument('vocab');p.add_argument('generic_plane');p.add_argument('parentbuild');p.add_argument('--direct-binding',type=int,default=0);a=p.parse_args()
D=Path(a.data);Q=Path(a.compiled);V=Path(a.vocab);P=Path(a.generic_plane);B=Path(a.parentbuild);L=json.load(open(D/'layout.json'));OLD=json.load(open(P/'layout.json'))
C=np.load(V/'columns.npy');cat=np.load(B/'categories.npy');K=cat[np.arange(18)[None,:],C[:,:18]&63]
# Upper physical source selector values; 255 is wall sentinel, never
# an actual plane selector. Bottom source category packed in two-bit
# fields. Entire plane template constant across every physical recipe.
T={};tid=[]
for q,k in zip(C,K):
 z=bytes(np.where(k[:15]!=3,q[:15],255))+bytes([int(np.sum(k[15:]*(1<<np.arange(0,6,2))))]);tid.append(T.setdefault(z,len(T)))
tid=np.array(tid,np.uint16);templates=[None]*len(T)
for z,i in T.items():templates[i]=z
R=np.load(V/'recipes.npy');M=np.load(V/'recipe-map.npy');r2t={}
for r,fi,lo,hi,o,n in R:
 x=np.unique(tid[M[o:o+n]]);assert len(x)==1;r2t[int(r)]=int(x[0])
raw=np.fromfile(Q/'original-recipes.bin',np.uint16).reshape(384,2,512)
# Reuse independently generated exact G profile row data. Unchanged
# source-only world phase compilation; no actual gameplay input.
gp=np.fromfile(P/f'bank-{OLD["g_profile_bank"]:03}.bin',np.uint8).reshape(32,256);G=gp[:18,:OLD['g_profile_count']].T
GK=np.zeros((len(G),15),np.uint8)
for g in range(len(G)):
 f=int(gp[22,g])+256*int(gp[23,g]);c=int(gp[24,g])+256*int(gp[25,g])
 for r in range(15):GK[g,r]=1 if f>>r&1 else 2 if c>>r&1 else 0
import re
rowids=np.array([int(x,16)for x in re.findall(r'\$([0-9a-f]{2})',(P/'tables.inc').read_text().split('gRowIDs:\n')[1].split('topBank:\n')[0])],np.uint8)
GR=np.concatenate([np.fromfile(P/f'bank-{i:03}.bin',np.uint8).reshape(32,256)for i in range(OLD['g_row_base'],OLD['g_row_base']+3)])
# Cover exact 8x8 source geometry anchor, every overlapping old G
# phase, both compatible G angle roundings. No pose/image cache.
pairs=set();ang=np.arange(512)
for j in range(384):
 ix=j%24;iy=j//24;cell=ix//4+6*(iy//4);phs=set()
 for x in range(ix%4*8,ix%4*8+8):
  for y in range(iy%4*8,iy%4*8+8):phs.add(0 if 12<=x<20 and 12<=y<20 else 1+(y>=16)*2+(x>=16))
 for d in (0,1):
  tt=[r2t[int(v)]for v in raw[j,d]]
  for ph in phs:
   gr=GR[rowids[10*cell+ph*2+d]]
   for az in [ang//2,(ang+1)//2%256]:pairs.update(zip(tt,gr[az].tolist()))
# Allocate G rows/profile in four actual banks, then compact direct
# script code and per-template G-profile binding records.
base=max(L['allocated_banks'])+1;assert base==107
for i in range(4):(D/f'bank-{base+i:03}.bin').write_bytes((P/f'bank-{OLD["g_row_base"]+i:03}.bin').read_bytes())
alloc=base+4;buf=np.full(8192,255,np.uint8);used=0;banks={};payload=collections.Counter()
def allocate(z,kind):
 global alloc,buf,used
 q=np.frombuffer(z,np.uint8)
 if used+len(q)>8192:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
 assert alloc<119
 b,o=alloc,used;buf[o:o+len(q)]=q;used+=len(q);payload[kind]+=len(q);return b,o
def flush():
 global alloc,buf,used
 if used:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
scripts={};bindings=collections.defaultdict(list);stats=collections.Counter()
for t,g in sorted(pairs):
 v=np.frombuffer(templates[t][:15],np.uint8);k=cat[np.arange(15),v&63];k[v==255]=0;mask=(k>0)&(k==GK[g])&(v!=G[g,:15])
 code=bytearray()
 for r in np.flatnonzero(mask):
  u=0x5c60+32*int(r);code.extend((0xa9,int(G[g,r]),0x9d,u&255,u>>8))
 code.append(0x60);z=bytes(code);stats[int(mask.sum())]+=1
 if z not in scripts:scripts[z]=allocate(z,'native_exact_delta_scripts')
 b,o=scripts[z];bindings[t].append((g,b|128,o&255,0xc0+(o>>8)))
flush();tr=[]
for t,z in enumerate(templates):
 bb=bindings[t];assert bb,(t,len(bb))
 # A template whose every reachable profile has the same patch shares
 # one native script pointer. Other list records split at 32 entries
 # (indexed Y stays safely in byte range).
 if len({tuple(rec[1:])for rec in bb})==1:q=bytes([0]+list(bb[0][1:]))
 elif a.direct_binding and len(bb)>=a.direct_binding:
  lo=bb[0][0];hi=bb[-1][0];ln=hi-lo+1;ix={};ma=np.full(ln,255,np.uint8)
  for g,*ptr in bb:ma[g-lo]=ix.setdefault(tuple(ptr),len(ix))
  assert len(ix)<64
  q=bytes([128,lo,ln])+ma.tobytes()+bytes(v for ptr,i in sorted(ix.items(),key=lambda x:x[1])for v in ptr)
 else:
  assert len(bb)<128,(t,len(bb))
  # 16-bit pointer increment per 4-byte entry permits up to 127.
  q=bytes([len(bb)]+[v for rec in bb for v in rec])
 b,o=allocate(q,'sparse_physical_plane_bindings');tr.append((z[15],b|128,o&255,0xc0+(o>>8)))
flush()
# Per-upper-group local source template indexes in formerly unused
# row page. Directory resolves local index to exact bottom kind and
# native patch binding pointer; 1541 local entries fit in one bank.
directory=alloc;alloc+=1;z=np.full(8192,255,np.uint8);at=512;local_count=0
for g,b in enumerate(L['topBank']):
 loc={};q=bytearray()
 for t in tid[256*g:256*(g+1)]:q.append(loc.setdefault(int(t),len(loc)))
 assert len(loc)<64
 z[g]=at&255;z[256+g]=0xa0+(at>>8)
 for t,i in sorted(loc.items(),key=lambda q:q[1]):z[at:at+4]=tr[t];at+=4
 local_count+=len(loc);assert at<=8192
 pth=D/f'bank-{b:03}.bin';top=bytearray(pth.read_bytes());off=(g&1)*4096+15*256;assert top[off:off+len(q)]==b'\xff'*len(q);top[off:off+len(q)]=q;pth.write_bytes(top)
banks[directory]=z;payload['group_local_template_directory']=at;assert alloc<=119
for b,z in banks.items():(D/f'bank-{b:03}.bin').write_bytes(z.tobytes())
def asm(n,z):
 return n+':\n'+''.join(' .byte '+','.join('$%02x'%(int(x)&255)for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
with (D/'tables.inc').open('a')as f:f.write(asm('gRowIDs',rowids)+asm('topBank',L['topBank'])+asm('gRayOff',[233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]))
with (D/'config.inc').open('a')as f:f.write(f'GROWBASE={base}\nGPLANEBANK={base+3}\nPATCHDIRBANK={directory}\n')
L.update(allocated_banks=sorted(L['allocated_banks']+list(range(base,base+4))+list(banks)),allocated_bytes=L['allocated_bytes']+(len(banks)+4)*8192,exact_sparse_common_plane=True,compiled_plane_delta_scripts=True,g_profile_bank=base+3,g_row_base=base,g_profile_count=OLD['g_profile_count'],g_row_count=OLD['g_row_count'],source_plane_template_count=len(T),reachable_source_template_G_pairs=len(pairs),unique_native_plane_scripts=len(scripts),group_local_template_count=local_count,plane_script_payload=dict(payload),patch_count_distribution={str(k):int(v)for k,v in sorted(stats.items())},patch_directory_bank=directory,direct_plane_binding_threshold=a.direct_binding)
(D/'layout.json').write_text(json.dumps(L,indent=2));print('banks',alloc,'allocated',L['allocated_bytes'],'templates',len(T),'pairs',len(pairs),'scripts',len(scripts),'payload',payload,'delta writes',stats)
