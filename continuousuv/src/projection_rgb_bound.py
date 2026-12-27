"""Independent original texture projection through the actual source wall
plane at true player pose. Two visibility controls: true source dominant
line (free oracle), or line selected at center of the *same* physical
cell with exact door/yaw/screen ray. No brightness fitting or sampled
view atlas. Both use live geometric U/V/depth at the actual pose.

Score native 4-color palettes with unlimited per-tile patterns (optimistic)
and the existing V31G shared row CHR patterns (actual representable).
This is an offline quality/capacity bound; no native lookup/selection code,
no real ROM visual improvement claimed.
"""
import argparse,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('plane');p.add_argument('oracle');p.add_argument('parent_rom');p.add_argument('worldbuild');p.add_argument('floorbuild');p.add_argument('out');a=p.parse_args();P=Path(a.plane);O=Path(a.oracle);B=Path(a.worldbuild);F=Path(a.floorbuild)
dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);dd=np.dtype([('line','<u2'),('side','<u2'),('tex','<u2'),('ztop','<i2'),('eye','<i2'),('u','<f4'),('v','<f4'),('depth','<f4'),('part','u1'),('lo','u1'),('hi','u1')])
A0=np.fromfile(P/'tasks.bin',dt);H=np.load(P/'held.npy');idx=np.flatnonzero(H);A=A0[idx];V0=np.memmap(O/'view-lines.bin',dd,mode='r',shape=(len(A0),18));C0=np.memmap(O/'center-view-lines.bin',dd,mode='r',shape=(len(A0),18));V=V0[idx];C=C0[idx];X0=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(A0),144,8,3));mask0=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(A0),18,3));mask=mask0[idx];nativecat=np.load(P/'native-categories.npy')[idx];cat0=np.load(F/'categories.npy');columns=np.load(F/'columns.npy');sel=columns[A['app']]
f=open(P/'source.txt');nt,nl,ns,nsec,*_=map(int,f.readline().split());T=np.array([list(map(int,f.readline().split()))for _ in range(nt)]);L=np.array([list(map(int,f.readline().split()))for _ in range(nl)]);S=np.array([list(map(int,f.readline().split()))for _ in range(ns)]);Sec=np.array([list(map(int,f.readline().split()))for _ in range(nsec)]);tex=np.memmap(P/'textures.rgb',np.uint8,mode='r')
rom=Path(a.parent_rom).read_bytes();P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3);PA=PAL.mean(0);LUMA=np.array([.2126,.7152,.0722],np.float32)
def unpack(r,b):
 z=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def dominant(x):
 r=np.argmin(np.where(x['line']!=65535,abs(np.arange(18)-8.5),100),axis=1);return x[np.arange(len(x)),r]
true=dominant(V);center=dominant(C);aa=-A['yaw'].astype(float)*2*np.pi/256;t=(A['phase'].astype(float)[:,None]*8+np.arange(8)[None,:]+.5-128)/192.;rx=np.cos(aa)[:,None]+np.sin(aa)[:,None]*t;ry=np.sin(aa)[:,None]-np.cos(aa)[:,None]*t;ray=np.stack([rx,ry],2);pos=np.stack([A['x'],A['y']],1);eye=true['eye'].astype(float)
def ceilings(i):
 q=Sec[i];d=q[:,5];return np.where((d>=0)&((A['door']&(1<<np.maximum(0,d)))!=0),q[:,6],q[:,1])
def project(D):
 li=np.minimum(D['line'],nl-1);si=np.minimum(D['side'],ns-1);ti=np.minimum(D['tex'],nt-1);lv=L[li,2:4]-L[li,:2];p=L[li,:2];length=np.linalg.norm(lv,axis=1);norm=np.stack([lv[:,1],-lv[:,0]],1);dist0=((p-pos)*norm).sum(1);den=(ray*norm[:,None,:]).sum(2);dep=np.divide(dist0[:,None],den,out=np.full_like(den,-1),where=abs(den)>1e-12);hit=pos[:,None,:]+ray*dep[:,:,None];v=((hit-p[:,None,:])*lv[:,None,:]).sum(2)/(length[:,None]**2);flip=L[li,5]!=si;front=((pos-p)*norm).sum(1);ok=(D['line']!=65535)[:,None]&(dep>.001)&(v>=0)&(v<=1)&np.where(flip,front<=1e-8,front>=-1e-8)[:,None]
 u=np.where(flip[:,None],1-v,v)*length[:,None]+S[si,0][:,None];own=S[si,5];other=np.where(flip,L[li,5],L[li,6]);nxt=S[np.minimum(other,ns-1),5];ce=ceilings(own);fl=Sec[own,0];nf=Sec[nxt,0];nc=ceilings(nxt)
 part=D['part'];lo=fl.copy();hi=ce.copy();lo[part==2]=np.maximum(fl,nc)[part==2];hi[part==3]=np.minimum(ce,nf)[part==3];ok&=((hi>lo)&((part==1)|(part==4)|((other!=65535)&(nc>nf))))[:,None]
 # Source geometry eye is actual player sector, not center snapped eye.
 # Use physical section z top: source lower wall starts at next floor,
 # upper/middle at own sector ceiling. Actual door state used above.
 ztop=np.where(part==3,nf,ce);z=eye[:,None,None]+(72-(np.arange(144)[None,:,None]+.5))*dep[:,None,:]/192.;vv=ztop[:,None,None]-z+S[si,1][:,None,None];inside=np.broadcast_to(ok[:,None,:],z.shape)&(z>=lo[:,None,None])&(z<=hi[:,None,None]);w=T[ti,0];hh=T[ti,1];ui=np.trunc(u).astype(np.int64)%w[:,None];vi=np.trunc(vv).astype(np.int64)%hh[:,None,None];off=T[ti,2][:,None,None]+(vi*w[:,None,None]+ui[:,None,:])*3;col=tex[off[:,:,:,None]+np.arange(3)];light=np.clip((.35+.65*Sec[own,4][:,None]/255)/(1+np.maximum(0,dep)/2200),.22,1.);rgb=np.trunc(col*light[:,None,:,None]).astype(np.uint8)
 return rgb,inside,dep
