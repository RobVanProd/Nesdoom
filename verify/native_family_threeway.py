"""Matched actual NES vs source-linedef reference, independent from the
offline cell-center texture fit. Both real cores replay identical controller
files; no emulator RAM injection. Compare actual unsnapped poses with
read-only actual scene IDs and OAM. Floor and gameplay are guardrails.
"""
import argparse,collections,csv,json,subprocess,re,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');p.add_argument('baseline');p.add_argument('candidate');p.add_argument('captures');p.add_argument('pads');p.add_argument('nestopia');p.add_argument('fceumm');p.add_argument('out');p.add_argument('--stride',type=int,default=67);p.add_argument('--routes',nargs='+',default=['tour','zig','stress','combat-type1-11']);p.add_argument('--third');p.add_argument('--candidate-build');p.add_argument('--candidate-captures');a=p.parse_args()
out=Path(a.out);out.mkdir(exist_ok=True,parents=True);G=json.load(open(Path(a.build)/'layout.json'));W=Wad(a.wad);D=np.load(Path(a.build)/'appearance-training.npz');tile=json.load(open(Path(a.build)/'exram-row-tiles.json'));cols=D['columns']
cats=np.zeros(cols.shape,np.uint8)
for row in range(18):
 for i,b in enumerate(cols[:,row]):
  t=tile[row][int(b)&63]&255;cats[i,row]=2 if 208<=t<216 else 1 if 216<=t<224 else 3
L=np.array([.2126,.7152,.0722],np.float32);stats={};sample_data=[]
def categorical(build):
 d=Path(build);D=np.load(d/'appearance-training.npz');tile=json.load(open(d/'exram-row-tiles.json'));cols=D['columns'];q=np.zeros(cols.shape,np.uint8)
 for row in range(18):
  for i,b in enumerate(cols[:,row]):
   t=tile[row][int(b)&63]&255;q[i,row]=2 if 208<=t<216 else 1 if 216<=t<224 else 3
 return q
candidate_cats=categorical(a.candidate_build or a.build)
def hue(z):
 R,G,B=z[...,0],z[...,1],z[...,2]
 return np.where(B>np.maximum(R,G)+12,2,np.where((G>R+10)&(G>B+10),1,np.where((R>B+16)&(R>G+5),0,3)))
