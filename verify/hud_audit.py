"""Independent actual RGB audit of the native 256x24 status HUD. Decode
the final cartridge CHR, map tile selections from real game state (not
an arbitrary screenshot), and compare held-out authentic emulator frames.
No emulator memory writes or host rendering of gameplay."""
import argparse,csv,json,subprocess,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('core');p.add_argument('rom');p.add_argument('pad');p.add_argument('trace');p.add_argument('ram');p.add_argument('meta');p.add_argument('out');p.add_argument('--gallery');p.add_argument('--stride',type=int,default=3);a=p.parse_args()
z=list(csv.DictReader(open(a.trace)));ram=np.fromfile(a.ram,np.uint8).reshape(-1,2048);assert len(z)==len(ram)
meta=json.load(open(a.meta));r=Path(a.rom).read_bytes();start=16+1048576+meta['bank']*4096;pat=np.zeros((256,8,8),np.uint8)
for k in range(256):
 raw=r[start+16*k:start+16*k+16]
 for y in range(8):
  for x in range(8):pat[k,y,x]=((raw[y]>>(7-x))&1)|(((raw[y+8]>>(7-x))&1)<<1)
attrs=np.array(meta['attrs'],dtype=np.int32).reshape(3,32);cols=[2,9,20]
def face(hp):return 3 if hp==0 else 2 if hp<35 else 1 if hp<75 else 0
def expected(t):
 mode=int(t['mode']);assert mode in (1,2,3);m=np.array(meta['map'],dtype=int).reshape(3,32).copy()
 for c,v in zip(cols,(int(t['ammo']),int(t['hp']),int(t['frags']))):
  A,B=divmod(v,10);m[0,c:c+2]=[meta['digits_top'][A],meta['digits_top'][B]];m[1,c:c+2]=[meta['digits_bottom'][A],meta['digits_bottom'][B]]
 f=face(int(t['hp']));m[:,14:18]=np.array(meta['faces'][12*f:12*f+12]).reshape(3,4);m[:,24:32]=np.array(meta['messages'][24*(mode-1):24*mode]).reshape(3,8)
 return (pat[m]+((attrs>>6)*4)[:,:,None,None]).transpose(0,2,1,3).reshape(24,256)
active=[i for i,t in enumerate(z)if int(t['mode']) in (1,2,3)]
assert all(ram[i,0x6eb]==face(int(z[i]['hp'])) for i in active),'wrong live face state'
trans=[i for i in active if i==0 or ram[i,0x6eb]!=ram[i-1,0x6eb] or z[i]['mode']!=z[i-1]['mode']];events=[]
for i in trans:events.append({'callback':i,'mode':int(z[i]['mode']),'hp':int(z[i]['hp']),'face':int(ram[i,0x6eb])})
k=['mode','hp','ammo','frags'];changes=[i for i in range(1,len(z))if any(z[i][s]!=z[i-1][s]for s in k)];want=sorted({i for i in range(1,len(z),a.stride)if int(z[i-1]['mode'])in(1,2,3)}|{j for i in changes for j in range(i,i+4)if 1<=j<len(z)and int(z[j-1]['mode'])in(1,2,3)});want=set(want)
proc=subprocess.Popen([a.core,a.rom,a.pad,a.out+'.capture.csv','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);captures={};full={};chosen={min(i+2,len(z)-1)for i in trans}
for i in range(len(z)):
 q=proc.stdout.read(256*240*3);assert len(q)==256*240*3
 if i not in want and i not in chosen:continue
 rgb=np.frombuffer(q,np.uint8).reshape(240,256,3);im=rgb[:24].astype(np.uint32);captures[i]=(im[:,:,0]<<16)|(im[:,:,1]<<8)|im[:,:,2]
 if i in chosen:full[i]=rgb.copy()
assert proc.wait()==0
hist=[collections.Counter()for _ in range(16)];train=sorted(want)[::7];test=[i for i in sorted(want)if i not in set(train)]
for i in train:
 e=expected(z[i-1]);pix=captures[i]
 for k in (0,1,2,3,12,13,14,15):
  v,n=np.unique(pix[e==k],return_counts=True);hist[k].update({int(a):int(b)for a,b in zip(v,n)})
lut=np.array([h.most_common(1)[0][0]if h else 0xffffffff for h in hist],np.uint32);out=[]
for off in [-1,0]:
 rows=[]
 for i in test:
  if int(z[i+off]['mode'])not in(1,2,3):continue
  e=expected(z[i+off]);n=int(np.count_nonzero(lut[e]==captures[i]));rows.append([i,n])
 out.append({'callback_offset':off,'frames':len(rows),'tested_pixels':len(rows)*6144,'matching_pixels':sum(x[1]for x in rows),'exact_frames':sum(x[1]==6144 for x in rows),'first_failures':[x for x in rows if x[1]!=6144][:12]})
report={'training_frames':len(train),'actual_live_face_callbacks':len(active),'face_and_mode_transitions':events,'palette_RGB':[f'{q:06x}'for q in lut],'results':out};print(json.dumps(report,indent=2))
if a.gallery:
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22);im=Image.new('RGB',(1024,120*len(events)),'#11141b');d=ImageDraw.Draw(im)
 for k,event in enumerate(events):
  i=min(event['callback']+2,len(z)-1);d.text((10,120*k+4),f'Actual NES HUD  • callback {i}  • HP {event["hp"]} • face {event["face"]} • mode {event["mode"]}',font=font,fill='white');im.paste(Image.fromarray(full[i][:24]).resize((1024,96),Image.Resampling.NEAREST),(0,120*k+24))
 im.save(a.gallery)