print('projecting actual physical planes...',flush=True);proj={k:project(x)for k,x in [('true_line',true),('center_line',center)]}
# Actual row patterns/palette from the hardware dictionary. Existing G
# nonwall pattern banks not repurposed; no use of held source data to train.
sumv=collections.defaultdict(lambda:np.zeros(6,np.float64));counts=collections.Counter()
for r in range(18):
 pat=np.stack([unpack(r,b)for b in range(64)]);wall=np.where(cat0[r]==3)[0]
 # Actual matched source+native wall tiles and ≥56 true wall pixels.
 valid=(nativecat[:,r]==3)&(V[:,r]['line']!=65535)&(mask[:,r,2]>=56)
 j=np.flatnonzero(valid);Y=X0[idx[j],r*8:r*8+8].astype(np.float32);g=sel[j,r];dep=V[j,r]['depth'];oldpat=pat[g&63];old=np.stack([PAL[c,g[:,None,None]>>6,oldpat] for c in range(2)])
 cand=[(p,b)for p in range(4)for b in wall];CP=np.stack([PA[p,pat[b]]for p,b in cand]);flat=CP.reshape(len(cand),192);norm=(flat*flat).sum(1)
 pred={'G':old};counts['held_matched_tiles']+=len(j)
 for k,(R,inside,_)in proj.items():
  good=inside[j,r*8:r*8+8].all((1,2));jj=np.flatnonzero(good);counts[k+'_full_projectable_tiles']+=len(jj);im=R[j[jj],r*8:r*8+8].astype(np.float32);free0=old.copy();dict0=old.copy()
  if len(jj):
   costs=((im[:,None,:,:,None,:]-PA[None,:,None,None,:,:])**2).sum(5);bits=costs.argmin(4);p0=costs.min(4).sum((2,3)).argmin(1);V0=bits[np.arange(len(jj)),p0]
   for core in (0,1):free0[core,jj]=PAL[core,p0[:,None,None],V0]
   for lo in range(0,len(jj),2048):
    chunk=im[lo:lo+2048].reshape(-1,192);d=(chunk*chunk).sum(1)[:,None]+norm[None,:]-2*chunk@flat.T;k0=d.argmin(1);cp=np.array([cand[k]for k in k0]);q=pat[cp[:,1]];dq=jj[lo:lo+len(chunk)]
    for core in (0,1):dict0[core,dq]=PAL[core,cp[:,0,None,None],q]
  pred[k+'_free_pattern']=free0;pred[k+'_G_dictionary']=dict0
 y=Y@LUMA
 for k,pr in pred.items():
  for c in (0,1):
   im=pr[c];v=im@LUMA;err=((im-Y)**2).mean((1,2,3));g=.5*(((np.diff(y,axis=1)-np.diff(v,axis=1))**2).mean((1,2))+((np.diff(y,axis=2)-np.diff(v,axis=2))**2).mean((1,2)));yv=y-y.mean((1,2),keepdims=True);vv=v-v.mean((1,2),keepdims=True);co=(yv*vv).mean((1,2))/np.maximum(1,yv.std((1,2))*vv.std((1,2)));e0=np.mean(abs(np.diff(y,axis=1)),axis=(1,2))+np.mean(abs(np.diff(y,axis=2)),axis=(1,2));e1=np.mean(abs(np.diff(v,axis=1)),axis=(1,2))+np.mean(abs(np.diff(v,axis=2)),axis=(1,2))
   for group,m in [('all',np.ones(len(j),bool)),('near',dep<128),('mid',(dep>=128)&(dep<320)),('far',dep>=320)]:
    sumv[(k,c,group)]+=np.array([m.sum(),err[m].sum(),g[m].sum(),co[m].sum(),e0[m].sum(),e1[m].sum()])
 print('row',r,'held',len(j),flush=True)
out={'counts':dict(counts),'methods':{}}
for (k,c,group),v in sumv.items():out['methods'].setdefault(k,{}).setdefault(('nestopia','fceumm')[c],{})[group]=dict(tiles=int(v[0]),RGB_MSE=v[1]/max(1,v[0]),gradient_MSE=v[2]/max(1,v[0]),luma_corr=v[3]/max(1,v[0]),source_edge=v[4]/max(1,v[0]),predicted_edge=v[5]/max(1,v[0]))
out['note']='Native palette and G shared wall-row pattern choices are evaluated against real sealed source pixels. Pixel predictions use exact source texture, world U/V and perspective depth on one wall plane, true or exact center identity. Other source wall layers and unavailable finite projections fall back to V31G. This is an optimistic host bound, not a native implementation.'
Path(a.out).write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
