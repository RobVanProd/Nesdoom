"""Actual silent same-input native NES comparison of rejected V32
research controls, not a generated reference scene or interpolated clip."""
import argparse,csv,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--mode',choices=('wall','phase'),required=True);p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(exist_ok=True,parents=True);P=Path('worldmaterial-final/inputs');B=Path('planematerial-final/final-quick');rate='600988139/10000000';W,H=1536,546;font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
if a.mode=='wall':
 names={'V31G qualified fallback':'planematerial-final/floor-final/split.nes','V32C gradient experimental':'wallmaterial-final/C.nes','V32H contrast experimental':'wallmaterial-final/contrast/C.nes'};routes=[('near-wall',[(0,141),(130,390),(1850,2110)]),('near-blue',[(690,960)]),('pool',[(3710,3966)]),('tour',[(2320,2550)])];out=O/'Nesdoom-v32-wall-tradeoff.mp4'
else:
 names={'V31G original':'planematerial-final/floor-final/split.nes','V32P phase jump rejected':'wallmaterial-final/P.nes','V32J guarded rollback':'wallmaterial-final/J.nes'};out=O/'Nesdoom-v32-subcell-phase-proof.mp4';routes=[];state=np.load('worldmaterial-build/raw-state-rows.npy');cells={int(v):i for i,v in enumerate(np.load('worldmaterial-source/cells.npy'))};offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);q=json.load(open('wallmaterial-final/phase-only/patch-material-selection.json'));slotmap=np.full(5120,-1,np.int32)
 for z in q['phase_output_retargets']:slotmap[z['slot']*5+z['phase']]=z['new_profile']
 def info(r):
  x,y=int(r['x']),int(r['y']);ix=cells.get(y//256*160+x//256,-1);xx=(x&255)//32;yy=(y&255)//32;ph=0 if 3<=xx<5 and 3<=yy<5 else 1+(yy//4)*2+xx//4
  if ix<0:return ph,np.full(32,-1,np.int32)
  q=state[ix,(int(r['yaw'])+offs)&255];return ph,np.where(q&0xc000==0x4000,slotmap[(q&0x3fff).clip(0,1023)*5+ph],-1)
 for rt in ('near-wall','near-blue','stress'):
  t=list(csv.DictReader(open(B/(rt+'.csv'))));ram=np.fromfile(B/(rt+'-ram.bin'),np.uint8).reshape(-1,2048);prev=None;events=[];ids=ram[:,0x540:0x560].astype(np.uint16)+256*ram[:,0x580:0x5a0].astype(np.uint16)
  for i,v in enumerate(t):
   if v['mode']!='1':prev=None;continue
   ph,u=info(v)
   if prev is not None and i>=1:
    p0,u0=prev;z=t[i-1]
    if ph!=p0 and (int(v['x'])//256,int(v['y'])//256,v['yaw'])==(int(z['x'])//256,int(z['y'])//256,z['yaw']):
     n=int(np.count_nonzero((ids[i]==ids[i-1])&(u!=u0)&((u>=0)|(u0>=0))))
     if n:events.append((n,i))
   prev=(ph,u)
  ranges=[]
  for n,i in sorted(events,reverse=True):
   if any(a0-30<=i<=b0+30 for a0,b0 in ranges):continue
   ranges.append((max(120,i-70),min(len(t)-1,i+90)))
   if len(ranges)>=2:break
  if ranges:routes.append((rt,sorted(ranges)))
 assert routes
enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',rate,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE);count=0;proof=[]
for route,ranges in routes:
 trace=list(csv.DictReader(open(B/(route+'.csv'))));pad=P/(route+'.pad');assert len(trace)==pad.stat().st_size
 procs=[subprocess.Popen(['tools/headless-fullram',r,str(pad),str(O/f'{a.mode}-{route}-{i}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for i,r in enumerate(names.values())]
 for i in range(len(trace)):
  A=[z.stdout.read(256*240*3)for z in procs];assert all(len(z)==256*240*3 for z in A)
  if not any(lo<=i<=hi for lo,hi in ranges):continue
  I=Image.new('RGB',(W,H),'#15191e');d=ImageDraw.Draw(I)
  for k,(nm,raw)in enumerate(zip(names,A)):
   d.text((512*k+8,6),nm+' • actual NES',font=font,fill='white');I.paste(Image.frombytes('RGB',(256,240),raw).resize((512,480),Image.Resampling.NEAREST),(512*k,43))
  t=trace[max(0,i-1)];desc=f'{route.replace("-"," ")} • callback {i} • actual camera ({int(t["x"])/8-800:.1f},{-2016-int(t["y"])/8:.1f}) • original geometry preserved'
  if a.mode=='phase'and t['mode']=='1':desc+=f' • subcell phase {info(t)[0]}'
  d.text((8,27),desc,font=small,fill='#b6c8dd');d.text((8,528),'Actual NTSC 60.10Hz • same original controller states • no interpolation • travel cuts • silent • RESEARCH CONTROLS NOT PROMOTED',font=small,fill='#c2c9d2');enc.stdin.write(I.tobytes());count+=1
 assert all(z.wait()==0 for z in procs);proof.append(dict(route=route,actual_input_callbacks=len(trace),included_callback_ranges=ranges,controller_sha256=hashlib.sha256(pad.read_bytes()).hexdigest()))
enc.stdin.close();assert enc.wait()==0;report=dict(actual_frames=count,fps=60.0988139,core='Nestopia',actual_same_input=True,source_ROM_sha256={k:hashlib.sha256(Path(v).read_bytes()).hexdigest()for k,v in names.items()},video_SHA256=hashlib.sha256(out.read_bytes()).hexdigest(),routes=proof,note='Actual genuine native raster; captions/scaling only, cuts disclosed; silent. Rejected experimental alternatives, V31G maintained.')
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
