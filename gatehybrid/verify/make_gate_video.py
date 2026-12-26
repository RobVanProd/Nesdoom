"""Silent, actual dual-ROM native emulator comparison. Nothing rendered
from host geometry into gameplay. Explicit hard cuts omit lengthy
identical travel before the independent gate routes. Original callback
cadence retained on both sides, no temporal interpolation."""
import argparse,subprocess,csv,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('candidate');p.add_argument('out');p.add_argument('--core',default='tools/headless-fullram');p.add_argument('--routes',nargs='+',default=['gatehybrid-final/gate-route.pad','gatehybrid-final/gate-heldout.pad']);a=p.parse_args();out=Path(a.out);out.parent.mkdir(exist_ok=True)
rate='600988139/10000000';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
W,H=1024,548
q=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',rate,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
N=0;report=[]
for j,pad in enumerate(a.routes):
 pad=Path(pad);n=pad.stat().st_size;f=[subprocess.Popen([a.core,rom,str(pad),str(out.parent/f'video-route{j}-{k}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for k,rom in enumerate([a.baseline,a.candidate])]
 for i in range(n):
  z=[r.stdout.read(240*256*3)for r in f];assert all(len(v)==240*256*3 for v in z)
  if not ((j==0 and i<180)or i>=2370):continue
  I=Image.new('RGB',(W,H),'#171b22');d=ImageDraw.Draw(I);d.text((8,6),'V21 global renderer • actual NES',font=font,fill='white');d.text((520,6),'V27 gate-local dual dictionary • actual NES',font=font,fill='white')
  d.text((8,28),'Cold boot' if i<180 else f'Controller route {j+1} • actual callback {i} (travel omitted) • matched live physics',font=small,fill='#c4d7e9')
  for k,v in enumerate(z):I.paste(Image.frombytes('RGB',(256,240),v).resize((512,480),Image.Resampling.NEAREST),(512*k,46))
  d.text((8,530),'Native NTSC 60.10 Hz output | no audio | stock MMC5 emulation | seam research candidate, not release',font=small,fill='#bfc8d4')
  q.stdin.write(I.tobytes());N+=1
 assert all(r.wait()==0 for r in f)
 report.append(dict(route=pad.name,cold_start_callbacks=n,clip_segments=([[0,179]]if j==0 else[])+[[2370,n-1]],source_pad_sha256=hashlib.sha256(pad.read_bytes()).hexdigest()))
q.stdin.close();assert q.wait()==0
(out.with_suffix('.json')).write_text(json.dumps(dict(frames=N,native_fps=60.09881390,actual_nes_core=a.core,codec='H264, silent',routes=report,actual_video_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),candidate_ROM_hash=hashlib.sha256(Path(a.candidate).read_bytes()).hexdigest(),note='Two real simultaneous independent native emulator runs with identical controller files. Pixel scaling and caption only; no host geometry, music or interpolation in recorded output.'),indent=2))
print('captured',N,'native frames')
