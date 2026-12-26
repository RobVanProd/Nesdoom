"""Side-by-side actual matched native RGB at original emulator cadence.
Frames only cropped/scaled nearest; no temporal blending or invented
render. All game output including native black timing interval shown."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('captures');p.add_argument('video');p.add_argument('--versions',nargs='+',default=['v18','v20','phase']);p.add_argument('--labels',nargs='+',default=['V18 • source RGB','V20 • source families','Experimental • rejected fixed phase']);a=p.parse_args()
B=Path(a.captures);starts={'near-wall':1780,'near-blue':840};n=len(a.versions);W=n*512;H=536;font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate','60098814/1000000','-i','-','-an','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',a.video],stdin=subprocess.PIPE)
summary=[]
for route,start in starts.items():
 traces=[list(csv.DictReader(open(B/f'{route}-{v}.csv')))for v in a.versions]
 N=len(traces[0]);assert all(len(t)==N for t in traces)
 state=['mode','x','y','yaw','hp','ammo','doors','frags','shots','target','visible']
 assert all(all(all(t[i][k]==traces[0][i][k]for k in state)for i in range(start,N))for t in traces)
 data=[np.memmap(B/f'{route}-{v}.rgb',np.uint8,mode='r',shape=(N-start,240,256,3))for v in a.versions]
 title=Image.new('RGB',(W,H),'#171e25');d=ImageDraw.Draw(title)
 for k,label in enumerate(a.labels):d.text((k*512+8,5),label,font=font,fill='white')
 routeText='Near-wall movement and turning from native tour' if route=='near-wall' else 'Alternate near-wall movement from native ammo-miss route'
 d.text((8,514),routeText+'  |  identical recorded NES pad input  •  native 60.10 Hz',font=small,fill='white')
 for i in range(N-start):
  frame=title.copy()
  for k,arr in enumerate(data):
   frame.paste(Image.fromarray(arr[i]).resize((512,480),Image.Resampling.NEAREST),(512*k,31))
  q.stdin.write(frame.tobytes())
 summary.append(dict(route=route,first_callback=start,last_callback=N-1,frames=N-start,matched_state_keys=state))
q.stdin.close();assert q.wait()==0
print(json.dumps(dict(frames=sum(x['frames']for x in summary),native_hz=60.098814,clips=summary,versions=a.versions,muted=True),indent=2))
