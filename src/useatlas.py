"""A compact independent interaction query, preserving the previous validated
collision-grid gate ray and reach rules. Drawn source-linedef span changes
must not silently change the ability to operate a source door."""
import sys,struct,collections,json
from pathlib import Path
src,d=map(Path,sys.argv[1:3]);ptr=list(map(int,(src/'profile-ptr.txt').read_text().split()));state=[list(map(int,l.split())) for l in (src/'states.txt').read_text().splitlines()];rle=(src/'profile-rle.bin').read_bytes()
raw=(d/'physics.bin').read_bytes();stride=json.loads((d/'layout.json').read_text())['stride']
centers=[(round(sum(i%stride for i,v in enumerate(raw) if v==192+k)/raw.count(192+k)),round(sum(i//stride for i,v in enumerate(raw) if v==192+k)/raw.count(192+k))) for k in range(4)]
# One byte per reachable source cell. Allow a one-cell movement before B;
# the actual current position is still checked using the old <6 reach.
seqids={():0};seqs=[()];rows=[((255,0),)];rowids={rows[0]:0};data=[]
for i,o in enumerate(ptr):
 if o<0:continue
 if not any(abs(i%stride-x)<7 and abs(i//stride-y)<7 for x,y in centers):data.append(0);continue
 q=[]
 while True:
  e=rle[o];sid=int.from_bytes(rle[o+1:o+4],'little');o+=4;seq=tuple(state[sid][1::2])
  if seq not in seqids:seqids[seq]=len(seqs);seqs.append(seq)
  z=seqids[seq]
  if q and q[-1][1]==z:q[-1]=(e,z)
  else:q.append((e,z))
  if e==255:break
 q=tuple(q)
 if q not in rowids:rowids[q]=len(rows);rows.append(q)
 data.append(rowids[q])
assert len(rows)<=256,len(rows)
out=bytearray(data);out.extend(b'\0'*((-len(out))%256));lo=len(out);out.extend(bytes(512))
for j,r in enumerate(rows):
 pos=len(out);out[lo+j]=pos&255;out[lo+256+j]=0x80+(pos>>8)
 for end,k in r:out.extend((end,k))
assert len(out)<=8192,len(out)
(d/'use-atlas.bin').write_bytes(out)
enc=[sum((g+1)<<(4*i) for i,g in enumerate(s)) for s in seqs]
(d/'use.inc').write_text(f'USEPTR={lo}\nuseSequenceLo: .byte '+','.join(str(v&255) for v in enc)+'\nuseSequenceHi: .byte '+','.join(str(v>>8) for v in enc)+'\n')
print(json.dumps({'rows':len(rows),'sequences':len(seqs),'bytes':len(out),'query_max_runs':max(map(len,rows)),'domain_cells':len(data)},indent=2))
