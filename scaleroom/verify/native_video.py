"""Actual native connected corridor and legacy comparison. Captions
outside authentic captured NES raster, no host-rendered frames/audio."""
import argparse,csv,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('captures');p.add_argument('video');p.add_argument('--mode',choices=['portal','matched'],default='portal');p.add_argument('--core',choices=['nestopia','fceumm'],default='nestopia');a=p.parse_args();B=Path(a.captures);G=json.load(open(Path(a.build)/'layout.json'));sec=np.load(Path(a.build)/'sector.npy');s=''if a.core=='nestopia'else '-fce'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
routes=['portal']if a.mode=='portal'else ['legacy-turn','legacy-cardinal','legacy-diagonal','legacy-offaxis'];W,H=(768,804)if a.mode=='portal'else(1024,574)
q=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-video_size',f'{W}x{H}','-framerate','60098814/1000000','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',a.video],stdin=subprocess.PIPE);rep=[]
for r in routes:
 ds=[B/'captures']if a.mode=='portal'else [B/'v25-controls',B/'captures'];t=[list(csv.DictReader(open(d/(r+s+'.csv'))))for d in ds];N=len(t[-1]);A=[np.memmap(d/(r+s+'.rgb'),np.uint8,mode='r').reshape(N,240,256,3)for d in ds]
 start=0 if a.mode=='portal'else 140;end=N
 if a.mode=='matched':assert all(t[0][i]['x']==t[1][i]['x']and int(t[0][i]['y'])+112==int(t[1][i]['y'])and t[0][i]['yaw']==t[1][i]['yaw']for i in range(N)if t[1][i]['mode']=='1')
 for i in range(start,end):
  f=Image.new('RGB',(W,H),'#15181d');dr=ImageDraw.Draw(f)
  if a.mode=='portal':
   dr.text((8,7),'V26 native corridor: actual connected E1M1 source geometry',font=font,fill='white');f.paste(Image.fromarray(A[0][i]).resize((768,720),Image.Resampling.NEAREST),(0,34))
   row=t[-1][max(0,i-1)];x,y=int(row['x']),int(row['y']);k=int(sec[y,x])if row['mode']=='1'else -1
   dr.text((8,758),'Actual '+a.core+' output at 60.0988Hz | ordinary MMC5',font=small,fill='white')
   txt='Boot/reset'if k<0 else ('Beyond original V25 room / source sector '+str(k) if y<112 else 'Original room / source sector '+str(k))
   dr.text((8,780),txt+f' | physical grid {x},{y} | callback {i}',font=small,fill='white')
  else:
   dr.text((8,5),r+' | V25 room',font=font,fill='white');dr.text((520,5),r+' | V26 expanded',font=font,fill='white')
   for j,u in enumerate(A):f.paste(Image.fromarray(u[i]).resize((512,480),Image.Resampling.NEAREST),(512*j,36))
   row=t[-1][max(0,i-1)];dr.text((8,523),'Same physical source position and controller. Real native '+a.core+' frames.',font=small,fill='white')
   dr.text((8,545),f'Expanded grid {row["x"]},{row["y"]} (legacy y+112); yaw {row["yaw"]}; callback {i}',font=small,fill='white')
  q.stdin.write(f.tobytes())
 rep.append(dict(route=r,start=start,end=end-1,frames=end-start))
q.stdin.close();assert q.wait()==0
print(json.dumps(dict(core=a.core,mode=a.mode,native_hz=60.098814,muted=True,segments=rep,total_native_frames=sum(z['frames']for z in rep)),indent=2))
