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
# Plane-only source profiles are reusable 18 selector bytes + category.
# IDs independent of any physical view. For each combination of original
# G phase, 256 absolute directions and V35 physical geometry, derive
# exact common plane base. Evaluate factorization rather than merged
# geometry path atlas.
profiles={};templates={};bind=collections.defaultdict(dict);ptable={};maxpairs=0
h=np.arange(512);g0=h//2;g1=(h+1)//2%256
for j in range(32):
 for i in range(48):
  x=1472+4*i+2;y=-2432-4*j-2
  for d in (0,1):
   ss=S[j//2,i//2,d];v,k=gg(x,y,d);u=[]
   for a,b in zip(v,k):
    key=(np.where(b!=3,a,0).tobytes(),np.where(b!=3,b,0).tobytes());u.append(profiles.setdefault(key,len(profiles)))
   u=np.array(u,np.uint16);ptable[(int((x+800)//32)+160*int((-2016-y)//32),int((x+800)%32)//4,int((-2016-y)%32)//4,d)]=u
   kk=kind[ss];bb=base[ss]
   for idx in (g0,g1):
    vv=v[idx];kk0=k[idx];m=(kk>0)&(kk==kk0);p=np.where(m,vv,bb)
    for a,b,z in zip(ss,u[idx],p):
     a=int(a);b=int(b);q=templates.setdefault(z.tobytes(),len(templates));old=bind[a].setdefault(b,q);assert old==q
num=sum(len(v)for v in bind.values());mx=max(map(len,bind.values()));pt=np.unique(np.array(list(ptable.values())),axis=0);report=dict(reusable_G_plane_profiles=len(profiles),shared_plane_only_templates=len(templates),distinct_geometry_to_G_plane_pairs=num,max_G_plane_pairs_per_geometry=mx,median_pairs=float(np.median([len(v)for v in bind.values()])),unique_G_absolute_angle_profile_rows=len(pt),G_direct_rows_bytes=int(pt.size*(1 if len(profiles)<=256 else 2)),mapping_bytes=num*(1 if len(profiles)<=256 else 2)+num*(1 if len(templates)<=256 else 2),template_bytes=18*len(templates),source_only=True)
print(report)
