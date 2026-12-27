"""Actual silent same-input NES raster for instrumented V33 timing probes.
No rendered improvement is claimed: shadows only compute native U.
Timeline has disjoint explicitly reported travel cuts. Raw stock Nestopia
frames, labels and nearest-neighbor scaling only.
"""
import argparse,csv,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
p=argparse.ArgumentParser();p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
roms={'V31G qualified fallback':'planematerial-final/floor-final/split.nes','V33 Q6 32-column shadow':'continuousuv-final/probe-32/probe.nes','V33 LUT 32-column shadow':'continuousuv-final/lookup-32/probe.nes'}
pad=Path('worldmaterial-final/inputs/combat-type1-9.pad');base=list(csv.DictReader(open('planematerial-final/final-panel/combat-type1-9.csv')));q=list(csv.DictReader(open('continuousuv-final/native/probe32.csv')));t=list(csv.DictReader(open('continuousuv-final/lookup-native/probe32.csv')));N=len(base);assert len(q)==len(t)==N==pad.stat().st_size
R=[None,np.fromfile('continuousuv-final/native/probe32-ram.bin',np.uint8).reshape(-1,2048),np.fromfile('continuousuv-final/lookup-native/probe32-ram.bin',np.uint8).reshape(-1,2048)]
# Deterministic choose boot + first actual missed publication and hardest
# callback. Captions outside the native viewport disclose differences.
misses=[]
for v in (q,t):
 z=np.array([int(x['pub']) for x in v]);b=np.array([int(x['pub'])for x in base]);i=np.flatnonzero((np.diff(z,prepend=z[0])<np.diff(b,prepend=b[0]))&np.array([x['mode']=='1' for x in v]));misses.append(int(i[0]))
ranges=[(0,175),(max(126,misses[0]-70),min(N-1,misses[0]+95)),(max(126,misses[1]-70),min(N-1,misses[1]+95)),(1650,1820)]
# Merge overlapping intervals so no duplicate frames/artificial repeat.
merged=[]
for lo,hi in sorted(ranges):
 if merged and lo<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
 else:merged.append((lo,hi))
rate='600988139/10000000';W,H=1536,588;out=O/'Nesdoom-v33-native-projection-probe.mp4';enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',rate,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
procs=[subprocess.Popen(['tools/headless-fullram',r,str(pad),str(O/f'native-{i}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for i,r in enumerate(roms.values())]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);count=0
for i in range(N):
 raw=[p.stdout.read(256*240*3)for p in procs];assert all(len(z)==256*240*3 for z in raw)
 if not any(lo<=i<=hi for lo,hi in merged):continue
 I=Image.new('RGB',(W,H),'#14191e');d=ImageDraw.Draw(I)
 for k,(name,b,trace,ram)in enumerate(zip(roms,raw,(base,q,t),R)):
  x0=k*512;d.text((x0+8,6),name,font=font,fill='white');I.paste(Image.frombytes('RGB',(256,240),b).resize((512,480),Image.Resampling.NEAREST),(x0,32));v=trace[i];d.text((x0+8,516),f'Native sim {v["sim"]} / pub {v["pub"]}; parent pub deficit {int(base[i]["pub"])-int(v["pub"])}',font=small,fill='white')
  if ram is not None and v['mode']=='1':
   vals=ram[i,0x626:0x62e];n=int(ram[i,0x62e]);far=k==2 and n>=128;n&=127;d.text((x0+8,535),f'Native U bytes {vals[:4].tolist()} • valid slopes {n}/32'+(' • far folded'if far else''),font=small,fill='#a7d8f5')
 d.text((8,558),f'Controller replay callback {i} • real NTSC 60.10Hz • original renderer art unchanged • shadow arithmetic only • rejected • travel cuts • silent',font=small,fill='#d2d5d8');enc.stdin.write(I.tobytes());count+=1
enc.stdin.close();assert enc.wait()==0;assert all(p.wait()==0 for p in procs)
report=dict(actual_native_frames=count,actual_core='Nestopia',actual_native_refresh_hz=60.0988139,controller_sha256=hashlib.sha256(pad.read_bytes()).hexdigest(),included_callback_ranges=merged,first_native_publication_miss_callbacks=misses,rom_hashes={k:hashlib.sha256(Path(v).read_bytes()).hexdigest()for k,v in roms.items()},video_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),note='Real native frame rasters, including actual boot and hard replay. Overlaid native telemetry labels and nearest-neighbor scaling only; no source rendering, no fabricated frame cadence, no gameplay visual improvement.')
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
