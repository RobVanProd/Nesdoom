"""Bounded planar-source codebook, no route-indexed view images.
Quantize camera to 4u and source ray intersection to 4u, use shared
material/depth/U profiles and leave open portal rays to existing engine.
Compare actual source projection on held-out input poses. Offline architectural
prototype, not a claimed executable native renderer."""
import sys, numpy as np, math, csv,json,subprocess,argparse
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('rom');p.add_argument('pad');p.add_argument('trace');p.add_argument('ram');p.add_argument('native');p.add_argument('out');args=p.parse_args()
out=Path(args.out);out.mkdir(exist_ok=True);w=Wad(args.wad)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in P0],np.float32).reshape(4,4,3)
chr=Path(args.rom).read_bytes()[16+1048576:]
pat=np.empty((18,62,8,8),np.uint8)
for r in range(18):
 for b in range(62):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16]
  pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,248,8,8,3)
OF=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23],int)
# Same codebook for every pose/angle; 5 material/sector combinations.
D=np.array([4,8,12,16,20,24,28,32,40,48,56,64,72,80,88,96,112,128,144,160,192,224,256,320])
M=[(b'STARTAN3',3,56),(b'STARGR1',0,56),(b'BIGDOOR2',3,0),(b'BIGDOOR2',0,0),(b'DOORTRAK',4,0)]
# Geometric wall strips: for each material, normal projected depth and
# source U. In partial-wall rows use source plane colors as a bounded
# local approximation; no pre-rendered view. source projection 192 focal.
C=np.zeros((len(M),len(D),32,18),np.uint8)
mask=np.zeros((len(M),len(D),18),bool)
for mi,(name,sid,sy)in enumerate(M):
 tex=w.texture(name);ce=w.heights(sid,1)[1];fl=w.heights(sid,1)[0];eye=fl+40
 yy=np.arange(144)+.5-72;xx=np.arange(8)+.5-4
 for di,dep in enumerate(D):
  z=eye-yy*dep/192;walls=(z>=fl)&(z<ce)
  mask[mi,di]=walls.reshape(18,8).sum(1)>=6
  v=np.floor(ce-z+sy).astype(int)%tex.shape[0]
  u=(np.arange(32)[:,None]*4+2+xx[None,:]*dep/192).astype(int)%tex.shape[1]
  ref=tex[v[None,:,None],u[:,None,:]].astype(np.float32)
  light=max(.22,min(1.,(.35+.65*w.secs[sid][4]/255)/(1+dep/2200)));ref*=light
  for i in np.where(~walls)[0]:ref[:,i]=w.flat(w.secs[sid][2 if z[i]<fl else 3]).mean((0,1))*light
  tiles=ref.reshape(32,18,8,8,3).transpose(1,0,2,3,4)
  # Use BLAS dot product to find exact best existing direct selector.
  A=tiles.reshape(18,32,-1);B=opt.reshape(18,248,-1)
  dist=(A*A).sum(2)[:,:,None]+(B*B).sum(2)[:,None,:]-2*A@B.transpose(0,2,1)
  C[mi,di]=dist.argmin(2).T
# Local bounds and axis-plane crossing, with real open aperture. Handle
# camera outside near west approach by extending only if a true ray
# intersects the gate/recess before side wall; fallback otherwise.
def candidate(x,y,yaw,door,base,quant=4):
 x=math.floor(x/quant)*quant+quant*.5;y=math.floor(y/quant)*quant+quant*.5
 sec=w.sector(x,y)
 if sec not in (0,3,4):return base.copy(),np.zeros((18,32),bool),0
 if sec==3:xl,xr=1472,1536
 elif sec==4:xl,xr=1536,1552
 else:xl,xr=1552,1664
 dest=base.copy();sel=np.zeros((18,32),bool);n=0
 for col,off in enumerate(OF):
  a=(yaw+off)*math.pi/128;rx=math.cos(a);ry=-math.sin(a)
  tx=(xr-x)/rx if rx>1e-9 else (xl-x)/rx if rx< -1e-9 else 1e9
  ty=(-2432-y)/ry if ry>1e-9 else (-2560-y)/ry if ry< -1e-9 else 1e9
  if tx<ty:
   if door&1 or (sec==3 and rx<0) or (sec==0 and rx>0) or sec==4:continue
   mi=2 if sec==3 else 3;t=tx;h=y+ry*t;u=-2432-h if sec==3 else h+2560
  else:
   if sec==4:mi=4
   else:mi=0 if sec==3 else 1
   t=ty;h=x+rx*t;u=h-xl if ry>0 else xr-h
  dp=t*math.cos(off*math.pi/128);di=int(np.argmin(abs(D-dp)));ui=int(math.floor(u/4))&31
  # Only replace rows occupied by the selected first-hit wall.
  # This intentionally leaves the more detailed global source planes,
  # portal traversal and far rays untouched.
  valid=mask[mi,di]
  # Profiles use current original CHR tile identities; same hardware.
  ss=C[mi,di,ui]
  dest[valid,col]=opt[np.flatnonzero(valid),ss[valid]]
  sel[valid,col]=True;n+=1
 return dest,sel,n
