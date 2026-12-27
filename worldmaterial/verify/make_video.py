"""Actual native same-input footage, not source render. Source-selected
near wall/blue computer/pool and the original held-open portal transfer.
Explicit cuts omit travel. Native cadence retained; silent owner-WAD
adaptation, no protected soundtrack."""
import csv,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path('worldmaterial-final/inputs');B=Path('worldmaterial-final/quick-baseline');O=Path('worldmaterial-deliverables');out=O/'Nesdoom-v30-matched-material-motion.mp4'
roms={'V21 original global':'phase-deliverables/Nesdoom-v21-local.nes','V28 local experiment':'adaptivegate-final/adaptive.nes','V30 unified materials':'worldmaterial-final/candidate.nes'}
# Source-selected actual camera probes and one held-open gate full pass.
routes=[('near-wall',[(0,143),(120,360)]),('near-blue',[(710,970)]),('pool',[(3710,3966)]),('slow-offset-open',[(2550,2801)]),('tour',[(2340,2570)])]
W,H=1536,546;rate='600988139/10000000';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',rate,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
count=0;proof=[]
for route,ranges in routes:
 pad=P/(route+'.pad');trace=list(csv.DictReader(open(B/(route+'.csv'))));assert len(trace)==pad.stat().st_size
 M=[subprocess.Popen(['tools/headless-fullram',rom,str(pad),str(O/f'{route}-motion-{k}.csv'),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)for k,rom in enumerate(roms.values())]
 for i in range(len(trace)):
  A=[r.stdout.read(240*256*3)for r in M];assert all(len(x)==240*256*3 for x in A)
  if not any(a<=i<=b for a,b in ranges):continue
  I=Image.new('RGB',(W,H),'#14191f');d=ImageDraw.Draw(I)
  for k,(name,z)in enumerate(zip(roms,A)):
   d.text((512*k+8,6),name+' • actual NES',font=font,fill='white');I.paste(Image.frombytes('RGB',(256,240),z).resize((512,480),Image.Resampling.NEAREST),(512*k,43))
  t=trace[max(0,i-1)]
  text='Cold boot, same controller input on three ROMs in Nestopia'if i<144 else f'{route.replace("-"," ")} • callback {i} • camera X {int(t["x"])/8-800:.1f} Y {-2016-int(t["y"])/8:.1f} • gate {"OPEN"if int(t["doors"])&1 else "CLOSED"}'
  d.text((8,27),text,font=small,fill='#b6c8dd');d.text((8,528),'Actual NTSC 60.10 Hz output • no interpolation • same real controller states • travel cuts disclosed • silent',font=small,fill='#c2c9d2')
  enc.stdin.write(I.tobytes());count+=1
 assert all(q.wait()==0 for q in M);proof.append(dict(route=route,actual_input_callbacks=len(trace),included_callback_ranges=ranges,controller_sha256=hashlib.sha256(pad.read_bytes()).hexdigest()))
enc.stdin.close();assert enc.wait()==0
report=dict(frames=count,native_fps=60.0988139,actual_stock_core='Nestopia',rom_sha256={k:hashlib.sha256(Path(v).read_bytes()).hexdigest()for k,v in roms.items()},video_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),routes=proof,note='Actual read-only emulator pixel output, nearest-neighbor scaling/captions, disclosed travel cuts. Silent; no source rendered background or music.')
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
