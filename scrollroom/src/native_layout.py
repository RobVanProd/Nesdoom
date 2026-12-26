import sys,math,json
from pathlib import Path
B=Path(sys.argv[1]);G=json.load(open(B/'layout.json'));assert G['grid']==[56,48] and G['headings']==40 and len(G['positions'])==36
import numpy as np
heading=G['headings'];angle=[round(y*heading/256)%heading for y in range(256)]
dx=[round(math.cos(round(y/32)*2*math.pi/8)) for y in range(256)]
dy=[round(math.sin(round(y/32)*2*math.pi/8)) for y in range(256)]
residual=[(y-k*256/heading+128)%256-128 for y,k in enumerate(angle)]
scroll=[round(192*math.tan(z*2*math.pi/256))for z in residual];assert max(abs(z)for z in scroll)<=15
def byte(name,v):return f'{name}: .byte '+','.join(str(int(x)&255)for x in v)+'\n'
s=byte('yawBank',[x//14 for x in angle])+byte('yawSlot',[x%14 for x in angle])+byte('yawIndex',angle)+byte('moveX',dx)+byte('moveY',dy)+byte('yawPan',scroll)
s+=byte('poseBank',[i*heading//14 for i in range(len(G['positions']))])+byte('poseSlot',[i*heading%14 for i in range(len(G['positions']))])
s+=byte('poseCenterX',[(p[0]-G['source_bounds'][0])//G['step']for p in G['positions']])
s+=byte('poseCenterY',[(G['source_bounds'][1]-p[1])//G['step']for p in G['positions']])
depth=np.load(B/'source-depth-stats.npy')
gain=np.where((depth[:,1]>=80)&(depth[:,0]>0)&(depth[:,2]<=1.8*depth[:,0])&(depth[:,3]>=.35),np.round(384/np.maximum(1,depth[:,1])),0).clip(0,5).astype(np.uint8)
s+=byte('panGain',gain)
s+='gainLo: .byte '+','.join(f'<(panGain+{i*heading})'for i in range(len(G['positions'])))+'\n'
s+='gainHi: .byte '+','.join(f'>(panGain+{i*heading})'for i in range(len(G['positions'])))+'\n'
s+='poseRowLo: .byte '+','.join(f'<(poseMap+{y*56})'for y in range(48))+'\n'
s+='poseRowHi: .byte '+','.join(f'>(poseMap+{y*56})'for y in range(48))+'\n'
(B/'tables.inc').write_text(s)
(B/'pan-geometry.json').write_text(json.dumps(dict(headings=heading,yaw_pan_max=max(abs(z)for z in scroll),visible_center_width=224,source_depth_gain_enabled_views=int((gain>0).sum()),source_depth_gain_histogram=np.bincount(gain,minlength=6).tolist(),note='Pan shift from actual angular residual. Optional lateral correction uses wall depth median only where depth coherent (p75/p25<=1.8, wall coverage>=35%, median>=80u), never claim exact parallax.'),indent=2))
s=''
for i in range(126):s+=f'.segment "VIEW{i}"\n.incbin "view{i}.bin"\n'
s+='.segment "CHR"\n.incbin "tiles.chr"\n'
(B/'banks.inc').write_text(s)
mem=['HDR:start=$0000,size=$0010,file=%O,fill=yes,fillval=$ff;']
mem += [f'V{i}:start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff;'for i in range(126)]
mem += ['FIXED:start=$c000,size=$3fc0,file=%O,fill=yes,fillval=$ff;','BOOTMEM:start=$ffc0,size=$003a,file=%O,fill=yes,fillval=$ff;','VEC:start=$fffa,size=$0006,file=%O,fill=yes,fillval=$ff;','CHRDATA:start=$0000,size=$40000,file=%O,fill=yes,fillval=$ff;']
seg=['HEADER:load=HDR,type=ro;']+[f'VIEW{i}:load=V{i},type=ro;'for i in range(126)]+['CODE:load=FIXED,type=ro;','RODATA:load=FIXED,type=ro;','BOOT:load=BOOTMEM,type=ro;','VECTORS:load=VEC,type=ro;','CHR:load=CHRDATA,type=ro;']
(B/'cart.cfg').write_text('MEMORY {\n'+'\n'.join(mem)+'\n}\nSEGMENTS {\n'+'\n'.join(seg)+'\n}\n')
