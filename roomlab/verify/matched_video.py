import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('captures');p.add_argument('video');a=p.parse_args();B=Path(a.captures)
files=[B/'baselines/v18',B/'baselines/v21',B/'dither/spin']
labels=['V18 full Hangar strip atlas','V21 full Hangar world-U strips','V22 bounded full-view room atlas']
t=[list(csv.DictReader(open(str(f)+'.csv')))for f in files];N=len(t[0]);start=138;assert all(len(q)==N for q in t)
assert all(t[0][i]['yaw']==t[1][i]['yaw']==t[2][i]['yaw']for i in range(start,N))
D=[np.memmap(str(f)+'.rgb',np.uint8,mode='r',shape=(N,240,256,3))for f in files]
W=1536;H=536;title=Image.new('RGB',(W,H),'#15191d');d=ImageDraw.Draw(title);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for k,s in enumerate(labels):d.text((k*512+8,5),s,font=font,fill='white')
d.text((8,514),'Same actual physical spawn and controller yaw  •  native NTSC frames, no interpolation  •  V22 only bounded room',font=font,fill='white')
q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate','60098814/1000000','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',a.video],stdin=subprocess.PIPE)
for i in range(start,N):
 frame=title.copy()
 for j,m in enumerate(D):frame.paste(Image.fromarray(m[i]).resize((512,480),Image.Resampling.NEAREST),(j*512,30))
 q.stdin.write(frame.tobytes())
q.stdin.close();assert q.wait()==0
print(json.dumps(dict(native_frames=N-start,match_from_callback=start,match_to_callback=N-1,actual_yaw_all_exact=True,source_yaw_motion='fixed arbitrary pad turn/reverse at actual same world spawn',native_hz=60.098814,muted=True),indent=2))
