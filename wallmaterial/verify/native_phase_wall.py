"""Actual same-input native source-plane RGB audit across the entire existing Hangar
routes, not a source-rendered video. Fixed independent route samples
plus contiguous held gate/near wall segments. Reference at unsnapped
source pose, OAM masked, one verified callback display lag. No art
training uses these controller routes."""
import argparse,csv,json,sys,subprocess,math,hashlib,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src')
from source_view import Wad
from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('--routes',nargs='+',default=['tour','zig','stress','computer','near-blue','near-wall','pool','slow-south-closed','slow-offset-open']);p.add_argument('--variants',nargs='+',default=['G','A','B','C']);p.add_argument('--stride',type=int,default=29);p.add_argument('--cores',nargs='+',default=['nestopia','fceumm']);p.add_argument('--patch-map',default='wallmaterial-final/patch-material/patch-material-selection.json');a=p.parse_args()
O=Path(a.out);O.mkdir(exist_ok=True,parents=True);P=Path('worldmaterial-final/inputs');B=Path('planematerial-final/final-quick');W=FastWad('doom-box.zip');S=Wad('doom-box.zip')
roms={'G':'planematerial-final/floor-final/split.nes','A':'wallmaterial-final/A.nes','B':'wallmaterial-final/B.nes','C':'wallmaterial-final/C.nes','D':'wallmaterial-final/expanded.nes','R':'wallmaterial-final/relocation.nes','E':'wallmaterial-final/E.nes','P':'wallmaterial-final/P.nes','J':'wallmaterial-final/J.nes'}
coretools={'nestopia':('tools/headless-fullram',''),'fceumm':('tools/fce-headless-fullram','-fce')}
spec={q['route']:q for q in json.load(open('adaptivegate-final/inputs/slow-route-spec.json'))};D=np.load('worldmaterial-build/appearance-training.npz');tile=np.array(json.load(open('worldmaterial-build/exram-row-tiles.json')))&255;cc=tile[np.arange(18)[None,:],D['columns']&63];cat=np.where((cc>=208)&(cc<216),2,np.where((cc>=216)&(cc<224),1,3))
# Actual source state pointer and patch record output for each genuine camera pose.
state=np.load('worldmaterial-build/raw-state-rows.npy');cells={int(k):i for i,k in enumerate(np.load('worldmaterial-source/cells.npy'))};angles=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);patchq=json.load(open(a.patch_map));slotmap=np.full(5120,-1,np.int32)
for z in patchq['phase_output_retargets']:slotmap[z['slot']*5+z['phase']]=z['new_profile']
def source_patch(r):
 x,y=int(r['x']),int(r['y']);cell=y//256*160+x//256;k=cells.get(cell,-1);xx=(x&255)//32;yy=(y&255)//32;phase=0 if 3<=xx<5 and 3<=yy<5 else 1+(yy//4)*2+xx//4
 if k<0:return np.zeros(32,bool),np.full(32,-1,np.int32),phase
 q=state[k,(int(r['yaw'])+angles)&255];m=(q&0xc000)==0x4000;ids=np.where(m,slotmap[(q&0x3fff).clip(0,1023)*5+phase],-1);return m,ids,phase
