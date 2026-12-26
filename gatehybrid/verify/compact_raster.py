"""Exact actual raster comparison, independent RGB capture. Distinguish
gameplay and sceneries from raster timing artifacts of NES sprite uploads."""
import subprocess,csv,json,numpy as np
from PIL import Image,ImageDraw
from pathlib import Path
A='phase-deliverables/Nesdoom-v21-local.nes';B='gatehybrid-final/compact.nes';P='gatehybrid-final/inputs/combat-type1-9.pad';D=Path('gatehybrid-final/raster-compact');D.mkdir(exist_ok=True)
out={}
for core in ('headless-fullram','fce-headless-fullram'):
 f=[subprocess.Popen(['tools/'+core,i,P,str(D/(str(j)+core+'.csv')),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for j,i in enumerate((A,B))]
 counter=np.zeros((240,256),np.int64);maxdiff=0;frames=0;sample=None
 for i in range(Path(P).stat().st_size):
  v=[np.frombuffer(q.stdout.read(240*256*3),np.uint8).reshape(240,256,3)for q in f];diff=np.any(v[0]!=v[1],2);counter+=diff;n=int(diff.sum());frames+=bool(n)
  if n>maxdiff:maxdiff=n;sample=(i,v[0].copy(),v[1].copy(),diff.copy())
 assert all(q.wait()==0 for q in f)
 out[core]={'different_callbacks':frames,'total_different_pixels':int(counter.sum()),'maximum_frame_pixels':maxdiff,'changed_bounds':np.argwhere(counter>0).min(0).tolist()+np.argwhere(counter>0).max(0).tolist() if maxdiff else None,'playfield_pixels':int(counter[24:168].sum()),'hud_pixels':int(counter[:24].sum()),'border_pixels':int(counter[168:].sum())}
 if sample:
  i,a,b,d=sample;G=Image.new('RGB',(768,260),'#1e1e1e');dr=ImageDraw.Draw(G);dr.text((0,0),str(i)+' before / compact / exact difference',fill='white')
  for j,z in enumerate((a,b,np.repeat(d[:,:,None]*255,3,2).astype(np.uint8))):G.paste(Image.fromarray(z),(j*256,20))
  G.save(D/(core+'.png'))
(D/'report.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
