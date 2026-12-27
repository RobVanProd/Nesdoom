"""Shared screen-relative projection corrections. The source world ray
latent ID is still nine bits. A fixed physically-derived FOV zone
selects center/middle/outer projection of that latent profile, each
represented by an existing native material column. Two 9-bit maps
(1152 bytes), no extra view lattice, art or mapper. Fit across every
source state and heading, then optimize latent source residuals in
actual full-pixel three-zone space. No controller route supplied.
"""
import argparse,sys,json,hashlib,shutil
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from radial_source import FastWad
from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('radial');p.add_argument('adaptive');p.add_argument('initial');p.add_argument('global_rom');p.add_argument('global_build');p.add_argument('out');p.add_argument('--workers',type=int,default=7);p.add_argument('--lambda-x',type=float,default=3.2);p.add_argument('--rounds',type=int,default=2);a=p.parse_args()
B=Path(a.radial);A=Path(a.adaptive);I0=Path(a.initial);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
J=json.load(open(A/'layout.json'));states=np.array(J['states_world']);oldgrid=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);I=np.load(I0/'ray-ids.npy');S=np.load(A/'profile-selectors.npy');Q=np.load(A/'profile-rgb.npy').astype(np.float32);N=len(states)
G=GlobalStrip(a.global_rom,a.global_build);old=np.load(B/'strips.npy',mmap_mode='r')
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
chr=Path(a.global_rom).read_bytes()[16+1048576:];pat=np.empty((18,64,8,8),np.uint8)
for r in range(18):
 for b in range(64):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16];pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,256,8,8,3)
