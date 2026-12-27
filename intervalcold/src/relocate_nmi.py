"""Make MMC5 PRG window $C000 independently usable by the renderer.
Relocate the actual existing byte-exact NMI/IRQ/PPU-commit routine to
unused fixed $E000-bank space, changing only its two internal absolute
targets and NMI/IRQ vectors. No extra NMI work or mid-render writes.
All normal game code and original routines remain. Renderer must
restore bank126 ($FE) before returning to gameplay at $C000.
"""
import argparse,struct,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('out');a=p.parse_args();R=bytearray(Path(a.rom).read_bytes());out=Path(a.out);out.parent.mkdir(exist_ok=True,parents=True)
def off(addr):return 16+126*8192+addr-0xc000
oldStart=0xc163;oldIRQ=0xc188;oldEnd=0xc1c1;dest=0xfe00
assert struct.unpack_from('<HHH',R,16+1048576-6)==(oldStart,0xffc0,oldIRQ)
z=bytearray(R[off(oldStart):off(oldEnd)]);assert z[:11]==bytes.fromhex('488a489848e600d002e648')
# Identify exact existing internal JMP and JSR in the audited machine code.
rel=[]
for a0 in (0xc180,0xc183):pass
for i in range(len(z)-2):
 if z[i] in (0x20,0x4c):
  target=z[i+1]+256*z[i+2]
  if oldStart<=target<oldEnd:
   new=dest+target-oldStart;z[i+1:i+3]=new.to_bytes(2,'little');rel.append([i,hex(target),hex(new)])
assert len(rel)==2,rel
assert R[off(dest):off(dest)+len(z)]==b'\xff'*len(z)
R[off(dest):off(dest)+len(z)]=z
struct.pack_into('<HHH',R,16+1048576-6,dest,0xffc0,dest+oldIRQ-oldStart)
out.write_bytes(R)
report=dict(original_nmi=hex(oldStart),original_irq=hex(oldIRQ),relocated_nmi=hex(dest),relocated_irq=hex(dest+oldIRQ-oldStart),routine_bytes=len(z),internal_target_relocations=rel,original_SHA256=hashlib.sha256(Path(a.rom).read_bytes()).hexdigest(),ROM_SHA256=hashlib.sha256(R).hexdigest(),unchanged_original_handler=True,no_extra_NMI_work=True,renderer_C000_restore_required=True)
out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