def pose(r):return (int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
def occ(m):
 q=np.ones((144,256),bool)
 for yy,_,_,xx in m[0x200:0x300].reshape(-1,4).astype(int):
  if yy>=239:continue
  lo=max(0,yy+1-24);hi=min(144,yy+9-24)
  if lo<hi:q[lo:hi,xx:min(256,xx+8)]=False
 return q
L=np.array([.2126,.7152,.0722],np.float32)
def cls(v):
 R,G,B=v[...,0],v[...,1],v[...,2];return np.where(B>np.maximum(R,G)+12,2,np.where((G>R+10)&(G>B+10),1,np.where((R>B+16)&(R>G+5),0,3)))
def edges(y):return np.mean(np.abs(np.diff(y,axis=-2)),axis=(-2,-1))+np.mean(np.abs(np.diff(y,axis=-1)),axis=(-2,-1))
def source(r):
 q,m,d=W.view_fast(*pose(r),width=256,height=144)
 return q,m,d
keys=['mode','x','y','yaw','doors','hp','ammo','frags','nmi','sim','pub','late']
stats={};landmarks=[];sample_count=0
for route in a.routes:
 pad=P/(route+'.pad');N=pad.stat().st_size
 trace=list(csv.DictReader(open(B/(route+'.csv'))));assert len(trace)==N
 selected=set(i for i in range(127,N-1,a.stride)if trace[i]['mode']=='1')
 if route in spec:
  e=spec[route];selected.update(i for i in range(e['approach'][0]-2,e['retreat'][1]+2)if trace[i]['mode']=='1')
 if route in ('near-wall','near-blue','computer','pool'):
  selected.update(i for i in range(max(127,N-240),N-1)if trace[i]['mode']=='1')
 sample=sorted(selected);want=sorted(set(sample)|{i-1 for i in sample if trace[i-1]['mode']=='1'});WANTED=set(want)
 sources={};poses={}
 for i in want:
  z=pose(trace[i])
  if z not in poses:
   f,m,d=source(trace[i]);poses[z]=(f,m,d)
   if sample_count%113==0:
    ref,*_=S.view(*z,width=256,height=144);assert ((ref.astype(float)-f)**2).mean()<2.5
   sample_count+=1
  sources[i]=poses[z]
 stats[route]={}
 for core in a.cores:
  tool,suff=coretools[core];baseline=list(csv.DictReader(open(B/(route+suff+'.csv'))));M=np.fromfile(B/(route+suff+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(baseline)==len(M)==N
  out={v:{}for v in a.variants};procs={v:subprocess.Popen([tool,roms[v],str(pad),str(O/f'{route}-{core}-{v}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for v in a.variants}
  for i in range(N):
   for v,q in procs.items():
    b=q.stdout.read(240*256*3);assert len(b)==240*256*3
    if i-1 in WANTED:out[v][i-1]=np.frombuffer(b,np.uint8).reshape(240,256,3).copy()
  for v,q in procs.items():
   assert q.wait()==0;rows=list(csv.DictReader(open(O/f'{route}-{core}-{v}.csv')));assert len(rows)==N
   assert all(all(rows[i][k]==baseline[i][k]for k in keys)for i in want),(route,core,v,'world/time')
  masks={i:occ(M[i])for i in want};R={v:collections.defaultdict(lambda:[0,0.])for v in a.variants};tem={v:[]for v in a.variants};holds={v:[]for v in a.variants};last={v:None for v in a.variants};run={v:0 for v in a.variants};stat={v:0 for v in a.variants};plane={v:collections.defaultdict(lambda:np.zeros(6,np.float64))for v in a.variants};ptem={v:collections.defaultdict(lambda:np.zeros(5,np.float64))for v in a.variants};unchanged={v:collections.Counter()for v in a.variants};seams={v:collections.defaultdict(lambda:np.zeros(4,np.float64))for v in a.variants}
  for i in sample:
   ref,catref,dep=sources[i];mask=masks[i];tx=M[i,0x540:0x560].astype(np.uint16)+256*M[i,0x580:0x5a0].astype(np.uint16);nativecat=np.repeat(np.repeat(cat[tx].T,8,axis=0),8,axis=1)
   ref=ref.astype(np.float32);group={'all':mask,'wall':mask&(catref==3),'near_wall':mask&(catref==3)&(dep<128),'far_wall':mask&(catref==3)&(dep>=256),'ceiling':mask&(catref==2),'source_floor':mask&(catref==1),'matched_floor':mask&(catref==1)&(nativecat==1),'matched_wall':mask&(catref==3)&(nativecat==3),'matched_ceiling':mask&(catref==2)&(nativecat==2),'native_wall':mask&(nativecat==3),'native_floor':mask&(nativecat==1),'native_ceiling':mask&(nativecat==2),'matched_wall_near':mask&(catref==3)&(nativecat==3)&(dep<128),'matched_wall_mid':mask&(catref==3)&(nativecat==3)&(dep>=128)&(dep<320),'matched_wall_far':mask&(catref==3)&(nativecat==3)&(dep>=320)}
   pm,updated,phase=source_patch(trace[i]);U=np.repeat(updated>=0,8)[None,:];PM=np.repeat(pm,8)[None,:];group['modified_phase_wall']=group['matched_wall']&U;group['existing_phase_wall']=group['matched_wall']&PM;group['same_phase_nonpatch_wall']=group['matched_wall']&~PM;group['modified_phase_near_wall']=group['matched_wall_near']&U
   # Source window labels, not candidate-driven representation.
   x,y,yaw,door=pose(trace[i])
   if 1420<x<1700 and -2570<y<-2420:group['near_gate']=mask
   if core=='nestopia'and i%13==0:
    rgb=ref.astype(np.uint8);score={'near':int(group['near_wall'].sum()),'far':int(group['far_wall'].sum()),'blue':int((mask&(catref==3)&(rgb[:,:,2]>rgb[:,:,0].astype(int)+12)).sum()),'broad':int(mask.sum())*int((catref==1).sum()),'gate':int(mask.sum())if 'near_gate'in group else 0,'floor':int(group['matched_floor'].sum()),'ceiling':int(group['matched_ceiling'].sum()),'mid':int(group['matched_wall_mid'].sum())}
    landmarks.append(dict(route=route,i=i,pose=pose(trace[i]),score=score,source=rgb,frames={v:out[v][i]for v in a.variants}))
   tilemask={k:z.reshape(18,8,32,8).all((1,3))for k,z in group.items()if k in ('matched_floor','matched_ceiling','matched_wall','matched_wall_near','matched_wall_mid','matched_wall_far','modified_phase_wall','existing_phase_wall','modified_phase_near_wall')}
   baseRGB=out['G'][i][24:168] if 'G'in out else None
   for v,F in out.items():
    im=F[i][24:168].astype(np.float32);err=(im-ref)**2
    for k,z in group.items():R[v][k][0]+=int(z.sum()*3);R[v][k][1]+=float(err[z].sum())
    if baseRGB is not None:
     for k in ('native_wall','native_floor','native_ceiling'):
      z=group[k];unchanged[v][k+'_pixels']+=int(z.sum());unchanged[v][k+'_changed_pixels']+=int(np.any(im!=baseRGB,axis=2)[z].sum())
    # Native 8px tile-column seam error compared to true source adjacent
    # pixel gradient, on same visible smooth-depth wall region only.
    mm=group['matched_wall'];sy=ref@L;iy=im@L;l0=np.diff(sy,axis=1);l1=np.diff(iy,axis=1);depthmatch=np.abs(dep[:,1:]-dep[:,:-1])<np.maximum(8,np.minimum(dep[:,1:],dep[:,:-1])*.12);m0=mm[:,1:]&mm[:,:-1]&depthmatch;edgecol=np.broadcast_to((np.arange(255)+1)%8==0,m0.shape)
    for label,z in [('tile_column_boundary',m0&edgecol),('tile_interior',m0&~edgecol),('near_boundary',m0&edgecol&(dep[:,1:]<128)),('mid_boundary',m0&edgecol&(dep[:,1:]>=128)&(dep[:,1:]<320))]:
     seams[v][label]+=np.array([int(z.sum()),float(((l1[z]-l0[z])**2).sum()),float(np.abs(l1[z]).sum()),float(np.abs(l0[z]).sum())])
    for k,tm in tilemask.items():
     if not tm.any():continue
     Y=ref.reshape(18,8,32,8,3).transpose(0,2,1,3,4)[tm];I=im.reshape(18,8,32,8,3).transpose(0,2,1,3,4)[tm];y=Y@L;z=I@L;y0=y-y.mean((1,2),keepdims=True);z0=z-z.mean((1,2),keepdims=True);corr=(y0*z0).mean((1,2))/np.maximum(1,y0.std((1,2))*z0.std((1,2)));g=((np.diff(y,axis=1)-np.diff(z,axis=1))**2).mean((1,2))+((np.diff(y,axis=2)-np.diff(z,axis=2))**2).mean((1,2))
     plane[v][k]+=np.array([len(Y),int((cls(Y.mean((1,2)))==cls(I.mean((1,2)))).sum()),float(edges(y).sum()),float(edges(z).sum()),float(corr.sum()),float(g.sum()*.5)])
    if i-1 not in WANTED:continue
    mm=mask&masks[i-1];before=F[i-1][24:168].astype(np.float32);dd=im-before;sd=ref-sources[i-1][0].astype(np.float32);moved=pose(trace[i])!=pose(trace[i-1])
    if not moved:
     stat[v]+=int(np.any(dd[mm]));continue
    if pose(trace[i])[3]!=pose(trace[i-1])[3]:continue
    for k,kind in [('matched_floor',1),('matched_ceiling',2),('matched_wall',3),('matched_wall_near',3),('matched_wall_mid',3),('matched_wall_far',3),('modified_phase_wall',3),('existing_phase_wall',3),('modified_phase_near_wall',3)]:
     txp=M[i-1,0x540:0x560].astype(np.uint16)+256*M[i-1,0x580:0x5a0].astype(np.uint16);nativep=np.repeat(np.repeat(cat[txp].T,8,axis=0),8,axis=1);pm=group[k]&mm&(sources[i-1][1]==kind)&(nativep==kind)
     n=int(pm.sum())
     if n:ptem[v][k]+=np.array([n,float(((dd[pm]-sd[pm])**2).sum()/3),float((dd[pm]**2).sum()/3),float((sd[pm]**2).sum()/3),int(np.any(dd[pm]))])
    prior_pm,prior_update,prior_phase=source_patch(trace[i-1]);
    if phase!=prior_phase and (int(trace[i]['x'])//256,int(trace[i]['y'])//256,trace[i]['yaw'])==(int(trace[i-1]['x'])//256,int(trace[i-1]['y'])//256,trace[i-1]['yaw']):
     oldids=tx;prev_ids=M[i-1,0x540:0x560].astype(np.uint16)+256*M[i-1,0x580:0x5a0].astype(np.uint16);pure=(oldids==prev_ids)&(updated!=prior_update)&((updated>=0)|(prior_update>=0));pmask=mm&(catref==3)&(sources[i-1][1]==3)&np.repeat(pure,8)[None,:]&(nativecat==3)
     n=int(pmask.sum())
     if n:ptem[v]['pure_art_subcell_transition']+=np.array([n,float(((dd[pmask]-sd[pmask])**2).sum()/3),float((dd[pmask]**2).sum()/3),float((sd[pmask]**2).sum()/3),int(np.any(dd[pmask]))])
    changed=bool(np.any(dd[mm]));tem[v].append([float(np.mean((dd[mm]-sd[mm])**2)),float(np.sqrt(np.mean(dd[mm]**2))),float(np.sqrt(np.mean(sd[mm]**2))),int(changed)])
    if last[v]!=i-1 and run[v]:holds[v].append(run[v]+1);run[v]=0
    run[v]+=1
    if changed:holds[v].append(run[v]);run[v]=0
    last[v]=i
  rr={}
  for v in a.variants:
   if run[v]:holds[v].append(run[v])
   z=np.array(tem[v]);rr[v]=dict(samples=len(sample),metrics={k:dict(pixels=n//3,MSE=x/max(1,n))for k,(n,x)in R[v].items()},moving_intervals=len(z),source_temporal_MSE=float(z[:,0].mean())if len(z)else None,native_max_jump=float(z[:,1].max())if len(z)else None,max_excess_jump=float(np.maximum(0,z[:,1]-z[:,2]).max())if len(z)else None,actual_distinct_moving_intervals=int(z[:,3].sum())if len(z)else 0,hold_p95_ticks=float(np.percentile(holds[v],95))if holds[v]else None,stationary_background_changes=stat[v],wall_adjacent_seam={k:dict(pixels=int(n),source_gradient_MSE=e/max(1,n),native_abs_gradient=a/max(1,n),source_abs_gradient=b/max(1,n))for k,(n,e,a,b)in seams[v].items()},native_category_pixel_parity=dict(unchanged[v]),plane_tiles={k:dict(tiles=int(n),source_hue_agreement=int(h),source_edge_energy=se/max(1,n),native_edge_energy=ne/max(1,n),luma_corr=c/max(1,n),gradient_MSE=g/max(1,n))for k,(n,h,se,ne,c,g)in plane[v].items()},plane_temporal={k:dict(pixels=int(n),source_temporal_MSE=e/max(1,n),native_delta_MSE=d/max(1,n),source_delta_MSE=s/max(1,n),distinct_intervals=int(i))for k,(n,e,d,s,i)in ptem[v].items()})
  stats[route][core]=rr;print(route,core,[(v,round(rr[v]['metrics']['all']['MSE'],1),round(rr[v]['metrics'].get('matched_wall',{'MSE':0})['MSE'],1),round(rr[v]['source_temporal_MSE'],1)if rr[v]['source_temporal_MSE']else None)for v in a.variants],flush=True)
  (O/'native-rgb.json').write_text(json.dumps(stats,indent=2))
# Gallery images chosen only by independent source content.
chosen=[]
for key in ('near','mid','blue','broad','gate'):
 for z in sorted(landmarks,key=lambda q:-q['score'][key]):
  if z['score'][key]<=0:continue
  if (z['route'],z['i'])not in {(q['route'],q['i'])for q in chosen}:chosen.append(z);break
if chosen:
 ww=512*(len(a.variants)+1)+12;H=320*len(chosen)+42;I=Image.new('RGB',(ww,H),'#161a20');d=ImageDraw.Draw(I);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
 for k,v in enumerate(['Source WAD reference']+a.variants):d.text((8+k*512,8),v+' • actual NES'if k else v,font=font,fill='white')
 for j,z in enumerate(chosen):
  A=[z['source']]+[z['frames'][v][24:168]for v in a.variants]
  for k,im in enumerate(A):I.paste(Image.fromarray(im).resize((512,288),Image.Resampling.NEAREST),(4+k*512,38+j*320))
  d.text((6,327+j*320),f"{z['route']} callback {z['i']} actual pose {z['pose']} • matched source reference",font=font,fill='white')
 I.save(O/'actual-source-gallery.png')
 (O/'gallery-meta.json').write_text(json.dumps([{k:v for k,v in z.items()if k not in ('source','frames')}for z in chosen],indent=2))
# Aggregate counts and error over all independent held-out native views.
summary={}
for core in a.cores:
 summary[core]={}
 for v in a.variants:
  m=collections.defaultdict(lambda:[0,0.])
  for rt in stats:
   for k,z in stats[rt][core][v]['metrics'].items():m[k][0]+=z['pixels'];m[k][1]+=z['pixels']*z['MSE']
  summary[core][v]={k:dict(pixels=n,MSE=q/max(1,n))for k,(n,q)in m.items()}
(O/'aggregate.json').write_text(json.dumps(summary,indent=2));print('aggregate',summary,flush=True)
