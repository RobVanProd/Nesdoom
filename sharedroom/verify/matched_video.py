"""Concatenate matched-input actual native RGB clips at native cadence.
No frame interpolation, postprocess, audio, or host-generated gameplay."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('captures');p.add_argument('video');p.add_argument('--core',choices=['nestopia','fceumm'],default='nestopia');a=p.parse_args()
B=Path(a.captures);s='' if a.core=='nestopia' else '-fce';routes=[('approach-offset','Previous 6-cell offset'),('approach-odd','New odd offset'),('diag-ne','Northeast diagonal'),('diag-se','Southeast diagonal'),('diag-offset','Offset diagonal'),('approach-oblique','Oblique non-axis / still stepped')]
W,H=1024,574;font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate','60098814/1000000','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',a.video],stdin=subprocess.PIPE)
report=[];count=0
for route,label in routes:
 old=B.resolve().parent/'depthrow-final'/'captures'
 if not (old/(route+s+'.rgb')).exists():old=B/'v24-controls'
 dirs=[old,B/'captures'];t=[list(csv.DictReader(open(d/(route+s+'.csv'))))for d in dirs];N=len(t[0]);D=[np.memmap(d/(route+s+'.rgb'),np.uint8,mode='r').reshape(N,240,256,3)for d in dirs]
 ids=[i for i in range(3,N-2)if t[0][i]['mode']=='1' and int(t[0][i]['pad'])&12 and t[0][i]['yaw']==t[0][i-1]['yaw']]
 start,end=max(0,min(ids)-4),min(N,max(ids)+6)
 assert all(all(t[0][i][k]==t[1][i][k]for k in ('x','y','yaw','pad','mode'))for i in range(start,end))
 z=Image.new('RGB',(W,H),'#15181d');dr=ImageDraw.Draw(z)
 dr.text((8,5),label+' | V24 before',font=font,fill='white');dr.text((520,5),label+' | V25 shared view blocks',font=font,fill='white')
 dr.text((8,523),'Same game input and physical position. Each image is actual '+a.core+' output, 60.0988 Hz.',font=small,fill='white')
 dr.text((8,544),'V25 exact forward depth for eight movement axes. Oblique angle remains stepped.',font=small,fill='white')
 for i in range(start,end):
  f=z.copy()
  for j,A in enumerate(D):f.paste(Image.fromarray(A[i]).resize((512,480),Image.Resampling.NEAREST),(j*512,36))
  row=t[0][max(0,i-1)];ImageDraw.Draw(f).text((8,561),f"Physical grid {row['x']},{row['y']} / yaw {row['yaw']} / controller callback {i} / pad {row['pad']}",font=small,fill='white')
  q.stdin.write(f.tobytes());count+=1
 report.append(dict(route=route,start=start,end=end-1,frames=end-start,same_physical_pose=True))
q.stdin.close();assert q.wait()==0
print(json.dumps(dict(core=a.core,total_native_frames=count,native_hz=60.098814,muted=True,segments=report),indent=2))