t=list(csv.DictReader(open(args.trace)));ram=np.fromfile(args.ram,np.uint8).reshape(-1,2048)
pick=[]
for i,r in enumerate(t):
 if i<2380 or i%4:continue
 x=int(r['x'])/8-800;y=-2016-int(r['y'])/8
 if 1420<x<1700 and -2570<y<-2420 and (not pick or tuple((r[k]for k in ['x','y','yaw','doors']))!=tuple(t[pick[-1]][k]for k in ['x','y','yaw','doors'])):pick.append(i)
q=subprocess.Popen([args.native,args.rom,args.pad,str(out/'capture.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);frames={}
want=set(pick)
for i in range(len(t)):
 z=q.stdout.read(256*240*3);assert len(z)==256*240*3
 if i-1 in want:frames[i-1]=np.frombuffer(z,np.uint8).reshape(240,256,3).copy()
assert q.wait()==0
rows=[];G=[]
for i in pick:
 r=t[i];x=int(r['x'])/8-800;y=-2016-int(r['y'])/8;yaw=int(r['yaw']);door=int(r['doors'])
 ref,ms,dep=w.view(x,y,yaw,door,width=256,height=144)
 occ=np.zeros((144,256),bool)
 for yy,tileid,attr,xx in ram[i,0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:occ[lo:hi,xx:min(256,xx+8)]=True
 ok=~occ.reshape(18,8,32,8).any((1,3));refp=ref.reshape(18,8,32,8,3).transpose(0,2,1,3,4).astype(np.float32);base=frames[i][24:168].reshape(18,8,32,8,3).transpose(0,2,1,3,4).astype(np.float32)
 dest,Q,n=candidate(x,y,yaw,door,base)
 # real sources: reject any overwrite outside wall majority/source
 # (not silently masking candidate render; measure actual false positive).
 wall=ms.reshape(18,8,32,8);truewall=(wall==3).sum((1,3))>=48
 old=((refp-base)**2).mean((2,3,4));new=((refp-dest)**2).mean((2,3,4));info=dict(frame=i,source=[x,y,yaw,door],sector=w.sector(x,y),tile_count=int(ok.sum()),changed=int((Q&ok).sum()),false_wall=int((Q&ok&~truewall).sum()),old=float(old[ok].sum()),new=float(new[ok].sum()),old_selected=float(old[ok&Q].sum()),new_selected=float(new[ok&Q].sum()),selected_columns=n)
 rows.append(info)
 if n and i%16==0:G.append((i,ref,frames[i][24:168],dest.transpose(0,2,1,3,4).reshape(144,256,3).astype(np.uint8)))
 if len(rows)%15==0:print(len(rows),info,flush=True)
stats={}
for name,rs in [('all',rows),('closed',[z for z in rows if z['source'][-1]==0]),('open',[z for z in rows if z['source'][-1]&1]),('local',[z for z in rows if z['changed']])]:
 s=sum(z['tile_count']for z in rs);o=sum(z['old']for z in rs)/s;n=sum(z['new']for z in rs)/s;ss=sum(z['changed']for z in rs);stats[name]=dict(poses=len(rs),tiles=s,changed=ss,false_wall=sum(z['false_wall']for z in rs),baseline_mse=o,candidate_mse=n,reduction=1-n/o,selected_mse_reduction=1-sum(z['new_selected']for z in rs)/max(1,sum(z['old_selected']for z in rs)))
g=Image.new('RGB',(768,164*len(G)),'#1b1b1b');d=ImageDraw.Draw(g)
for j,(i,a,b,c)in enumerate(G):
 d.text((0,j*164),f'#{i} source / actual native V21 / geometric strip approximation (offline)',fill='white')
 for k,z in enumerate((a,b,c)):g.paste(Image.fromarray(z),(k*256,j*164+18))
g.save(out/'planes.png')
(out/'planes.json').write_text(json.dumps(dict(stats=stats,poses=rows,logical_profile_bytes=int(C.size),wall_row_mask_bytes=int(mask.size),note='Offline geometric proof: shared 5 material ×24 depth ×32 U profiles, 4u snapped camera; no stored full views. Source render and actual game RGB compared; only first local walls and existing gate aperture. All gameplay stays unchanged in existing ROM, not yet native integration.'),indent=2));print(json.dumps(stats,indent=2))