OFF=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);g=(np.abs((OFF+128)%256-128)//8).clip(0,2).astype(np.uint8);cos=np.cos(OFF*2*np.pi/256);fac=np.array([cos[g==j].mean()for j in range(3)]);mass=np.array([(g==j).mean()for j in range(3)],np.float32);print('physical screen zone',g.tolist(),'cos',fac,'weights',mass,flush=True)
def project(v,c):
 yy=(np.arange(144)+.5-72)*c+71.5;xx=(np.arange(8)+.5-4)*c*c+3.5;yl=np.floor(yy).astype(int);xl=np.floor(xx).astype(int);yh=np.minimum(143,yl+1);xh=np.minimum(7,xl+1);f=(yy-yl)[None,:,None,None].astype(np.float32);h=(xx-xl)[None,None,:,None].astype(np.float32)
 z=v[:,yl,:,:].astype(np.float32)*(1-f)+v[:,yh,:,:].astype(np.float32)*f
 return np.round(z[:,:,xl,:]*(1-h)+z[:,:,xh,:]*h).astype(np.uint8)
def init():
 global W
 W=FastWad(a.wad)
def one(q):
 i,x,y,d=q;v,*_=W.view_radial(x,y,int(d));v=v.reshape(144,128,8,3).transpose(1,0,2,3).copy();return i,np.stack([project(v,c)for c in fac])
SRC=np.empty((3,N,128,144,8,3),np.uint8);ORIG=np.empty((N,128,144,8,3),np.uint8);w=np.ones(N,np.float32);tasks=[];anchors={}
for i,(x,y,d)in enumerate(states):
 u=int((x-1456)//8);v=int((-2432-y)//8);j=int(oldgrid[int(d),v,u]);xx=1456+(u+.5)*8
 if x==xx and j!=65535:
  for z,c in enumerate(fac):SRC[z,i]=project(old[j],c)
 else:tasks.append((i,x,y,d))
 q=G.appearances(x,y,int(d),np.arange(128)*2)
 if q is not None:
  ORIG[i]=np.clip(opt[np.arange(18)[None,:],G.cols[q]].reshape(128,144,8,3),0,255).astype(np.uint8);w[i]=np.clip((min(x-1456,1664-x)-4)/J['ramp'],0,1)
 else:ORIG[i]=0
 anchors.setdefault((y,d),[]).append(i)
with Pool(a.workers,initializer=init)as pool:
 for i,v in pool.imap(one,tasks,chunksize=2):SRC[:,i]=v
for i,(x,y,d)in enumerate(states):
 if G.appearances(x,y,int(d),np.arange(128)*2)is None:ORIG[i]=SRC[1,i]
print('source samples',N,'fresh',len(tasks),flush=True)
qflat=Q.reshape(512,-1);dim=qflat.shape[1];norm=(qflat*qflat).sum(1);F=qflat.T.copy()
def target(z,i):
 return SRC[z,i].astype(np.float32)*w[i]+ORIG[i].astype(np.float32)*(1-w[i])
def fitmap():
 M=np.tile(np.arange(512,dtype=np.uint16),(3,1));cnt=np.bincount(I.ravel(),minlength=512)
 for z in (0,2):
  mean=np.zeros((512,144,8,3),np.float64)
  for i in range(N):np.add.at(mean,I[i],target(z,i))
  mean=(mean/np.maximum(1,cnt)[:,None,None,None]).astype(np.float32).reshape(512,-1)
  # Center/edge appearance chosen from existing material strips. If a
  # latent ID is unused, exact identity, never uninitialized content.
  D=(mean*mean).sum(1)[:,None]+norm[None]-2*mean@F
  v=D.argmin(1).astype(np.uint16);v[cnt==0]=np.flatnonzero(cnt==0);M[z]=v
 return M
M=np.tile(np.arange(512,dtype=np.uint16),(3,1))
def report():
 u=[];vv=[]
 for i in range(N):
  r=[Q[M[z,I[i]]]-SRC[z,i].astype(np.float32)for z in range(3)];u.append(sum(float(((Q[M[z,I[i]]]-target(z,i))**2).mean())*mass[z]for z in range(3)))
  x,y,d=states[i]
  js=[j for j in anchors[(y,d)]if 0<states[j,0]-x<=8]
  if js:
   j=min(js,key=lambda j:states[j,0]);vv.append(sum(float(((r[z]-(Q[M[z,I[j]]]-SRC[z,j].astype(np.float32)))**2).mean())*mass[z]for z in range(3)))
 return dict(source_blend_MSE=float(np.mean(u)),x_neighbor_residual_MSE=float(np.mean(vv)),nonidentity_center=int((M[0]!=np.arange(512)).sum()),nonidentity_outer=int((M[2]!=np.arange(512)).sum()))
rep=[report()];print('before',rep[-1],flush=True)
# Physically constrained shared mapping, then exact source-X chain DP
# over the latent ID. Top 16 unary + old/neighbor candidate vocabulary
# makes this a bounded approximation to the full chain.
for rnd in range(a.rounds):
 M=fitmap();print('map',rnd,report(),flush=True)
 prev=I.copy();D=np.stack([qflat[M[z]] for z in range(3)]);DF=D.transpose(0,2,1).copy();DN=(D*D).sum(2);DQ=sum(mass[z]*np.maximum(0,DN[z,:,None]+DN[z,None,:]-2*D[z]@D[z].T)/dim for z in range(3))
 un=[];nn=[]
 for i in range(N):
  U=np.zeros((128,512),np.float32)
  for z in range(3):
   T=target(z,i).reshape(128,-1);U+=mass[z]*((T*T).sum(1)[:,None]+DN[z,None]-2*T@DF[z])/dim
   if min(states[i,0]-1456,1664-states[i,0])<=6:
    T=ORIG[i].reshape(128,-1).astype(np.float32);U+=1.7*mass[z]*((T*T).sum(1)[:,None]+DN[z,None]-2*T@DF[z])/dim
  un.append(U);nn.append(np.argpartition(U,15,axis=1)[:,:16].astype(np.uint16))
 H=np.arange(128)[:,None]
 for key,row in anchors.items():
  idx=sorted(row,key=lambda j:states[j,0]);chains=[];chain=[]
  for j in idx:
   if chain and states[j,0]-states[chain[-1],0]>8:chains.append(chain);chain=[]
   chain.append(j)
  if chain:chains.append(chain)
  for chain in chains:
   cand=[]
   for k,i in enumerate(chain):
    z=[nn[i],prev[i,:,None]]
    if k:z.append(nn[chain[k-1]][:,:4])
    if k+1<len(chain):z.append(nn[chain[k+1]][:,:4])
    cand.append(np.concatenate(z,axis=1))
   cost=un[chain[0]][H,cand[0]];backs=[]
   for k in range(1,len(chain)):
    i,j=chain[k],chain[k-1];A0,B0=cand[k-1],cand[k];proj=np.zeros((128,512),np.float32)
    for z in range(3):
     ds=(SRC[z,i].astype(np.float32)-SRC[z,j].astype(np.float32)).reshape(128,-1);proj+=mass[z]*(ds@DF[z])/dim
    pair=DQ[A0[:,:,None],B0[:,None,:]]-2*(proj[H,B0][:,None,:]-proj[H,A0][:,:,None])
    lam=a.lambda_x*4/(states[i,0]-states[j,0]);Z=cost[:,:,None]+lam*pair;backs.append(Z.argmin(1));cost=un[i][H,B0]+Z.min(1)
   z=cost.argmin(1);I[chain[-1]]=cand[-1][np.arange(128),z]
   for k in range(len(chain)-2,-1,-1):
    z=backs[k][np.arange(128),z];I[chain[k]]=cand[k][np.arange(128),z]
 rep.append(report());print('latent chain',rnd,rep[-1],flush=True)
for k in ['grid.bin','profile-selectors.npy','profile-rgb.npy']:shutil.copyfile(A/k,O/k)
np.save(O/'ray-ids.npy',I);np.save(O/'projection-map.npy',M);g.tofile(O/'projection-zones.bin')
J.update(fov_factorized=True,projection_source_cosines=fac.tolist(),projection_zone_weights=mass.tolist(),projection_map_bytes=1152,projection_reports=rep,lambda_x=a.lambda_x,rounds=a.rounds,physical_unique_rows=len(np.unique(I,axis=0)),rays_sha256=hashlib.sha256(I.tobytes()).hexdigest(),mapping_SHA256=hashlib.sha256(M.tobytes()).hexdigest(),unchanged_dictionary=True)
(O/'layout.json').write_text(json.dumps(J,indent=2));print({k:v for k,v in J.items()if k!='states_world'},flush=True)