planehue=np.array([hue(W.flat(s[2]).mean((0,1)))for s in W.secs])
for route in a.routes:
 trace=list(csv.DictReader(open(Path(a.captures)/(route+'.csv'))));ram=np.fromfile(Path(a.captures)/(route+'-ram.bin'),np.uint8).reshape(-1,2048);assert len(trace)==len(ram)
 newram=np.fromfile(Path(a.candidate_captures or a.captures)/(route+'-ram.bin'),np.uint8).reshape(-1,2048)
 assert len(newram)==len(ram)
 # Disjoint from training's exact cell-center directions. Sample a
 # fixed route stride before viewing the output, not winning images.
 frames=[i for i in range(127,len(trace)-1,a.stride)if trace[i]['mode']=='1'and (int(trace[i]['x'])%256!=128 or int(trace[i]['y'])%256!=128)];want=set(frames)
 C={};rs={}
 for core,coretool in [('nestopia',a.nestopia),('fceumm',a.fceumm)]:
  C[core]=[]
  expected=list(csv.DictReader(open(Path(a.captures)/(route+('-fce' if core=='fceumm' else '')+'.csv'))))
  for k,rom in enumerate((a.baseline,a.candidate,a.third) if a.third else (a.baseline,a.candidate)):
   dest=out/f'{route}-{core}-{k}.csv';q=subprocess.Popen([coretool,rom,str(Path(a.pads)/(route+'.pad')),str(dest),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);m={}
   for i in range(len(trace)):
    z=q.stdout.read(256*240*3);assert len(z)==256*240*3
    if i-1 in want:m[i-1]=np.frombuffer(z,np.uint8).reshape(240,256,3).copy()
   assert q.wait()==0
   C[core].append(m);t=list(csv.DictReader(open(dest)));rs[(core,k)]=t
   for i in frames:assert all(t[i][key]==expected[i][key]for key in ['mode','x','y','yaw','doors','hp','ammo','frags','target','visible']) and t[i]['late']=='0' and t[i]['nmi']==t[i]['sim']==t[i]['pub'],(core,route,i)
 for i in frames:
  r=trace[i];x=G['origin'][0]+int(r['x'])/8;y=G['origin'][1]-int(r['y'])/8;ref,mask,dep=W.view(x,y,int(r['yaw']),int(r['doors']),width=256,height=144);plane=W.last_plane_sectors.copy()
  ref=ref.astype(np.float32);sourceL=ref@L
  ids=ram[i,0x540:0x560].astype(int)+256*ram[i,0x580:0x5a0].astype(int);nt=cats[ids].T;newids=newram[i,0x540:0x560].astype(int)+256*newram[i,0x580:0x5a0].astype(int);nc=candidate_cats[newids].T
  occ=np.zeros((144,256),bool)
  for yy,tileid,attr,xx in ram[i,0x200:0x300].reshape(-1,4).astype(int):
   if yy>=239:continue
   lo=max(0,yy+1-24);hi=min(144,yy+9-24)
   if lo<hi:occ[lo:hi,xx:min(256,xx+8)]=True
  uncovered=~occ.reshape(18,8,32,8).any(axis=(1,3));mt=mask.reshape(18,8,32,8)
  wall=(nt==3)&(nc==3)&(np.sum(mt==3,axis=(1,3))>=60)&uncovered
  ceil=(nt==2)&(nc==2)&(np.sum(mt==2,axis=(1,3))>=60)&uncovered
  # All V17-selected floor tiles that are pure source floor; source
  # sector at actual tile-center controls expected physical hue.
  floor=(nt==1)&(nc==1)&(np.sum(mt==1,axis=(1,3))==64)&uncovered
  source_hue=planehue[np.maximum(0,plane[4::8,4::8])]
  patches=ref.reshape(18,8,32,8,3).transpose(0,2,1,3,4)
  for core,c in C.items():
   for k in range(len(c)):
    img=c[k][i][24:168].astype(np.float32);pimg=img.reshape(18,8,32,8,3).transpose(0,2,1,3,4)
    R=stats.setdefault(core,[collections.Counter()for _ in c])[k]
    R['poses']+=1
    for kind,mm in [('wall',wall),('ceiling',ceil)]:
     A=patches[mm];B=pimg[mm];n=len(A)
     if not n:continue
     U=A@L;V=B@L;du0=np.diff(U,axis=1);du1=np.diff(U,axis=2);dv0=np.diff(V,axis=1);dv1=np.diff(V,axis=2)
     z0=U-U.mean((1,2),keepdims=True);z1=V-V.mean((1,2),keepdims=True)
     corr=np.mean(z0*z1,axis=(1,2))/np.maximum(1,np.std(z0,axis=(1,2))*np.std(z1,axis=(1,2)))
     R[kind+'_tiles']+=n
     R[kind+'_raw_RGB_MSE_sum']+=float(np.mean((A-B)**2,axis=(1,2,3)).sum())
     R[kind+'_gradient_MSE_sum']+=float(((np.mean((du0-dv0)**2,axis=(1,2))+np.mean((du1-dv1)**2,axis=(1,2)))*.5).sum())
     R[kind+'_source_edge_sum']+=float((np.mean(np.abs(du0),axis=(1,2))+np.mean(np.abs(du1),axis=(1,2))).sum())
     R[kind+'_candidate_edge_sum']+=float((np.mean(np.abs(dv0),axis=(1,2))+np.mean(np.abs(dv1),axis=(1,2))).sum())
     R[kind+'_corr_sum']+=float(corr.sum())
     # Measure actual unique tile patterns and repetition; not source
     # fidelity by itself. Same physical tile categories in both views.
     R[kind+'_unique_pattern_sum']+=len(np.unique(B.astype(np.uint8).reshape(n,-1),axis=0))
    source_wall_hue=hue(patches.mean((2,3)));visible_hue=hue(pimg.mean((2,3)))
    for h,name in enumerate(('warm','green','blue','gray')):
     mm=wall&(source_wall_hue==h);R['wall_'+name+'_tiles']+=int(mm.sum());R['wall_'+name+'_hue_correct']+=int((mm&(visible_hue==h)).sum())
     R['wall_'+name+'_false_hue']+=int((wall&(source_wall_hue!=h)&(visible_hue==h)).sum())
    # Separate false-blue color on an unrelated actual non-blue texture
    # from within COMPTILE's gray casing (same source texture identity).
    tex=W.last_wall_textures[4::8,4::8];bluefamily=np.array([int(hue(W.texture(k).mean((0,1)))==2)for k in W.wall_texture_names],bool)
    isblue=(tex>=0)&bluefamily[np.maximum(0,tex)]
    R['source_blue_family_common_wall_tiles']+=int((wall&isblue).sum())
    R['source_blue_family_actual_blue_hue']+=int((wall&isblue&(visible_hue==2)).sum())
    R['other_source_family_false_blue']+=int((wall&~isblue&(visible_hue==2)).sum())

    R['floor_tiles']+=int(floor.sum());R['floor_hue_correct']+=int((floor&(hue(pimg.mean((2,3)))==source_hue)).sum())
  # Source-only landmark choice: brightest ceiling, blue walls,
  # near detail, and broad room. Keep separate matched visual evidence.
  col=patches.mean((2,3));H=hue(col);edge=np.mean(np.abs(np.diff(sourceL,axis=1)))
  scores={'ceiling':float(np.mean(sourceL[mask==2]>100)if np.any(mask==2)else 0)*int(ceil.sum()),'blue':int((wall&(H==2)).sum()),'amber':int((wall&(H==0)).sum()),'broad':float((wall.sum()+ceil.sum())*floor.sum()),'detail':float(edge)*int(wall.sum())}
  sample_data.append({'route':route,'callback':i,'score':scores,'ref':ref.astype(np.uint8),'old':C['nestopia'][0][i],'new':C['nestopia'][1][i],'lift':C['nestopia'][-1][i]})
 print(route,len(frames),'actual unsnapped pose comparisons',file=sys.stderr,flush=True)
for core,d in stats.items():
 for r in d:
  for kind in ['wall','ceiling']:
   for k in ['raw_RGB_MSE','gradient_MSE','source_edge','candidate_edge','corr']:
    r[kind+'_'+k]=r[kind+'_'+k+'_sum']/max(1,r[kind+'_tiles'])
  r['floor_hue_fraction']=r['floor_hue_correct']/r['floor_tiles']
# Distinct landmarks chosen by source content *alone*, not improvement.
chosen=[]
for k in ['ceiling','blue','amber','broad','detail']:
 for r in sorted(sample_data,key=lambda x:-x['score'][k]):
  if (r['route'],r['callback'])not in {(x['route'],x['callback'])for x in chosen} and r['score'][k]>0:
   chosen.append(r);break
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
gallery=Image.new('RGB',(2098,340*len(chosen)+62),'#13171d');dr=ImageDraw.Draw(gallery)
for z,name in enumerate(['Source WAD reference','V18 actual NES','V20 actual source family','V20 actual blue screen lift']):dr.text((10+522*z,10),name,font=font,fill='white')
for j,r in enumerate(chosen):
 for z,im in enumerate([r['ref'],r['old'][24:168],r['new'][24:168],r['lift'][24:168]]):gallery.paste(Image.fromarray(im).resize((512,288),Image.Resampling.NEAREST),(10+522*z,42+j*340))
 dr.text((10,334+j*340),f"{r['route']} callback {r['callback']} • identical actual controller pose",font=font,fill='white')
gallery.save(out/'native-perspective-match.png')
print(json.dumps({'stats':stats,'landmarks':[{'route':r['route'],'callback':r['callback'],'source_scores':r['score']}for r in chosen],'note':'Actual independent NES RGB on fixed source-only-selected unsnapped route poses; same current world state and source-linedef reference, previous callback display lag. Exclude actual OAM and pure geometry masks; per-pixel and local gradient/structure metrics on same actual tile masks. Geometry remains exact to V17, not full source polygon geometry.'},indent=2))
