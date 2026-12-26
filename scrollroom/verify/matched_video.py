"""Native matched source-world controls. Actual 256x240 core frames only,
nearest-neighbor enlargement. Captions outside native raster, no added music
or temporal blending. Hold/camera evidence from actual recorded controller."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('captures');p.add_argument('video');p.add_argument('--route',choices=['fullturn','approach','approach-north'],default='fullturn');a=p.parse_args()
B=Path(a.captures);V=['v22','snap','lateral'];routes={'fullturn':(131,388),'approach':(269,378),'approach-north':(131,237)};start,end=routes[a.route]
labels=['V22 56 stored headings','V23 40 stored headings / snap','V23 40 headings + native pan']
dirs=[B/'v22-controls',B/'snap-final',B/'lateral-final']
t=[list(csv.DictReader(open(d/(a.route+'.csv'))))for d in dirs];N=len(t[0]);end=min(end,N);D=[np.memmap(d/(a.route+'.rgb'),np.uint8,mode='r').reshape(N,240,256,3)for d in dirs]
assert all(all(all(q[i][k]==t[0][i][k]for k in ('x','y','yaw'))for q in t)for i in range(start,end))
W=1536;H=550;font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
base=Image.new('RGB',(W,H),'#15181d');dr=ImageDraw.Draw(base)
for k,name in enumerate(labels):dr.text((k*512+8,4),name,fill='white',font=font)
s='Same real 256-tick stationary turn • native frames, not interpolation' if a.route=='fullturn' else 'Same real fixed-yaw physical approach/reverse • source wall blocks kept'
dr.text((8,515),s,fill='white',font=font)
q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate','60098814/1000000','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',a.video],stdin=subprocess.PIPE)
for i in range(start,end):
 f=base.copy()
 for j,z in enumerate(D):f.paste(Image.fromarray(z[i]).resize((512,480),Image.Resampling.NEAREST),(j*512,30))
 # Previous callback correspondence. Native room position is same
 # physical 2u grid across all variants.
 row=t[0][max(0,i-1)];ImageDraw.Draw(f).text((8,535),f"Native controller callback {i} • player position {row['x']},{row['y']} • yaw {row['yaw']} • source wall blocks {row['blocks']}",fill='white',font=font)
 q.stdin.write(f.tobytes())
q.stdin.close();assert q.wait()==0
print(json.dumps(dict(route=a.route,native_frames=end-start,start=start,end=end-1,actual_pose_same_all=True,muted=True,native_hz=60.098814,note='All video frames genuine unmodified native RGB except nearest-neighbor display enlargement and labels outside captured raster.'),indent=2))
