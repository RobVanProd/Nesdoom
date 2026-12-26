"""Bounded exact world-U art variants packed in the same stock MMC5.
No new runtime branch, mapper work, or per-frame attribute upload.
Preserve all V20 old strip bytes, geometry; local palettes improve physically projected true source patches, gated
and subcell states, all dense rows. Use only free CHR slots or existing
same-category native tiles for new source-anchored selector IDs.
"""
import argparse,json,re,struct,hashlib,math,collections
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('baseline');p.add_argument('base_build');p.add_argument('base_art');p.add_argument('uv_build');p.add_argument('recover');p.add_argument('selection');p.add_argument('build');p.add_argument('out');a=p.parse_args()
B=Path(a.base_build);A=Path(a.base_art);U=Path(a.uv_build);O=Path(a.build)
base=Path(a.baseline).read_bytes();S=16+1048576;chrdata=bytearray(base[S:]);D=np.load(A/'appearance-training.npz');cols=D['columns'];N=len(cols);assert N==6144
T=json.load(open(A/'exram-row-tiles.json'));meta=[list(x)for x in T];Q=np.load(a.selection);V=np.load(a.recover);R=Q['rows'];origR=Q['base'];keys=Q['keys'];K=len(keys);assert K==24 and np.array_equal(R[Q['direct']],origR[Q['direct']])
raw=np.loadtxt(U/'profiles.txt',dtype=np.int32);rid=V['raw'];profiles=raw[rid];txnames=json.load(open(U/'source-texture-names.json'));W=Wad(a.wad)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.mean([np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in s],np.float32).reshape(4,4,3)for s in (P0,P1)],axis=0)
L=np.array([.2126,.7152,.0722],np.float32);dither=(np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32),(2,2))+.5)/16
def unpack(b,r):
 v=chrdata[b*4096+(160+r)*16:b*4096+(160+r+1)*16];return np.array([[((v[y]>>(7-x))&1)|(((v[y+8]>>(7-x))&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
def pack(z):return bytes(sum(((int(z[y,x])>>k)&1)<<(7-x)for x in range(8))for k in (0,1)for y in range(8))
def quant(im,pal,mode=0):
 d=((im[:,:,None]-pal[None,None])**2).sum(3);o=d.argsort(2);i=o[:,:,0]
 if not mode:return i
 j=o[:,:,1];v=pal[j]-pal[i];q=((im-pal[i])*v).sum(2)/np.maximum(1,(v*v).sum(2));return np.where(q>dither,j,i)
def project(z):
 tid,u,v,dc,sl,sign,light=map(int,z);tex=W.texture(txnames[tid].encode());h,w,_=tex.shape
 d0=max(4,dc*4.);ratio=sl*.5;dx=(np.arange(8)+.5-4)/192;dep=d0/np.maximum(.1,1+ratio*dx)
 ux=u+dep*dx*np.sqrt(1+ratio*ratio)*sign;vv=v+(np.arange(144)+.5-72)[:,None]/192*dep[None,:]
 A=tex[np.floor(vv).astype(int)%h,np.floor(ux).astype(int)[None,:]%w].astype(np.float32);light=max(.22,min(1.,(.35+.65*light/8)/(1+d0/2200)))
 return np.clip(A*light,0,255)
# Select one whole physically projected source strip medoid per world
# texture/quarter-U signature. A single real source sample controls all
# rows, rather than selecting independent random 8x8 patches.
train=V['train_cells'];newC=cols[keys[:,0]].copy();there=[];held=[];represent=[]
for k,(parent,tid,ph)in enumerate(keys):
 where=(R==N+k);assert np.all(profiles[where,14]==tid)
 fit=profiles[where&train[:,None],14:21];test=profiles[where&~train[:,None],14:21]
 assert len(fit)
 # Uniform deterministic subset of actual source profiles, independent
 # holdout cells; preserve coherent vertical texture geometry.
 fit=fit[np.linspace(0,len(fit)-1,min(len(fit),256)).astype(int)];test=test[np.linspace(0,len(test)-1,min(len(test),128)).astype(int)]
 im=np.array([project(z)for z in fit]);target=im.mean(0);Y=im@L
 e=(np.abs(np.diff(Y,axis=1)).mean((1,2))+np.abs(np.diff(Y,axis=2)).mean((1,2)))*.5
 cost=((im-target)**2).mean((1,2,3))+8*(e-np.median(e))**2
 cost[e<.85*np.median(e)]=np.inf
 ix=int(np.argmin(cost))
 there.append(im[ix].reshape(18,8,8,3));held.append(np.array([project(z).reshape(18,8,8,3)for z in test]));represent.append(dict(id=N+k,parent=int(parent),texture=txnames[tid],quarter_U=int(ph),representative=fit[ix].tolist(),training_count=int((where&train[:,None]).sum()),held_count=int((where&~train[:,None]).sum())))
target=np.array(there)
def iswall(t):return not (208<=(t&255)<224)
def f(im):y=im@L;return (np.diff(y,axis=0),np.diff(y,axis=1))
def loss(im,z,pal):
 a=pal[z];x0,x1=f(im);y0,y1=f(a)
 return float(((im-a)**2).mean()+.9*(((x0-y0)**2).mean()+((x1-y1)**2).mean())/2)
claimed=[];used=collections.Counter()
for r in range(15):
 oldbanks=np.bincount(cols[:,r]&63,minlength=62);free=[b for b in range(62)if not oldbanks[b]]
 eligible= [k for k in range(K)if iswall(T[r][newC[k,r]&63])]
 choices={}
 for k in eligible:
  im=target[k,r];old=int(newC[k,r])&63
  candidate=[b for b in range(62)if oldbanks[b]and iswall(T[r][b])]
  # Choose true local four-color ramp including neutral gray portions
  # inside bronze textures and blue portions inside computer displays.
  # Uniform source material label is not a color constraint here.
  A=[];Z=[]
  for pi,pal in enumerate(P):
   for b in candidate:A.append((loss(im,unpack(b,r),pal),b,pi))
   for z in (quant(im,pal,0),quant(im,pal,1)):Z.append((loss(im,z,pal),z,pi))
  e0,near,pi0=min(A,key=lambda x:x[0]);e1,native,pi1=min(Z,key=lambda x:x[0])
  choices[k]=(near,native,e0-e1,pi0,pi1,old)
 # Free original pattern slots are actual unused selector rows; replace
 # only when that physically projected patch wins. Others use existing
 # same-category CHR art bank, retaining original palette per row.
 for k in sorted(eligible,key=lambda k:-choices[k][2]*represent[k]['training_count']):
  b,z,gain,pi,pi1,old=choices[k]
  if free and gain>1:
   pi=pi1;b=free.pop(0);offset=b*4096+(160+r)*16;chrdata[offset:offset+16]=pack(z);meta[r][b]=64;claimed.append(dict(row=r,bank=b,new_id=N+k,training_gain=gain))
   # Same new true tile is available to later variants sharing palette.
  else:
   candidates=[b for b in range(62)if oldbanks[b]and iswall(T[r][b])]+[x['bank']for x in claimed if x['row']==r]
   b,pi=min(((b,pi)for b in candidates for pi in range(4)),key=lambda item:loss(target[k,r],unpack(item[0],r),P[item[1]]))
  newC[k,r]=pi*64+b;used[k]+=int(b!=old)
# Audit all old reachable pattern bytes unchanged; rows 15..17 and
# all non-wall categories unchanged, original source palette identity.
assert np.array_equal(newC[:,15:],cols[keys[:,0],15:])
assert np.array_equal(newC[:,15:]>>6,cols[keys[:,0],15:]>>6)
for r in range(15):
 for old in set(cols[:,r]&63):
  pos=int(old)*4096+(160+r)*16;assert chrdata[pos:pos+16]==base[S+pos:S+pos+16]
 for k in range(K):
  if not iswall(T[r][cols[keys[k,0],r]&63]):assert newC[k,r]==cols[keys[k,0],r]
allC=np.concatenate([cols,newC]);artAudit={}
for tag in ('original','variant'):
 total=grad=cnt=0.;groups=[]
 for k,q in enumerate(held):
  if not len(q):continue
  old=cols[keys[k,0]];c=old if tag=='original'else newC[k]
  mask=np.array([iswall(T[r][old[r]&63]) and r<15 for r in range(18)])
  img=np.array([P[int(c[r])>>6][unpack(int(c[r])&63,r)]for r in range(18)])
  src=q[:,mask];out=img[None,mask];err=float(((src-out)**2).mean());n=int(src.shape[0]*src.shape[1]);total+=err*n;cnt+=n
  a0=src@L;a1=out@L;ge=float(((np.diff(a0,axis=2)-np.diff(a1,axis=2))**2).mean()+((np.diff(a0,axis=3)-np.diff(a1,axis=3))**2).mean())*.5;grad+=ge*n
  groups.append(dict(id=N+k,held_sample_rows=n,raw_RGB_MSE=err,gradient_MSE=ge))
 artAudit[tag]=dict(raw_RGB_MSE=total/max(1,cnt),gradient_MSE=grad/max(1,cnt),held_rows=int(cnt),groups=groups)
# Repack compressed rows exactly; native direct palettes/refs unchanged.
oldRaw=[(B/f'raw{i}.bin').read_bytes()for i in range(112)];cfg=json.load(open(B/'packing.json'));dense=Q['direct'];blocks={};data=bytearray();refs=bytearray()
for i in np.flatnonzero(~dense):
 for rr in R[i].reshape(-1,4):
  k=tuple(map(int,rr))
  if k not in blocks:blocks[k]=len(blocks);data.extend(struct.pack('<4H',*k))
  refs.extend(struct.pack('<H',blocks[k]))
assert len(refs)==cfg['compressed_row_bytes'] and len(blocks)==35699,(len(blocks),len(refs))
def bankify(blob):return [blob[i:i+8192]for i in range(0,len(blob),8192)]
assert len(bankify(refs))==45 and len(bankify(data))==35
# Existing final art pages preserved byte-for-byte. The added page
# bank contains the variant top tiles and zeroed unused appearance IDs.
appearance=bytearray()
for page in range(2*((len(allC)+511)//512)):
 for r in range(16):
  for j in range(256):
   i=page*256+j;appearance.append(allC[i,r]if i<len(allC)else 0)
assert bytes(appearance[:12*8192])==base[16+105*8192:16+117*8192]
newRaw=oldRaw[:12]+bankify(refs)+bankify(data)+bankify(appearance)+oldRaw[103:110]
assert len(newRaw)==112,len(newRaw)
for i,b in enumerate(newRaw):(O/f'raw{i}.bin').write_bytes(b)
outer=(B/'free-art0.bin').read_bytes();assert len(outer)==6144+768
newOuter=outer[:N]+bytes(outer[int(k[0])]for k in keys);newOuter+=b'\0'*((-len(newOuter))%256);bottom=len(newOuter);newOuter+=outer[N:];assert len(newOuter)<=8192
(O/'free-art0.bin').write_bytes(newOuter)
m=(B/'free-art1.bin').read_bytes();(O/'free-art1.bin').write_bytes((m[:N]+bytes(m[int(k[0])]for k in keys)).ljust(8192,b'\xff'))
region=(B/'region.inc').read_text()
for var,delta in [('APPEARBASE',1),('USEBANK',2),('PICKUPBANK',2),('MULTIBANK',2),('BOTTOMBASE',bottom-N)]:
 region=re.sub(rf'({var}=)(\d+)',lambda m:m[1]+str(int(m[2])+delta),region)
for var in ['singleBank','patchBank']:
 region=re.sub(rf'({var}: .byte )([0-9,]+)',lambda m:m[1]+','.join(str(int(z)+2)for z in m[2].split(',')),region)
(O/'region.inc').write_text(region);(O/'tiles-exram-hud.chr').write_bytes(chrdata)
# Exposed metadata for independent native raster/geometry audits.
angles=D['angle_apps'].copy();sel=R!=origR;angles[sel]=R[sel];np.savez_compressed(O/'appearance-training.npz',cells=D['cells'],angle_apps=angles,columns=allC)
(O/'exram-row-tiles.json').write_text(json.dumps(meta))
print(json.dumps(dict(variants=represent,variant_rows_changed=[int(used[k])for k in range(K)],new_patterns=claimed,heldout=artAudit,raw_banks=len(newRaw),blocks=len(blocks),old_selector_bytes_preserved=N*18,authentic_texture_quarter_U_rays=int(sel.sum()),note='Same original source collision, gate states, dense rows, patch states and per-frame runtime primitives. Appearance variants only for current coarse source cell/angle lookup; no claim of true continuous subcell UV. Art quantization chooses existing same-category selector or a provably unused CHR slot.'),indent=2))
