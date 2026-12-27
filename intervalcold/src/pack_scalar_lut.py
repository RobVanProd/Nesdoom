"""Exact factorized scalar source U transfer table (not a pose cache).
For signed Q8 tangent, round(n*tan/256) modulo 256 =
round((n&255)*tan/256) + (n>>8)*tan modulo 256.
Use independent passive MMC5 C000 PRG window for 64KiB low term
and 6 high-term pages in native code. No other state-dependent data.
"""
import argparse,shutil,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('study');p.add_argument('out');a=p.parse_args();D=Path(a.base);O=Path(a.out);shutil.copytree(D,O,ignore=shutil.ignore_patterns('renderer.*','*.o','*.lst','*.map'))
L=json.load(open(O/'layout.json'));T=np.load(Path(a.study)/'math-tables.npz')['tan'].astype(np.int32)
base=93;assert not set(range(base,base+8))&set(L['allocated_banks'])
q=((np.arange(256,dtype=np.int32)[:,None]*T[None,:]+128)>>8).astype(np.uint8)
h=(np.arange(6,dtype=np.int32)[:,None]*T[None,:]).astype(np.uint8)
# Exhaustive supported actual signed scalar products, independently
# compare native low/high table composition to exact integer formula.
nz=np.arange(1536,dtype=np.int32);actual=(q[nz&255].astype(np.int32)+h[nz>>8])&255
expect=((nz[:,None]*T[None,:]+128)>>8)&255;assert np.array_equal(actual,expect)
for i in range(8):(O/f'bank-{base+i:03}.bin').write_bytes(q[i*32:(i+1)*32].tobytes())
def asm(n,z):return n+':\n'+''.join(' .byte '+','.join(f'${int(x)&255:02x}' for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
# Use literal formatting of bytes, not generated code or game data.
with (O/'tables.inc').open('a')as f:
 f.write(' .align 256,$ff\n'+asm('highProduct',h.ravel()))
with (O/'config.inc').open('a')as f:f.write(f'LUTBASE={base}\n')
L['allocated_banks']=sorted(L['allocated_banks']+list(range(base,base+8)));L['allocated_bytes']+=65536;L['scalar_transfer_low_bytes']=65536;L['scalar_transfer_high_bytes']=1536;L['scalar_exact_products']=int(actual.size);L['independent_C000_window']=True
(O/'layout.json').write_text(json.dumps(L,indent=2));print('scalar products',actual.size,'all exact','bytes',L['allocated_bytes'])
