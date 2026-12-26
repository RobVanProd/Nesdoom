"""Match actual native RGB to the independent source-linedef WAD view.
Emulator images are direct captures at preceding publication +1; source
reference explicitly labeled analytical continuous view (not original exe)."""
import argparse,csv,subprocess,numpy as np,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('frontend');p.add_argument('wad');p.add_argument('layout');p.add_argument('old');p.add_argument('new');p.add_argument('pad');p.add_argument('trace');p.add_argument('out');p.add_argument('--callback',type=int,default=3836);a=p.parse_args()
z=list(csv.DictReader(open(a.trace)));i=a.callback;target=i+1;q=z[i];g=json.load(open(a.layout));x=g['origin'][0]+int(q['x'])/8;y=g['origin'][1]-int(q['y'])/8;yaw=int(q['yaw']);doors=int(q['doors']);actual=[]
for k,r in enumerate((a.old,a.new)):
 proc=subprocess.Popen([a.frontend,r,a.pad,a.out+f'.{k}.csv','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 for j in range(len(z)):
  b=proc.stdout.read(256*240*3);assert len(b)==256*240*3
  if j==target:actual.append(np.frombuffer(b,np.uint8).reshape(240,256,3).copy())
 assert proc.wait()==0
w=Wad(a.wad);rgb,_,_=w.view(x,y,yaw,doors,width=256,height=144)
im=Image.new('RGB',(1536,350),'#11141b');d=ImageDraw.Draw(im);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',19);f2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
d.text((8,5),'SOURCE GATE / FLOOR MATERIAL MATCH',font=f,fill='white');d.text((8,32),f'Actual same world pose • callback {target} • doors {doors} • 60.10Hz cartridge captures',font=f2,fill='#cdd6e8')
for j,(t,img)in enumerate([('V16 actual NES',actual[0][24:168]),('V17 actual NES',actual[1][24:168]),('Independent source WAD reference',rgb)]):
 d.text((j*512+8,55),t,font=f,fill='#bfe7de' if j==1 else 'white');im.paste(Image.fromarray(img).resize((512,288),Image.Resampling.NEAREST),(j*512,78))
# Preserve all crop rows, with a short note about the analytical reference.
out=Image.new('RGB',(1536,390),'#11141b');out.paste(im,(0,0));
# im had a 16px short bottom in default layout; paste the complete actual panels.
for j,img in enumerate([actual[0][24:168],actual[1][24:168],rgb]):out.paste(Image.fromarray(img).resize((512,288),Image.Resampling.NEAREST),(512*j,78))
d=ImageDraw.Draw(out);d.text((8,370),'Actual NES playfield crops; independent source view at matching pose (continuous reference rays, no host-rendered gameplay).',font=f2,fill='#cdd6e8');out.save(a.out)
