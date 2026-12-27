import sys,csv,numpy as np,json,struct,collections
from pathlib import Path
sys.path.insert(0,'worldmaterial/src');from global_strip import GlobalStrip
Q=Path('portalbatch-final/qualification-fast');D=Path('portalbatch-final/data-fast');B=Path('worldmaterial-build');G=GlobalStrip('planematerial-final/floor-final/split.nes',B);C=np.load('planematerial-final/floor-final/columns.npy');cat=np.load('planematerial-final/floor-final/categories.npy');T=np.load(B/'appearance-training.npz');ci={int(c):i for i,c in enumerate(T['cells'])};st=np.load(B/'raw-state-rows.npy');S=np.fromfile('portalbatch-final/path8-span-index.bin',np.uint16).reshape(16,24,2,512,4)[:,:,:,:,2];f=open('portalbatch-final/path8-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(2*k),'<u2').astype(int).tolist())
sel=sorted(set(S.ravel()));fcs=sorted({x for i in sel for x in P[i][::2]if 0<x<32768});pcs=sorted({x for i in sel for x in P[i][::2]if x>=32768});pc={v:i for i,v in enumerate(pcs)};L=json.load(open(D/'layout.json'));pl=np.fromfile(D/f'bank-{L["planebank"]:03}.bin',np.uint8).reshape(32,256);base=np.zeros((nn,18),np.uint8);kind=np.zeros_like(base);walln={}
for i in sel:
 lo=0;walln[i]=0
 for k,hi in zip(P[i][::2],P[i][1::2]):
  if k>=32768:
   for r in range(lo,hi):base[i,r]=pl[r,pc[k]];kind[i,r]=1 if k&1 else 2
  elif k:walln[i]+=1
  lo=hi
# Actual G source plane lookup, validated separately against native AP.
cache={}
def gg(x,y,d):
 c=int((x+800)//32)+160*int((-2016-y)//32);xx=int((x+800)%32*8)//32;yy=int((-2016-y)%32*8)//32;ph=0 if 3<=xx<5 and 3<=yy<5 else 1+(yy//4)*2+xx//4;k=(c,ph,d)
 if k not in cache:
  a=st[ci[c]];q=np.array([G.resolve(x,y,d,int(v)&255,int(v)>>8)for v in a]);cache[k]=(C[q],cat[np.arange(18)[None,:],C[q]&63])
 return cache[k]
# Geometry-identity plus actual old plane selector overrides; no wall
# color, U, or live game state encoded. Exact G plane shared category.
K={};uniq={};rows=[];planes_changed=0;plane_shared=0;tot=0
h=np.arange(512);g0=h//2;g1=(h+1)//2%256
for j in range(32):
 for i in range(48):
  x=1472+4*i+2;y=-2432-4*j-2
  for d in (0,1):
   ss=S[j//2,i//2,d];v,k=gg(x,y,d);ref0=v[g0];ref1=v[g1];kind0=k[g0];kind1=k[g1];kk=kind[ss];bb=base[ss];m0=(kk>0)&(kk==kind0);m1=(kk>0)&(kk==kind1);p0=np.where(m0,ref0,bb);p1=np.where(m1,ref1,bb);tot+=len(ss)*18*2;plane_shared+=int(m0.sum()+m1.sum());planes_changed+=int((p0!=bb).sum()+(p1!=bb).sum())
   z=[]
   for a,b,c in zip(ss,p0,p1):
    aa=int(a);ka=(aa,b.tobytes());kb=(aa,c.tobytes());
    x0=uniq.setdefault(ka,len(uniq));x1=uniq.setdefault(kb,len(uniq));z.append((x0,x1))
   rows.append(z)
a=np.array(rows,np.uint32).reshape(-1,256,2);u=np.unique(a,axis=0);runs=np.any(np.diff(u,axis=1)!=0,axis=2).sum(1)+1;# pair IDs use 2x16 bits, 1 angle end
nwall=sum(walln[k[0]] for k in uniq);progbytes=20*len(uniq)+3*nwall;dirbytes=len(rows)*2*3;rb=int(runs.sum()*5+len(u)*16*2);basebytes=int(L['allocated_bytes']);print(dict(source_anchors=1536,actual_G_phase_cell_door_combinations=len(cache),shared_plane_rows=int(plane_shared),plane_override_changed_rows=int(planes_changed),total_geometry_rows=int(tot),merge_unique_programs=len(uniq),unique_half_angle_paired_records=len(u),pair_runs=int(runs.sum()),pair_RLE_bytes=rb,program_payload_bytes=progbytes,directory_bytes=dirbytes,existing_V35_allocated_bytes=basebytes,existing_RLE_payload=L['actual_allocated_payload_bytes']['angle_path_rle'],existing_program_payload=L['actual_allocated_payload_bytes']['span_programs'],total_optimistic_merged_bytes=basebytes-L['actual_allocated_payload_bytes']['angle_path_rle']-L['actual_allocated_payload_bytes']['span_programs']+rb+progbytes+dirbytes))
