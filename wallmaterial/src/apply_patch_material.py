"""Native existing phase-record art-only retarget. Exact prior geometry
parent is preserved, no new resolver calls or new phase records."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('selection');p.add_argument('output');p.add_argument('--report',required=True);a=p.parse_args();S=Path(a.selection);q=json.load(open(S/'patch-material-selection.json'));d=np.load(S/'selection.npz');parent=d['parent'];r=Path(a.input).read_bytes();z=bytearray(r);ofs=set()
for t in q['phase_output_retargets']:
 l,h=t['physical_offsets'];old=t['prior'];new=t['new_profile'];assert r[l]+256*(r[h]&31)==old and parent[new]==old;assert l not in ofs and h not in ofs;ofs.update([l,h]);z[l]=new&255;z[h]=new>>8
Path(a.output).write_bytes(z);report=dict(ROM_sha256=hashlib.sha256(z).hexdigest(),input_sha256=hashlib.sha256(r).hexdigest(),changed_existing_phase_outputs=len(q['phase_output_retargets']),prior_exact_geometry_parent_verified=True,physical_changed_bytes=int(np.count_nonzero(np.frombuffer(r,np.uint8)!=np.frombuffer(z,np.uint8))),all_other_PRG_and_CHR_bytes_exact=True)
Path(a.report).write_text(json.dumps(report,indent=2));print(report)
