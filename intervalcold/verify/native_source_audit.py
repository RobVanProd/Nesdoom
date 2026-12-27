"""Actual V37 native physical interval renderer versus source and matching V31G.
Candidate's actual *sampled* pad sequence is replayed in the original
renderer at equal simulation ticks (not equal wall clock). Compare real
stock-core RGB and unchanged gameplay/actors, audit actual native
selector/CHR raster, exact source collision. Never synthesize displayed
frames or confuse equal simulation pose with equal publication cadence.
"""
import argparse,collections,csv,json,sys,subprocess,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from source_view import Wad
from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('proof');p.add_argument('control');p.add_argument('candidate');p.add_argument('floorbuild');p.add_argument('out');p.add_argument('--stride',type=int,default=7);p.add_argument('--wad',default='doom-box.zip');p.add_argument('--label',default='V36 native');p.add_argument('--layout',required=True);a=p.parse_args();Q=Path(a.proof);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
W=FastWad(a.wad);S=Wad(a.wad);G=np.load(Path(a.floorbuild)/'columns.npy');cat=np.load(Path(a.floorbuild)/'categories.npy');ROM=Path(a.candidate).read_bytes();BASE=Path(a.control).read_bytes();LAY=json.load(open(a.layout))
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PA=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.uint8).reshape(2,4,4,3)
def unpack(r,b):
 z=ROM[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(z[y]>>(7-x)&1)|((z[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
PAT=np.stack([[unpack(r,b)for b in range(64)]for r in range(18)])
def pose(v):return (int(v['x'])/8-800,-2016-int(v['y'])/8,int(v['yaw']),int(v['doors']))
def occ(m):
 z=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:z[lo:hi,xx:min(256,xx+8)]=False
 return z
def selector(m,v):
 if v=='candidate':
  S=np.zeros((18,32),np.uint8);ids=m[0x540:0x560].astype(np.uint16)+256*m[0x580:0x5a0].astype(np.uint16)
  for c,k in enumerate(ids):
   g,j=divmod(int(k),256);b=LAY['topBank'][g];base=16+b*8192+(g&1)*4096
   for r in range(15):S[r,c]=ROM[base+r*256+j]
   if LAY.get('exact_sparse_common_plane'):
    gp=int(m[0x5a0+c]);pb=16+LAY['g_profile_bank']*8192;fl=ROM[pb+22*256+gp]+256*ROM[pb+23*256+gp];ce=ROM[pb+24*256+gp]+256*ROM[pb+25*256+gp]
    for rr in range(15):
     kind=cat[rr,S[rr,c]&63]
     if (kind==1 and fl>>rr&1)or(kind==2 and ce>>rr&1):S[rr,c]=ROM[pb+rr*256+gp]
 else:
  ids=m[0x540:0x560].astype(np.uint16)+256*m[0x580:0x5a0].astype(np.uint16);S=G[ids].T.copy()
 S[15:18]=m[0x4a0:0x500].reshape(3,32);return S
def reconstruct(sel,core):
 pat=PAT[np.arange(18)[:,None],sel&63];pix=PA[core,sel[:,:,None,None]>>6,pat];return pix.transpose(0,2,1,3,4).reshape(144,256,3)
def catmap(sel):return np.repeat(np.repeat(cat[np.arange(18)[:,None],sel&63],8,0),8,1)
def completed(r):
 d={};last=-1
 for i,v in enumerate(r):
  if v['mode'] not in ('0','1','2','3'):continue
  pub=int(v['pub']);sim=int(v['sim'])
  if pub!=last and sim==pub and v['mode']=='1' and i+1<len(r):d[pub]=i
  last=pub
 return d
def capture(tool,rom,pad,trace,frames):
 p=subprocess.Popen([tool,rom,str(pad),str(trace),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);res={};N=Path(pad).stat().st_size
 for i in range(N):
  b=p.stdout.read(256*240*3);assert len(b)==256*240*3
  if i in frames:res[i]=np.frombuffer(b,np.uint8).reshape(240,256,3).copy()
 assert p.wait()==0 and len(res)==len(frames)
 return res
def distance(p,a,b):
 v=np.array(b)-np.array(a);d=np.array(p)-a;u=np.clip(d@v/max(1,v@v),0,1);return float(np.linalg.norm(d-u*v))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def intersects(a,b,c,d):return cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
luma=np.array([.2126,.7152,.0722],np.float32);refs={};report={};gallery=[];worldkeys=['mode','x','y','yaw','doors','hp','ammo','frags','shots','blocks','target','visible']
for core,name,tool in [(0,'pilot','tools/headless-fullram'),(1,'fce','tools/fce-headless-fullram')]:
 v='nestopia'if core==0 else'fceumm'
 ca=list(csv.DictReader(open(Q/f'long-{name}.csv')));ba=list(csv.DictReader(open(Q/f'matched-{name}-control.csv')));CR=np.fromfile(Q/f'long-{name}-ram.bin',np.uint8).reshape(-1,2048);BR=np.fromfile(Q/f'matched-{name}-control-ram.bin',np.uint8).reshape(-1,2048)
 cm=completed(ca);bm=completed(ba);common=sorted(cm.keys()&bm.keys());common=[i for i in common if all(ca[cm[i]][k]==ba[bm[i]][k]for k in worldkeys)]
 # Unique world poses across genuine completed publications, with
 # fixed stride and gate transition landmarks. Include preceding tick
 # whenever independently captured, without interpolating missing.
 unique=[];seen=set()
 for i in common:
  t=pose(ca[cm[i]])
  if t not in seen:seen.add(t);unique.append(i)
 sel=unique[::a.stride];sel=sorted(set(sel)|{unique[-1]}|{i for i in common if i-1 in cm and ca[cm[i]]['doors']!=ca[cm[i-1]]['doors']})
 wanted=sorted(set(sel)|{i-1 for i in sel if i-1 in common})
 CF=capture(tool,a.candidate,Q/'long.pad',O/f'{name}-candidate-recapture.csv',{cm[i]+1 for i in wanted});BF=capture(tool,a.control,Q/f'matched-{name}.pad',O/f'{name}-control-recapture.csv',{bm[i]+1 for i in wanted})
 for path,old in [(O/f'{name}-candidate-recapture.csv',ca),(O/f'{name}-control-recapture.csv',ba)]:
  new=list(csv.DictReader(open(path)));assert len(old)==len(new);assert all(x['full_hash']==y['full_hash'] and x['ram_hash']==y['ram_hash'] for x,y in zip(old,new)),(name,path)
 src={};data={}
 for i in wanted:
  p0=pose(ca[cm[i]])
  if p0 not in refs:refs[p0]=W.view_fast(*p0,width=256,height=144)
  src[i]=refs[p0]
  sc=selector(CR[cm[i]],'candidate');sb=selector(BR[bm[i]],'control')
  data[i]=dict(mask=occ(CR[cm[i]])&occ(BR[bm[i]]),candidate=CF[cm[i]+1][24:168].astype(np.float32),control=BF[bm[i]+1][24:168].astype(np.float32),cc=catmap(sc),bc=catmap(sb),sc=sc,sb=sb)
 totals={k:collections.defaultdict(lambda:np.zeros(6,np.float64))for k in ('candidate','control')};tem={k:collections.defaultdict(lambda:np.zeros(4,np.float64))for k in totals};parity=collections.Counter();raster=collections.Counter();geo=collections.Counter();state=collections.Counter();subsets=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0.0]))
 for i in sel:
  ref,rc,dep=src[i];r=ref.astype(np.float32);d=data[i];mask=d['mask'];cc=d['cc'];bc=d['bc']
  group={'all':mask,'wall':mask&(rc==3),'near_wall':mask&(rc==3)&(dep<128),'mid_wall':mask&(rc==3)&(dep>=128)&(dep<320),'far_wall':mask&(rc==3)&(dep>=320),'matched_wall':mask&(rc==3)&(cc==3)&(bc==3),'matched_floor':mask&(rc==1)&(cc==1)&(bc==1),'matched_ceiling':mask&(rc==2)&(cc==2)&(bc==2),'source_floor':mask&(rc==1),'source_ceiling':mask&(rc==2)}
  geo['source_pixels']+=int(mask.sum());geo['candidate_category_correct']+=int(((cc==rc)&mask).sum());geo['control_category_correct']+=int(((bc==rc)&mask).sum());geo['source_wall_pixels']+=int((mask&(rc==3)).sum());geo['candidate_source_wall_correct']+=int((mask&(rc==3)&(cc==3)).sum());geo['control_source_wall_correct']+=int((mask&(rc==3)&(bc==3)).sum())
  for k,sl,cat0 in [('candidate',d['sc'],cc),('control',d['sb'],bc)]:
   img=d[k];dec=reconstruct(sl,core);z=mask
   raster[k+'_pixels']+=int(z.sum());raster[k+'_mismatch']+=int((np.any(dec!=img,axis=2)&z).sum())
   err=((img-r)**2).mean(2)
   for n,m in group.items():
    totals[k][n][0]+=m.sum();totals[k][n][1]+=err[m].sum()
    # Source feature correlation and gradient on genuine common
    # whole wall tiles (not color averages or false flicker).
    tm=m.reshape(18,8,32,8).all((1,3))
    if tm.any():
     Y=r.reshape(18,8,32,8,3).transpose(0,2,1,3,4)[tm]@luma;X=img.reshape(18,8,32,8,3).transpose(0,2,1,3,4)[tm]@luma
     yc=Y-Y.mean((1,2),keepdims=True);xc=X-X.mean((1,2),keepdims=True);corr=(yc*xc).mean((1,2))/np.maximum(1,yc.std((1,2))*xc.std((1,2)));grad=.5*(((np.diff(X,axis=1)-np.diff(Y,axis=1))**2).mean((1,2))+((np.diff(X,axis=2)-np.diff(Y,axis=2))**2).mean((1,2)))
     totals[k][n][2]+=len(Y);totals[k][n][3]+=corr.sum();totals[k][n][4]+=grad.sum()
    if i-1 in wanted and pose(ca[cm[i]])!=pose(ca[cm[i-1]]) and ca[cm[i]]['doors']==ca[cm[i-1]]['doors']:
     prev=data[i-1];pr,pm,pdep=src[i-1];mm=m&prev['mask']
     if n in ('wall','near_wall','mid_wall','far_wall','matched_wall'):mm&=pm==3
     if n in ('source_floor','matched_floor'):mm&=pm==1
     if n in ('source_ceiling','matched_ceiling'):mm&=pm==2
     if mm.any():
      delta=img-prev[k];sd=r-pr.astype(np.float32);tem[k][n]+=np.array([mm.sum(),((delta[mm]-sd[mm])**2).sum()/3,((delta[mm])**2).sum()/3,int(np.any(delta[mm]))])
   door='open'if ca[cm[i]]['doors']!='0'else'closed';xy=pose(ca[cm[i]])
   sub=door+('-east-view'if xy[2]<32 or xy[2]>=224 else'-other-view')
   for n,m in group.items():
    v0=subsets[sub][(k,n)];v0[0]+=int(m.sum());v0[1]+=float(err[m].sum())
  parity['frames']+=1;parity['OAM_exact']+=int(np.array_equal(CR[cm[i],0x200:0x300],BR[bm[i],0x200:0x300]));parity['native_floor_pixel_differences']+=int((np.any(d['candidate']!=d['control'],axis=2)&group['matched_floor']).sum());parity['native_ceiling_pixel_differences']+=int((np.any(d['candidate']!=d['control'],axis=2)&group['matched_ceiling']).sum())
  if core==0:gallery.append(dict(sim=i,pose=pose(ca[cm[i]]),source=ref,control=BF[bm[i]+1],candidate=CF[cm[i]+1],door=ca[cm[i]]['doors'],score=float((((d['candidate']-r)**2-(d['control']-r)**2).mean(2)[group['wall']]).mean())if group['wall'].any()else 0))
 # Source strict linedef and closed-door crossing by actual simulated
 # controller movement, independent of the new native renderer.
 st={int(t['sim']):t for t in ca if t['mode']=='1'and 0<int(t['sim'])<10000};rr=list(st.values());pts=[pose(t)for t in rr];bad=[];mind=1e9;mov=0;openCross=[];walls=[]
 for i,(v0,v1,flags,sp,tag,s0,s1)in enumerate(S.lines):
  solid=s1==65535 or bool(flags&1);door=None
  if s1!=65535:
   for sid in (s0,s1):
    sec=S.sides[sid][-1]
    if sec in S.doors:door=S.doors.index(sec)
  if solid or door is not None:walls.append((i,S.vertices[v0],S.vertices[v1],solid,door))
 for j,(p0,p1)in enumerate(zip(pts,pts[1:])):
  if p0[:2]==p1[:2]:continue
  mov+=1
  for i,x,y,solid,door in walls:
   closed=solid or (door is not None and not(p1[3]&(1<<door)))
   if closed:mind=min(mind,distance(p1[:2],x,y))
   if intersects(p0[:2],p1[:2],x,y):
    if closed:bad.append(dict(tick=j,line=i))
    else:openCross.append(dict(tick=j,line=i))
 res=dict(common_complete_published_sim_ticks=len(common),unique_source_poses=len(unique),audited_poses=len(sel),shape_category=dict(geo),native_raster_decode=dict(raster),actual_OAM_and_plane_parity=dict(parity),source_collision=dict(moving_segments=mov,source_strict_closed_or_impassable_crossings=bad,open_door_line_crossings=openCross,min_closed_or_wall_clearance=mind),scores={},temporal={},subsets={})
 for k,z in totals.items():res['scores'][k]={n:dict(pixels=int(x[0]),RGB_MSE=x[1]/max(1,x[0]),pure_tiles=int(x[2]),luma_corr=x[3]/max(1,x[2]),gradient_MSE=x[4]/max(1,x[2]))for n,x in z.items()}
 for k,z in tem.items():res['temporal'][k]={n:dict(pixels=int(x[0]),source_temporal_MSE=x[1]/max(1,x[0]),native_delta_MSE=x[2]/max(1,x[0]),distinct_intervals=int(x[3]))for n,x in z.items()}
 for k,z in subsets.items():res['subsets'][k]={f'{v0}_{n}':dict(pixels=x[0],RGB_MSE=x[1]/max(1,x[0]))for(v0,n),x in z.items()}
 report[v]=res;(O/'native-source-audit.json').write_text(json.dumps(report,indent=2));print(v,'audited',len(sel),res['source_collision'],[(k,round(res['scores']['control'][k]['RGB_MSE'],1),round(res['scores']['candidate'][k]['RGB_MSE'],1))for k in ('all','wall','matched_wall','matched_floor','matched_ceiling')],res['native_raster_decode'],flush=True)
# Real matched-source gallery. Only original WAD reference in left pane,
# actual stock emulator raster in both others. Source pose chosen by
# closed/open east/side views, not favorable error.
pick=[]
for door,angle in [('0',0),('0',64),('1',0),('1',64),('1',128)]:
 z=min((x for x in gallery if x['door']==door),key=lambda x:abs(((x['pose'][2]-angle+128)%256)-128)+0.001*abs(x['pose'][0]-1520))
 if not any(v["sim"]==z["sim"] for v in pick):pick.append(z)
I=Image.new('RGB',(1536,318*len(pick)+36),'#171b20');d=ImageDraw.Draw(I);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
for i,t in enumerate(('Source reference (not NES)','V31G matched native control',a.label+' bounded native candidate')):d.text((i*512+6,6),t,font=font,fill='white')
for j,z in enumerate(pick):
 for k,a0 in enumerate((z['source'],z['control'][24:168],z['candidate'][24:168])):I.paste(Image.fromarray(a0).resize((512,288),Image.Resampling.NEAREST),(k*512,j*318+32))
 d.text((6,j*318+322),f'Actual matched source pose {z["pose"]} | simulation tick {z["sim"]} | native {a.label} is not 60Hz-qualified',font=font,fill='white')
I.save(O/'matched-source-gallery.png')
