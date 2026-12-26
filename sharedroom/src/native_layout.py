"""Native bank layout: 120 spatial block index/pattern dictionaries,
four exact-depth lookup banks, one refined medoid lookup/gain bank,
one bank of ordinary 6502 code at $a000. No host draw or accelerator."""
import argparse,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('build');a=p.parse_args();B=Path(a.base);O=Path(a.build)
G=json.load(open(O/'atlas-map.json'));S=G['states'];N=len(S);M=G['base_medoid_count'];extra=G['axis_offsets'];rank=np.load(O/'axis-map.npy');med=np.load(O/'medoid-map.npy');gain=np.load(O/'gain.npy');assert N<=6144
# Native existing collision/angle/PPU pan tables from V23 unchanged.
(O/'tables.inc').write_bytes((B/'tables.inc').read_bytes())
(O/'pose-map.bin').write_bytes((B/'pose-map.bin').read_bytes())
(O/'layout.json').write_bytes((B/'layout.json').read_bytes())
(O/'source-depth-stats.npy').write_bytes((B/'source-depth-stats.npy').read_bytes())
AX0=120;MED=124;DEC=125
def pad(b):assert len(b)<=8192,len(b);return b+b'\xff'*(8192-len(b))
axoff=[];yptr=[];gptr=[None]*8
for axis,pts in enumerate(G['axis_positions']):
 n=len(pts);arr=rank[axis].reshape(-1);b=bytearray((arr&255).astype(np.uint8).tobytes());b.extend((arr>>8).astype(np.uint8).tobytes());assert len(b)==5376
 b.extend(bytes(q[0]for q in pts));yptr.append(0xa000+len(b));b.extend(bytes(q[1]for q in pts))
 for ori in (axis,axis+4):
  gptr[ori]=0xa000+len(b);off=extra[ori][1];assert extra[ori][2]==n;b.extend(gain[off:off+n].tobytes())
 (O/f'view{AX0+axis}.bin').write_bytes(pad(b));axoff.append(dict(axis=axis,count=n,bytes=len(b),cam_x=0xb500,cam_y=yptr[-1],gain_fwd=gptr[axis],gain_reverse=gptr[axis+4]))
b=bytearray(med.reshape(-1).tobytes());assert len(b)==2688
mx=0xa000+len(b);b.extend(bytes(q[0]for q in G['medoids']));my=0xa000+len(b);b.extend(bytes(q[1]for q in G['medoids']));mg=0xa000+len(b);b.extend(gain[:G['base_state_count']].tobytes());(O/f'view{MED}.bin').write_bytes(pad(b))
def byte(name,v):return f'{name}: .byte '+','.join(str(int(x)&255)for x in v)+'\n'
def ptr(name,v):return byte(name+'Lo',[q&255 for q in v])+byte(name+'Hi',[q>>8 for q in v])
s='AXIS_BANK='+str(AX0)+'\nMEDOID_BANK='+str(MED)+'\nDECODER_BANK='+str(DEC)+'\nMEDOID_X=$%04x\nMEDOID_Y=$%04x\nMEDOID_GAIN=$%04x\n'%(mx,my,mg)
s+=byte('axisForKey',[i//5 if i%5==0 else 255 for i in range(40)])
s+=byte('nonaxisForKey',[G['nonaxis_keys'].index(i) if i in G['nonaxis_keys']else 255 for i in range(40)])
s+=ptr('geometryRow',[0xa000+56*y for y in range(48)])
s+=ptr('axisY',yptr)+ptr('axisGain',gptr)+ptr('axisState',[q[1]for q in extra])
(O/'shared-tables.inc').write_text(s)
# Native program linked to $a000 for decoder bank; data bank labels
# are only used for binary image placement.
s=(B/'cart.cfg').read_text().replace('V125:start=$8000','V125:start=$a000')
(O/'cart.cfg').write_text(s)
s=''.join(f'.segment "VIEW{i}"\n.incbin "view{i}.bin"\n'for i in range(125))
s+='.segment "VIEW125"\n.include "decoder.inc"\n.segment "CHR"\n.incbin "tiles.chr"\n'
(O/'banks.inc').write_text(s)
print(json.dumps(dict(axis_map_banks=axoff,medoid_map_bytes=len(b),medoid_x=mx,medoid_y=my,medoid_gain=mg,decoder_bank=DEC,region_bank_count=120,state_count=N,selector_table_limit=6144),indent=2))
