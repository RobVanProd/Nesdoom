"""Independent original linedef collision and matched stationary closed/open
door RGB evidence. Controller-driven only, no emulator state writes."""
import argparse,csv,sys,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'verify');sys.path.insert(0,'phase/verify')
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base_rom');p.add_argument('candidate');p.add_argument('pad');p.add_argument('captures');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True)
W=Wad(a.wad);A=[];B=[]
for j,k,fl,sp,tag,s1,s2 in W.lines:
 if s2==65535 or fl&1:A.append(W.vertices[j]);B.append(W.vertices[k])
A=np.array(A,float);B=np.array(B,float)
G=np.array([[W.vertices[W.lines[i][0]],W.vertices[W.lines[i][1]]]for i in (151,152)],float)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersects(P,Q,c,e):return (cross(Q-P,c-P)*cross(Q-P,e-P)<0)&(cross(e-c,P-c)*cross(e-c,Q-c)<0)
def pos(r):return np.array([int(r['x'])/8-800,-2016-int(r['y'])/8])
res={}
for name,core in [('nestopia','tools/headless-fullram'),('fceumm','tools/fce-headless-fullram')]:
 s='' if name=='nestopia' else '-fce'
 trace=list(csv.DictReader(open(Path(a.captures)/('gate'+s+'.csv'))));ram=np.fromfile(Path(a.captures)/('gate'+s+'-ram.bin'),np.uint8).reshape(-1,2048)
 moves=walls=closed=0;open_cross=[];blocked=0;opened=None
 for i,(r,t) in enumerate(zip(trace[1:],trace),1):
  if t['mode']!='1'or r['mode']!='1':continue
  P,Q=pos(t),pos(r)
  if int(r['blocks'])>int(t['blocks']) and P[0]>1470 and int(t['doors'])&1==0:blocked+=int(r['blocks'])-int(t['blocks'])
  if not np.array_equal(P,Q):
   moves+=1;walls+=int(intersects(P,Q,A,B).sum())
   cc=intersects(P,Q,G[:,0],G[:,1])
   if int(t['doors'])&1==0:closed+=int(cc.sum())
   else:
    for j in np.flatnonzero(cc):open_cross.append({'frame':i,'line':151+int(j),'from':P.tolist(),'to':Q.tolist()})
  if int(r['doors'])&1 and not(int(t['doors'])&1) and np.array_equal(P,Q) and r['yaw']==t['yaw']:opened=i
 assert not walls and not closed and blocked and {q['line']for q in open_cross}=={151,152} and opened is not None,(name,walls,closed,blocked,open_cross,opened)
 x,y=pos(trace[opened]);yaw=int(trace[opened]['yaw']);refs=[];masks=[]
 for door in (0,1):
  ref,mask,_=W.view(x,y,yaw,door,width=256,height=144);refs.append(ref.astype(float));masks.append(W.last_wall_textures.copy()==W.wall_texture_ids[b'BIGDOOR2'])
 hole=masks[0]&~masks[1];cm=ram[opened-1,0x200:0x300];om=ram[opened,0x200:0x300]
 for m in (cm,om):
  for yy,_,_,xx in m.reshape(-1,4).astype(int):
   if yy>=239:continue
   lo=max(0,yy+1-24);hi=min(144,yy+9-24)
   if lo<hi:hole[lo:hi,xx:min(256,xx+8)]=False
 assert hole.sum()>256
 imgs=[];metrics=[]
 for j,rom in enumerate((a.base_rom,a.candidate)):
  f=O/f'{name}-{j}.csv';q=subprocess.Popen([core,rom,a.pad,str(f),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);d={}
  for i in range(len(trace)):
   z=q.stdout.read(240*256*3);assert len(z)==240*256*3
   if i in (opened,opened+1):d[i]=np.frombuffer(z,np.uint8).reshape(240,256,3)[24:168].copy()
  assert q.wait()==0
  im=[d[opened].astype(float),d[opened+1].astype(float)];M=[[float(((v[hole]-ref[hole])**2).mean())for ref in refs]for v in im]
  metrics.append(M);imgs.append([v.astype(np.uint8)for v in im])
 res[name]=dict(source_impassable_crossings=walls,closed_door_crossings=closed,real_blocked_closed_gate_attempts=blocked,open_gate_crossings=open_cross,moving_segments=moves,gate_open_callback=opened,stationary_source_pose=[x,y,yaw],revealed_source_door_pixels=int(hole.sum()),baseline_MSE_matrix=metrics[0],candidate_MSE_matrix=metrics[1],candidate_correct_open_and_closed_RGB=metrics[1][0][0]<metrics[1][0][1]and metrics[1][1][1]<metrics[1][1][0],note='rows actual closed/open, columns exact source closed/open on independently identified door-revealed pixels')
 if name=='nestopia':
  I=Image.new('RGB',(3*512+16,2*288+50),'#202020');dr=ImageDraw.Draw(I);dr.text((5,3),'Source closed/open • V21 actual • candidate actual • same position and direction',fill='white')
  for k in (0,1):
   for j,b in enumerate((refs[k].astype(np.uint8),imgs[0][k],imgs[1][k])):I.paste(Image.fromarray(b).resize((512,288),Image.Resampling.NEAREST),(4+516*j,22+290*k))
  I.save(O/'door-closed-open.png')
 print(name,json.dumps(res[name],indent=2),flush=True)
(O/'door-proof.json').write_text(json.dumps(res,indent=2))
