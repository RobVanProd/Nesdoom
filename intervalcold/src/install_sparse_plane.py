"""Install the small fixed native sparse patch routine in unused E000
space immediately after relocated NMI, preserve all other bytes."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('code');p.add_argument('out');a=p.parse_args();r=bytearray(Path(a.rom).read_bytes());z=Path(a.code).read_bytes();offset=16+127*8192+0x1e60;assert 0<len(z)<=0x160 and r[offset:offset+len(z)]==b'\xff'*len(z)
r[offset:offset+len(z)]=z;O=Path(a.out);O.write_bytes(r);O.with_suffix('.json').write_text(json.dumps(dict(fixed_sparse_patch_CPU='0xfe60',bytes=len(z),SHA256=hashlib.sha256(r).hexdigest(),same_blank_atomic_upload=True),indent=2));print('fixed sparse common plane patch',len(z),'bytes')
