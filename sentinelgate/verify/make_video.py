"""Actual native three-ROM comparison, no generated imagery, sound or
interpolation. Disclosed hard cuts omit long identical travel. Slow
controller pulses are recorded at genuine native 60.10-Hz cadence.
"""
import argparse,subprocess,json,csv,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('feather');p.add_argument('candidate');p.add_argument('inputs');p.add_argument('captures');p.add_argument('out');a=p.parse_args();P=Path(a.inputs);C=Path(a.captures);O=Path(a.out);O.parent.mkdir(exist_ok=True,parents=True)
S=json.load(open(P/'slow-route-spec.json'));S=[q for q in S if q['route']in ('slow-south-closed','slow-south-open','slow-offset-open')]
W,H=1536,548;rate='600988139/10000000';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
q=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',rate,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(O)],stdin=subprocess.PIPE)
count=0;meta=[]
for j,e in enumerate(S):
 route=e['route'];pad=P/(route+'.pad');trace=list(csv.DictReader(open(C/(route+'.csv'))));ram=np.fromfile(C/(route+'-ram.bin'),np.uint8).reshape(-1,2048)
 f=[subprocess.Popen(['tools/headless-fullram',rom,str(pad),str(O.parent/f'{route}-video-{k}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for k,rom in enumerate([a.base,a.feather,a.candidate])]
 start=e['approach'][0]-18;end=e['retreat'][1]+3
 for i in range(len(trace)):
  z=[r.stdout.read(240*256*3)for r in f];assert all(len(v)==240*256*3 for v in z)
  if not ((j==0 and i<150)or start<=i<end):continue
  I=Image.new('RGB',(W,H),'#151a23');d=ImageDraw.Draw(I)
  for k,name in enumerate(('V21 global • actual NES','V28 adaptive • actual NES','V29 live ray mix • actual NES')):
   d.text((512*k+8,5),name,font=font,fill='white')
   I.paste(Image.frombytes('RGB',(256,240),z[k]).resize((512,480),Image.Resampling.NEAREST),(512*k,46))
  r=trace[max(0,i-1)];m=ram[max(0,i-1)]
  text='Cold boot • three physical cartridge emulations'if i<150 else f"{route.replace('-',' ')} • callback {i} • X {int(r['x'])/8-800:.1f} Y {-2016-int(r['y'])/8:.1f} • gate {'OPEN'if int(r['doors'])&1 else 'CLOSED'} • V29 {'mixed '+str(m[0x6fe])+' original rays'if m[0x6fd]else 'local'if m[0x6ef]else 'global'}"+(f' {4 if m[0x6f5]else 8}u'if m[0x6ef]else '')
  d.text((8,28),text,font=small,fill='#b9d1e8')
  d.text((8,530),'Native 60.10 Hz output • silent • matched real controller states • hard cuts omit travel • experimental: better fixed-band motion, strict seam gate still fails',font=small,fill='#b7c2cd')
  q.stdin.write(I.tobytes());count+=1
 assert all(r.wait()==0 for r in f)
 meta.append(dict(route=route,total=len(trace),included_callback_ranges=([[0,149]]if j==0 else[])+[[start,end-1]],controller_sha256=hashlib.sha256(pad.read_bytes()).hexdigest()))
q.stdin.close();assert q.wait()==0
O.with_suffix('.json').write_text(json.dumps(dict(frames=count,fps=60.09881390,actual_stock_core='Nestopia',rom_sha256=[hashlib.sha256(Path(z).read_bytes()).hexdigest()for z in (a.base,a.feather,a.candidate)],video_sha256=hashlib.sha256(O.read_bytes()).hexdigest(),routes=meta,note='Matched actual native emulator pixels, captions and nearest-neighbor scaling only. No original music or external video reproduced.'),indent=2))
print(count,'actual native frames')
