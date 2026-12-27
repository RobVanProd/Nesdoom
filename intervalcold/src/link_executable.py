"""Link generated native ROM microprogram calls to assembled low-bank
symbols. Relocations are ordinary 6502 JSR operands."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('data');p.add_argument('labels');a=p.parse_args();D=Path(a.data)
lab={}
for line in Path(a.labels).read_text().splitlines():
 k,v,n=line.split();lab[n.strip('.')]=int(v,16)
fix=json.load(open(D/'microprogram-relocations.json'));banks={}
for b,o,l in fix:
 if b not in banks:banks[b]=bytearray((D/f'bank-{b:03}.bin').read_bytes())
 a0=banks[b];assert a0[o-1]==0x20 and a0[o:o+2]==b'\0\0';v=lab[l];assert 0x8000<=v<0xa000;a0[o:o+2]=v.to_bytes(2,'little')
for b,z in banks.items():(D/f'bank-{b:03}.bin').write_bytes(z)
print(len(fix),'native JSR operands linked',len(banks),'ROM banks')
