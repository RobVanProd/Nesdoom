import argparse, sys,csv,json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('rom');p.add_argument('pad');p.add_argument('trace');p.add_argument('ram');p.add_argument('native');p.add_argument('out');args=p.parse_args()
out=Path(args.out);out.mkdir(exist_ok=True)
w=Wad(args.wad);t=list(csv.DictReader(open(args.trace)));ram=np.fromfile(args.ram,np.uint8).reshape(-1,2048)
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff']
P=np.array([[int(h[i:i+2],16)for i in (0,2,4)]for h in P0],np.float32).reshape(4,4,3)
chr=Path(args.rom).read_bytes()[16+1048576:]
pat=np.empty((18,62,8,8),np.uint8)
for r in range(18):
 for b in range(62):
  v=chr[b*4096+(160+r)*16:b*4096+(161+r)*16]
  pat[r,b]=[[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)]
opt=P[:,pat].transpose(1,0,2,3,4,5).reshape(18,248,8,8,3)
F=[];pick=[]
for i,r in enumerate(t):
 if i<2380 or i%4:continue
 x=int(r['x'])/8-800;y=-2016-int(r['y'])/8
 if 1420<x<1700 and -2570<y<-2420 and (not pick or tuple((r[k]for k in ['x','y','yaw','doors']))!=tuple(t[pick[-1]][k]for k in ['x','y','yaw','doors'])):pick.append(i)
print('poses',len(pick),flush=True)
q=subprocess.Popen([args.native,args.rom,args.pad,str(out/'capture.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
want=set(pick);frames={}
for i in range(len(t)):
 z=q.stdout.read(256*240*3);assert len(z)==256*240*3
 if i-1 in want:frames[i-1]=np.frombuffer(z,np.uint8).reshape(240,256,3).copy()
assert q.wait()==0
stats={}
rows=[]
for i in pick:
 r=t[i];x=int(r['x'])/8-800;y=-2016-int(r['y'])/8;yaw=int(r['yaw']);door=int(r['doors'])
 ref,mask,dep=w.view(x,y,yaw,door,width=256,height=144)
 occ=np.zeros((144,256),bool)
 for yy,tileid,attr,xx in ram[i,0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:occ[lo:hi,xx:min(256,xx+8)]=True
 ok=~occ.reshape(18,8,32,8).any((1,3))
 refp=ref.reshape(18,8,32,8,3).transpose(0,2,1,3,4).astype(np.float32)
 baseline=frames[i][24:168].reshape(18,8,32,8,3).transpose(0,2,1,3,4).astype(np.float32)
 ids=np.argmin(((refp[:,:,None]-opt[:,None])**2).sum((3,4,5)),axis=2)
 pp=opt[np.arange(18)[:,None],ids]
 old=float(((refp-baseline)**2).mean((2,3,4))[ok].sum());new=float(((refp-pp)**2).mean((2,3,4))[ok].sum())
 pix=pp.transpose(0,2,1,3,4).reshape(144,256,3).astype(np.uint8)
 info=dict(frame=i,source=[x,y,yaw,door],sector=w.sector(x,y),tile_count=int(ok.sum()),old=old,new=new)
 rows.append(info)
 if i%16==0 or len(rows)==1:F.append((i,ref,frames[i][24:168],pix))
 if len(rows)%15==0:print(len(rows),info,flush=True)
for name,rs in [('all',rows),('closed',[z for z in rows if z['source'][-1]==0]),('open',[z for z in rows if z['source'][-1]&1])]:
 s=sum(z['tile_count']for z in rs);o=sum(z['old']for z in rs)/s;n=sum(z['new']for z in rs)/s;stats[name]=dict(poses=len(rs),tiles=s,baseline_mse=o,optimal_same_chr_mse=n,maximum_reduction=1-n/o)
g=Image.new('RGB',(768,164*len(F)),'#1b1b1b');d=ImageDraw.Draw(g)
for j,(i,a,b,c)in enumerate(F):
 d.text((0,j*164),f'#{i} source / actual native V21 / ideal same CHR selector fit',fill='white')
 for k,z in enumerate((a,b,c)):g.paste(Image.fromarray(z),(k*256,j*164+18))
g.save(out/'oracle.png')
(out/'oracle.json').write_text(json.dumps(dict(stats=stats,poses=rows,note='Unimplementable oracle: choose best per-tile selector for exact source pose, not native rendering. All poses independent natural controller replay. Source and rendered reference only, excluding sprites.'),indent=2));print(json.dumps(stats,indent=2))
