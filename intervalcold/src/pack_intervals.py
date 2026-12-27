"""Compile direct native physical material interval records.
Reuse existing shared physical column dictionary, no stored views.
128-angle quadrants reduce duplicate paths; each interval carries
the direct mapped bank and exact pointer, avoiding 16-byte slot decode.
Compiled record uses dependency flags C/U/D/UD and a constant ID high
byte if all physical keys map to same hardware strip group.
"""
import argparse,collections,json,shutil,struct
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('compiled');p.add_argument('base');p.add_argument('out');a=p.parse_args();Q=Path(a.compiled);D=Path(a.base);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
L=json.load(open(D/'layout.json'));banks={};payload=collections.Counter()
# Preserve V36 identical top/bottom column storage and physical math.
top=L['topBank'];bottom=L['bottomBank']
oldbank=set(top+bottom+[15,102,103])
for b in sorted(oldbank):
 banks[b]=np.fromfile(D/f'bank-{b:03}.bin',np.uint8)
assert max(top+bottom)==57
alloc=58;buf=np.full(8192,255,np.uint8);used=0
def allocate(z,kind):
 global alloc,buf,used
 z=np.frombuffer(z,np.uint8)
 if used+len(z)>8192:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
 assert alloc<102 and len(z)<=8192
 ret=alloc,used;buf[used:used+len(z)]=z;used+=len(z);payload[kind]+=len(z);return ret
def flush():
 global alloc,buf,used
 if used:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
f=open(Q/'records.bin','rb');n=struct.unpack('<I',f.read(4))[0];ptr=[]
for i in range(n):
 k=struct.unpack('<H',f.read(2))[0];z=f.read(k);b,o=allocate(z,'direct_material_records');ptr.append((b|128,o&255,0xa0+(o>>8)))
assert f.read()==b''
flush()
V=np.fromfile(Q/'interval-index.bin',np.uint16).reshape(384,2,2,2,128)
path=np.empty((384,2,2,2,3),np.uint8);uniq={};runs=0
for j in range(384):
 for d in range(2):
  for h in range(2):
   for q in range(2):
    z=V[j,d,h,q]
    ends=np.r_[np.flatnonzero(np.diff(z)!=0),127]
    hdr=[8+4*int(np.searchsorted(ends,x))for x in range(0,128,16)]
    rec=bytes(hdr+[byte for e in ends for byte in (int(e),*ptr[int(z[e])])]);assert len(rec)<256
    if rec not in uniq:uniq[rec]=allocate(rec,'direct_quadrant_intervals');runs+=len(ends)
    b,o=uniq[rec];path[j,d,h,q]=[b|128,o&255,0xa0+(o>>8)]
flush()
adir=alloc
for h in (0,1):
 z=np.full(8192,255,np.uint8);rows=path[:,:,h,:,:].reshape(-1,3);assert len(rows)==1536
 for k in range(3):z[1536*k:1536*(k+1)]=rows[:,k]
 banks[alloc]=z;alloc+=1;payload['quadrant_directory']+=4608
assert alloc<102
for b,z in banks.items():(O/f'bank-{b:03}.bin').write_bytes(z.tobytes())
shutil.copyfile(D/'tables.inc',O/'tables.inc')
(O/'config.inc').write_text((D/'config.inc').read_text().replace(f"ADIRBANK={L['adirbank']}",f"ADIRBANK={adir}"))
shutil.copyfile(D/'top-bank.json',O/'top-bank.json')
new=dict(L);new.update(adirbank=adir,allocated_banks=sorted([14]+list(banks)),allocated_bytes=(len(banks)+1)*8192,cold_physical_pose_bank=-1,compiled_quadrant_paths=len(uniq),compiled_quadrant_runs=runs,compiled_native_records=n,compiled_payload_bytes=dict(payload),physical_projection='exact V36 physical U/depth with source interval specialization; no extra pose images',new_direct_native_quadrants=True)
(O/'layout.json').write_text(json.dumps(new,indent=2));print({k:v for k,v in new.items()if k not in ['allocated_banks','topBank','bottomBank','bottomPage']},flush=True)
