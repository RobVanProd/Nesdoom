import sys,math,json
from pathlib import Path
B=Path(sys.argv[1]);G=json.load(open(B/'layout.json'));assert G['grid']==[56,48] and G['headings']==56 and len(G['positions'])==30
# Native 56 heading bins, exactly four banks per position.
angle=[round(y*56/256)%56 for y in range(256)]
dx=[round(math.cos(round(y/32)*2*math.pi/8)) for y in range(256)]
dy=[round(math.sin(round(y/32)*2*math.pi/8)) for y in range(256)]
def byte(name,v):return f'{name}: .byte '+','.join(str(x&255)for x in v)+'\n'
s=byte('yawBank',[x//14 for x in angle])+byte('yawSlot',[x%14 for x in angle])+byte('yawIndex',angle)+byte('moveX',dx)+byte('moveY',dy)
s+='poseRowLo: .byte '+','.join(f'<(poseMap+{y*56})'for y in range(48))+'\n'
s+='poseRowHi: .byte '+','.join(f'>(poseMap+{y*56})'for y in range(48))+'\n'
(B/'tables.inc').write_text(s)
s=''
for i in range(126):s+=f'.segment "VIEW{i}"\n.incbin "view{i}.bin"\n'
s+='.segment "CHR"\n.incbin "tiles.chr"\n'
(B/'banks.inc').write_text(s)
mem=['HDR:start=$0000,size=$0010,file=%O,fill=yes,fillval=$ff;']
mem += [f'V{i}:start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff;'for i in range(126)]
mem += ['FIXED:start=$c000,size=$3fc0,file=%O,fill=yes,fillval=$ff;','BOOTMEM:start=$ffc0,size=$003a,file=%O,fill=yes,fillval=$ff;','VEC:start=$fffa,size=$0006,file=%O,fill=yes,fillval=$ff;','CHRDATA:start=$0000,size=$40000,file=%O,fill=yes,fillval=$ff;']
seg=['HEADER:load=HDR,type=ro;']+[f'VIEW{i}:load=V{i},type=ro;'for i in range(126)]+['CODE:load=FIXED,type=ro;','RODATA:load=FIXED,type=ro;','BOOT:load=BOOTMEM,type=ro;','VECTORS:load=VEC,type=ro;','CHR:load=CHRDATA,type=ro;']
(B/'cart.cfg').write_text('MEMORY {\n'+'\n'.join(mem)+'\n}\nSEGMENTS {\n'+'\n'.join(seg)+'\n}\n')
