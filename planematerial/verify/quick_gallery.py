"""Small currently matched actual native source views for visual inspection."""
import csv,sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'scaleroom/src');sys.path.insert(0,'phase/verify')
from fast_source import FastWad
W=FastWad('doom-box.zip');P=Path('worldmaterial-final/inputs');O=Path('planematerial-final');B=Path('worldmaterial-final/quick');R={'V30':'worldmaterial-final/candidate.nes','D':'planematerial-final/source-hue/floor-structured.nes','F':'planematerial-final/split/split.nes'}
cases=[]
for route in ('near-wall','near-blue','pool','tour'):
 trace=list(csv.DictReader(open(B/(route+'.csv'))));best=None
 for i in range(130,len(trace)-1,23):
  r=trace[i]
  if r['mode']!='1':continue
  z=(int(r['x'])/8-800,-2016-int(r['y'])/8,int(r['yaw']),int(r['doors']))
  f,m,d=W.view_fast(*z,width=256,height=144)
  if route=='near-blue':score=np.sum((m==3)&(f[:,:,2]>f[:,:,0].astype(int)+20))
  elif route=='near-wall':score=np.sum((m==3)&(d<100))
  elif route=='pool':score=np.sum((m==1)&(f[:,:,1]>f[:,:,0].astype(int)+15))
  else:score=np.sum(m==3)*np.sum(m==1)
  if best is None or score>best[0]:best=(score,i,f,z)
 _,i,ref,z=best;ims=[ref]
 for k,rom in R.items():
  q=subprocess.Popen(['tools/headless-fullram',rom,str(P/(route+'.pad')),str(O/f'gallery-{route}-{k}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  for j in range(len(trace)):
   b=q.stdout.read(240*256*3);assert len(b)==240*256*3
   if j==i+1:ims.append(np.frombuffer(b,np.uint8).reshape(240,256,3)[24:168].copy())
  assert q.wait()==0
 cases.append((route,i,z,ims))
im=Image.new('RGB',(1536,245*len(cases)+40),'#141920');dr=ImageDraw.Draw(im);fnt=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for k,t in enumerate(['Source WAD view','V30 actual NES','D actual NES','F actual NES']):dr.text((6+384*k,8),t,font=fnt,fill='white')
for j,(n,i,z,ims) in enumerate(cases):
 for k,v in enumerate(ims):im.paste(Image.fromarray(v).resize((384,216),Image.Resampling.NEAREST),(384*k,34+j*245))
 dr.text((7,251+j*245),f'{n} callback {i} actual pose {z}',font=fnt,fill='white')
im.save(O/'quick-gallery.png');print([(x[0],x[1],x[2])for x in cases])
