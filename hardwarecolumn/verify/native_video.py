"""True stock Nestopia native cadence footage of the bounded V36
physical source segment renderer, including actual missed publications.
Only labels and nearest-neighbor scaling; no interpolation, audio, or
precomputed source view imagery. Travel cuts are documented."""
import argparse,csv,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('pad');p.add_argument('trace');p.add_argument('out');p.add_argument('--label',default='V36 HARDWARE DIRECT');p.add_argument('--filename',default='Nesdoom-v36-hardware-direct-native.mp4');a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);r=list(csv.DictReader(open(a.trace)));N=len(r);assert N==Path(a.pad).stat().st_size
active=[i for i,v in enumerate(r)if v['mode']=='1'];door=next(i for i in active if r[i]['doors']!='0');cross=next(i for i in active if int(r[i]['x'])/8-800>=1568 and i>door);openTurn=next(i for i in active if int(r[i]['x'])/8-800>=1590 and i>cross and int(r[i]['yaw'])>=45);ret=next(i for i in active if int(r[i]['x'])/8-800<=1536 and i>openTurn)
# Actual source gate/door events; each range contiguous native frames.
ranges=[(0,min(N-1,175)),(max(120,door-55),min(N-1,door+155)),(max(120,cross-90),min(N-1,cross+90)),(max(120,openTurn-70),min(N-1,openTurn+100)),(max(120,ret-80),min(N-1,ret+100))]
merged=[]
for lo,hi in sorted(ranges):
 if merged and lo<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
 else:merged.append((lo,hi))
W,H=768,786;out=O/a.filename
enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','600988139/10000000','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
q=subprocess.Popen(['tools/headless-fullram',a.rom,a.pad,str(O/'video-recapture.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);count=0
for i,v in enumerate(r):
 b=q.stdout.read(256*240*3);assert len(b)==256*240*3
 if not any(lo<=i<=hi for lo,hi in merged):continue
 I=Image.new('RGB',(W,H),'#111820');d=ImageDraw.Draw(I);d.text((9,4),a.label+' • LIVE MMC5 SOURCE COLUMNS • bounded first gate',font=font,fill='white');I.paste(Image.frombytes('RGB',(256,240),b).resize((768,720),Image.Resampling.NEAREST),(0,31))
 n0=max(0,i-60);updates=int(v['pub'])-int(r[n0]['pub']);x=int(v['x'])/8-800;y=-2016-int(v['y'])/8
 d.text((8,752),f'Native callback {i} | simulation {v["sim"]} | published {v["pub"]} | door {v["doors"]} | updates in last 60 callbacks {updates}',font=small,fill='white')
 d.text((8,771),f'Actual 60.10Hz NES refresh • slower scene updates • NOT QUALIFIED • travel cuts • silent • ({x:.1f}, {y:.1f})',font=small,fill='#cad7e4')
 enc.stdin.write(I.tobytes());count+=1
enc.stdin.close();assert enc.wait()==0 and q.wait()==0
chk=list(csv.DictReader(open(O/'video-recapture.csv')));assert len(chk)==len(r) and all(a['full_hash']==b['full_hash']and a['ram_hash']==b['ram_hash']for a,b in zip(chk,r))
report=dict(actual_frames=count,native_refresh_hz=60.0988139,stock_core='Nestopia',included_actual_callback_ranges=merged,actual_controller_callbacks=N,actual_door_open_callback=door,actual_gate_cross_callback=cross,actual_open_turn_callback=openTurn,actual_return_callback=ret,ROM_sha256=hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),pad_sha256=hashlib.sha256(Path(a.pad).read_bytes()).hexdigest(),video_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),actual_raster_trace_exact_recapture=True,note='Genuine native frames at real native refresh; scene update misses retained. No sped-up gameplay, source-rendered imagery, or audio.')
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
