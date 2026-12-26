"""Run-encoded geometric map banks, separate shared dictionary PRG
banks and fixed 6502 decoder. Native 1MiB PRG/256KiB CHR unchanged."""
import argparse,json,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('build');a=p.parse_args();O=Path(a.build);G=json.load(open(O/'atlas-map.json'));L=json.load(open(O/'layout.json'));N=G['state_count'];M=G['base_medoid_count'];H,W=L['grid'][1],L['grid'][0];assert H==160 and W==56
gain=np.load(O/'gain.npy');med=np.load(O/'medoid-map.npy');legal=np.load(O/'legal.npy');assert legal.shape==(H,W);np.packbits(legal,axis=1,bitorder='little').tofile(O/'legal-bits.bin')
def pad(b):assert len(b)<=8192,len(b);return b+b'\xff'*(8192-len(b))
def byte(name,v):return f'{name}: .byte '+','.join(str(int(x)&255)for x in v)+'\n'
def ptr(name,v):return byte(name+'Lo',[q&255 for q in v])+byte(name+'Hi',[q>>8 for q in v])
AX=121;MED=125;xp=[];yp=[];gp=[None]*8;rep=[]
for ax,pts in enumerate(G['axis_positions']):
 b=bytearray(512);n=len(pts)
 for j,rr in enumerate(G['axis_runs'][ax]):
  pa=0xa000+len(b);b[j]=pa&255;b[256+j]=pa>>8;b.append(len(rr))
  for r in rr:
   b.extend(bytes([r['min'],r['max'],r['first'],r['last'],[4,12,28].index(r['step']),r['rank']&255,r['rank']>>8]))
 xp.append(0xa000+len(b));b.extend(bytes(q[0]for q in pts));yp.append(0xa000+len(b));b.extend(bytes(q[1]for q in pts))
 for ori in (ax,ax+4):
  gp[ori]=0xa000+len(b);off=G['axis_offsets'][ori][1];b.extend(gain[off:off+n].tobytes())
 (O/f'view{AX+ax}.bin').write_bytes(pad(b));rep.append(dict(axis=ax,run_records=sum(map(len,G['axis_runs'][ax])),anchors=n,bytes=len(b),camX=xp[-1],camY=yp[-1]))
b=bytearray(512);totalruns=0
for y,r in enumerate(med):
 pa=0xa000+len(b);b[y]=pa&255;b[256+y]=pa>>8;i=0
 while i<W:
  j=i+1
  while j<W and r[j]==r[i]:j+=1
  b.extend(bytes([j-1,int(r[i])]));totalruns+=1;i=j
mx=0xa000+len(b);b.extend(bytes(q[0]for q in G['medoids']));my=0xa000+len(b);b.extend(bytes(q[1]for q in G['medoids']));mg=0xa000+len(b);b.extend(gain[:G['base_state_count']].tobytes());(O/f'view{MED}.bin').write_bytes(pad(b))
angle=[round(y*40/256)%40 for y in range(256)];dx=[round(math.cos(round(y/32)*2*math.pi/8))for y in range(256)];dy=[round(math.sin(round(y/32)*2*math.pi/8))for y in range(256)];res=[(y-k*256/40+128)%256-128 for y,k in enumerate(angle)];pan=[round(192*math.tan(t*2*math.pi/256))for t in res]
s='AXIS_BANK='+str(AX)+'\nMEDOID_BANK='+str(MED)+'\nMEDOID_X=$%04x\nMEDOID_Y=$%04x\nMEDOID_GAIN=$%04x\n'%(mx,my,mg)
s+=byte('yawIndex',angle)+byte('moveX',dx)+byte('moveY',dy)+byte('yawPan',pan)
s+=byte('axisForKey',[i//5 if i%5==0 else 255 for i in range(40)])+byte('nonaxisForKey',[G['nonaxis_keys'].index(i)if i in G['nonaxis_keys']else 255 for i in range(40)])
s+=ptr('axisX',xp)+ptr('axisY',yp)+ptr('axisGain',gp)+ptr('axisState',[q[1]for q in G['axis_offsets']])
s+=byte('bitMask',[1<<i for i in range(8)])
s+='legalRowLo: .byte '+','.join(f'<(legalBits+{7*y})'for y in range(H))+'\n'
s+='legalRowHi: .byte '+','.join(f'>(legalBits+{7*y})'for y in range(H))+'\n'
for step in (4,12,28):s+=byte('roundDiv'+str(step),[(x+(step-1)//2)//step for x in range(256)])
(O/'scaled-tables.inc').write_text(s)
# Fixed decoder code; region and dictionary data bank placements.
mem=['HDR:start=$0000,size=$0010,file=%O,fill=yes,fillval=$ff;']+[f'V{i}:start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff;'for i in range(126)]+['FIXED:start=$c000,size=$3fc0,file=%O,fill=yes,fillval=$ff;','BOOTMEM:start=$ffc0,size=$003a,file=%O,fill=yes,fillval=$ff;','VEC:start=$fffa,size=$0006,file=%O,fill=yes,fillval=$ff;','CHRDATA:start=$0000,size=$40000,file=%O,fill=yes,fillval=$ff;']
seg=['HEADER:load=HDR,type=ro;']+[f'VIEW{i}:load=V{i},type=ro;'for i in range(126)]+['CODE:load=FIXED,type=ro;','RODATA:load=FIXED,type=ro;','BOOT:load=BOOTMEM,type=ro;','VECTORS:load=VEC,type=ro;','CHR:load=CHRDATA,type=ro;']
(O/'cart.cfg').write_text('MEMORY {\n'+'\n'.join(mem)+'\n}\nSEGMENTS {\n'+'\n'.join(seg)+'\n}\n')
(O/'banks.inc').write_text(''.join(f'.segment "VIEW{i}"\n.incbin "view{i}.bin"\n'for i in range(126))+'.segment "CHR"\n.incbin "tiles.chr"\n')
print(json.dumps(dict(axis_banks=rep,medoid_map_runs=totalruns,medoid_bank_bytes=len(b),physical_bitset_bytes=H*W//8,state_count=N,index_banks=103,dictionary_banks=18,metadata_banks=5),indent=2))
