"""Actual RGB from independent unmodified emulators, identical pad/scene/world."""
import argparse,subprocess,numpy as np,csv,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('frontend');p.add_argument('candidate');p.add_argument('control');p.add_argument('pad');p.add_argument('out');p.add_argument('--gallery');p.add_argument('--ram',required=True);a=p.parse_args();d=Path(a.out);d.mkdir(exist_ok=True,parents=True)
want=range(1540,2011);captures=[];tr=[]
for k,r in enumerate([a.candidate,a.control]):
 f=d/f'visual-{k}.csv';q=subprocess.Popen([a.frontend,r,a.pad,str(f),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);ret={}
 for i in range(2011):
  data=q.stdout.read(256*240*3);assert len(data)==256*240*3
  if i in want:ret[i]=np.frombuffer(data,np.uint8).reshape(240,256,3).copy()
 assert q.wait()==0;captures.append(ret);tr.append(list(csv.DictReader(open(f))))
keys=['mode','x','y','yaw','hp','ammo','frags','doors','shots','blocks','target','display_hash'];assert all(all(x[k]==y[k]for k in keys)for x,y in zip(*tr)), 'nonvisual state mismatch'
ram=np.fromfile(a.ram,np.uint8).reshape(-1,2048);assert len(ram)==2011
records=[]
for f in want:
 x,y=(u[f]for u in captures);diff=np.any(x!=y,axis=-1);mask=np.zeros((240,256),bool)
 for sy,tile,attr,sx in ram[f-1,0x290:0x2f0].reshape(-1,4).astype(int):
  if sy>=239:continue
  if 1547<=f<=1553 or 1571<=f<=1577:chosen=(attr&3)==0
  else:chosen=188<=tile<=191
  if chosen:mask[max(24,sy+1):min(168,sy+9),sx:min(256,sx+8)]=True
 n=int(np.count_nonzero(diff&mask));other=int(np.count_nonzero(diff[24:168]&~mask[24:168]));records.append([f,n,other])
flash=[v for v in records if 1547<=v[0]<=1553 or 1571<=v[0]<=1577];corpse=[v for v in records if v[0]>=1595];bestFlash=max(flash,key=lambda v:v[1]);bestCorpse=max(corpse,key=lambda v:v[1]);assert bestFlash[1]>0 and bestCorpse[1]>0
report={'world_state_mismatches':0,'max_hit_flash_actual_changed_scene_pixels':bestFlash,'max_corpse_actual_changed_scene_pixels':bestCorpse,'positive_flash_frames':sum(v[1]>0 for v in flash),'positive_corpse_frames':sum(v[1]>0 for v in corpse),'note':'Native sprite OAM rectangle mask at preceding publication. Third per-frame metric counts other changed scene pixels (including potential budget-related item suppression), not attributed to combat art.','records':records};print(json.dumps(report,indent=2))
if a.gallery:
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
 im=Image.new('RGB',(1024,1060),'#11141b');t=ImageDraw.Draw(im);t.text((8,6),'Actual emulator RGB • same controller and game state',font=bold,fill='white');t.text((8,35),f'Source actor hit flash ({bestFlash[1]} changed scene pixels)',font=font,fill='#ffe4a8');t.text((520,35),'Visual-only disabled control',font=font,fill='#ccd1ea');t.text((8,545),f'Persistent original corpse ({bestCorpse[1]} pixels)',font=font,fill='#8fdfc9');t.text((520,545),'Visual-only disabled control',font=font,fill='#ccd1ea')
 for row,v in enumerate((bestFlash,bestCorpse)):
  for col,ex in enumerate(captures):im.paste(Image.fromarray(ex[v[0]]).resize((512,480),Image.Resampling.NEAREST),(512*col,60+510*row))
 im.save(a.gallery)
