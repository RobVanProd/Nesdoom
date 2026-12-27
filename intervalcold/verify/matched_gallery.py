"""One engineering gallery of actual native RGB from all four builds at
identical live player poses. Separate original source reference only.
No generated game footage, audio or interpolation.
"""
import argparse,csv,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'phase/verify');sys.path.insert(0,'scaleroom/src');from fast_source import FastWad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('candidate');p.add_argument('candidaterom');p.add_argument('fast');p.add_argument('fastrom');p.add_argument('overlay');p.add_argument('overlayrom');p.add_argument('control');p.add_argument('out');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
F=Path(a.fast);D=Path(a.candidate);G=Path(a.overlay)
items=[('V31G native control',F/'matched-pilot-control.csv',F/'matched-pilot.pad',a.control),('V36 hardware-direct native',F/'long-pilot.csv',F/'long.pad',a.fastrom),('V37 exact-plane scripts native',G/'long-pilot.csv',G/'long.pad',a.overlayrom),('V37 fast intervals native',D/'long-pilot.csv',D/'long.pad',a.candidaterom)]
def read(p):
 z=list(csv.DictReader(open(p)));last=-1;mp={}
 for i,v in enumerate(z):
  if v['mode']=='1'and v['sim']==v['pub']and v['pub']!=last and i+1<len(z):mp[(int(v['x'])/8-800,-2016-int(v['y'])/8,int(v['yaw']),int(v['doors']))]=i+1
  last=v['pub']
 return z,mp
rows=[];maps=[]
for _,p0,_,_ in items:z,m=read(p0);rows.append(z);maps.append(m)
common=set.intersection(*(set(m)for m in maps));pick=[]
for x,y,h,d in [(1520,-2480,0,0),(1520,-2480,64,0),(1520,-2480,0,1),(1600,-2480,0,1),(1600,-2488,64,1),(1533,-2489,128,1)]:
 k=min((q for q in common if q[3]==d),key=lambda q:(abs(q[0]-x)+abs(q[1]-y)+2*abs(((q[2]-h+128)%256)-128),q))
 if k not in pick:pick.append(k)
views=[]
for j,(name,t,pad,rom)in enumerate(items):
 needed={maps[j][q]:q for q in pick};out={};P=subprocess.Popen(['tools/headless-fullram',str(rom),str(pad),str(O/f'recapture{j}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 for i in range(len(rows[j])):
  b=P.stdout.read(256*240*3);assert len(b)==256*240*3
  if i in needed:out[needed[i]]=np.frombuffer(b,np.uint8).reshape(240,256,3)[24:168].copy()
 assert P.wait()==0 and len(out)==len(pick);z=list(csv.DictReader(open(O/f'recapture{j}.csv')));assert len(z)==len(rows[j])and all(x['full_hash']==y['full_hash']and x['ram_hash']==y['ram_hash']for x,y in zip(z,rows[j]));views.append(out)
W=FastWad(a.wad);S=512;I=Image.new('RGB',(5*S,318*len(pick)+36),'#171b20');d=ImageDraw.Draw(I);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for i,n in enumerate(['Original source reference (NOT NES)']+[x[0]for x in items]):d.text((i*S+6,6),n,font=font,fill='white')
for j,q in enumerate(pick):
 ref,_,_=W.view_fast(*q,width=256,height=144)
 for i,z in enumerate([ref]+[v[q]for v in views]):I.paste(Image.fromarray(z).resize((S,288),Image.Resampling.NEAREST),(i*S,318*j+32))
 d.text((6,318*j+322),f'Actual matched live pose {q} | native output only in right four panes | V36/V37 bounded unqualified experiments',font=font,fill='white')
I.save(O/'matched-v31g-v36-v37-gallery.png');(O/'matched-gallery.json').write_text(json.dumps(dict(common_live_poses=len(common),selected_actual_poses=pick,actual_callback_indices=[{str(q):m[q]for q in pick}for m in maps],exact_native_recapture=True),indent=2));print('actual common poses',len(common),'selected',pick)
