"""Exact appearance, local 256-entry visibility palettes, direct 256-angle rows.
All precomputed values are geometry-conditioned tile spans. No animation frames.
Enemy visibility and use/collision remain live; no stored enemy or player motion.
"""
import pathlib,sys,json,struct
p=pathlib.Path(sys.argv[1]);lay=json.loads((p/'layout.json').read_text());S=lay['stride'];H=lay['height']
ptr=list(map(int,(p/'profile-ptr.txt').read_text().split()));rle=(p/'profile-rle.bin').read_bytes()
profs=[tuple(map(int,r.split())) for r in (p/'profiles.txt').read_text().splitlines()]
states=[list(map(int,r.split())) for r in (p/'states.txt').read_text().splitlines()]
appear={};cols=[];meta=[];pm=[]
for key,mat,depth,t,b,door in profs:
 k=(key,mat,t,b)
 if k not in appear:
  appear[k]=len(cols);top=key>>4;bot=(key&15)+1;tiles=[];m=mat
  for row in range(16):
   if row<top:shape=0
   elif row>=bot:shape=1
   elif bot<=top:shape=0
   else:shape=2+min(5,(6*(2*(row-top)+1))//(2*(bot-top)))
   tile=64+mat*8+shape
   if t<=row<b:tile=90
   tiles.append(tile)
  for row in (13,14,15):
   if row>=bot and not(t<=row<b):m|=1<<(row-10)
  cols.append(tiles);meta.append(m)
 pm.append(appear[k])
# Map state IDs to exact appearance-only state (door profile order retained).
smap={};stm=[];statevec=[]
for v in states:
 q=(pm[v[0]],)+tuple(x for i in range(1,len(v),2) for x in (v[i],pm[v[i+1]]))
 if q not in smap:smap[q]=len(statevec);statevec.append(q)
 stm.append(smap[q])
# Direct state IDs are appearance IDs; dynamic states get sparse bank pointer IDs.
single=bytearray();multi=[];encode={}
for i,v in enumerate(statevec):
 if len(v)==1:encode[i]=v[0]
 elif len(v)==3:
  # Eight-byte directly indexed fast path for the overwhelmingly common one-door case.
  n=len(single)//8;d=v[1]
  encode[i]=0x8000|n
  single.extend([1<<d,d,v[0]&255,v[0]>>8,v[2]&255,v[2]>>8,0,0])
 else:
  encode[i]=0xc000|len(multi);multi.append(v)
assert len(single)<=16384
m=bytearray(2048)
for i,v in enumerate(multi):
 payload=bytearray(struct.pack('<HB',v[0],(len(v)-1)//2))
 for j in range(1,len(v),2):payload.extend([1<<v[j],v[j+1]&255,v[j+1]>>8])
 addr=0x8000+len(m);m[i]=addr&255;m[i+1024]=addr>>8;m+=payload
assert len(m)<=8192,len(m)
db=[single[:8192],single[8192:],m]
dm=multi
rows=[];cellidx=[]
for index,off in enumerate(ptr):
 if off<0:continue
 row=[];st=0
 while True:
  e=rle[off];i=rle[off+1]+256*rle[off+2];off+=3
  row.extend([stm[i]]*(e-st+1));st=e+1
  if e==255:break
 assert len(row)==256;rows.append(row);cellidx.append(index)
# Palette assignment minimizes shared vocabulary, not world geometry/meaning.
groups=[];members=[];assignment={}
for i,row in sorted(enumerate(rows),key=lambda q:-len(set(q[1]))):
 u=set(row);best=-1;score=257
 for j,v in enumerate(groups):
  n=len(u-v)
  if n>=score or len(v)+n>256:continue
  score=n;best=j
  if n==0:break
 if best<0:best=len(groups);groups.append(set(u));members.append([])
 groups[best].update(u);members[best].append(i);assignment[i]=best
assert len(groups)<=96,len(groups)
pal=bytearray();maps=[]
for g in groups:
 ordered=sorted(g);maps.append({n:i for i,n in enumerate(ordered)})
 q=[encode[n] for n in ordered]+[0]*(256-len(ordered))
 pal.extend([v&255 for v in q]);pal.extend([v>>8 for v in q])
direct=bytearray()
for i,row in enumerate(rows):direct.extend(maps[assignment[i]][j] for j in row)
assert len(direct)<=100*8192
# Dense local ordinal by row, exact global compact ordinal prefix.
idx=bytearray([255]*len(ptr));rowstarts=[];n=0
for y in range(H):
 rowstarts.append(n);ordinal=0
 for x in range(S):
  q=y*S+x
  if ptr[q]>=0:idx[q]=ordinal;ordinal+=1;n+=1
(p/'region-index.bin').write_bytes(idx);(p/'region-group.bin').write_bytes(bytes(assignment[i] for i in range(len(rows))))
for i in range(100):(p/f'row{i}.bin').write_bytes(direct[i*8192:(i+1)*8192] or b'\xff')
for i in range(6):(p/f'pal{i}.bin').write_bytes(pal[i*8192:(i+1)*8192] or b'\xff')
colors=bytearray()
for page in range(6):
 for row in range(16):
  for i in range(256):
   j=page*256+i;colors.append(cols[j][row] if j<len(cols) else 0)
for i in range(3):(p/f'appearance{i}.bin').write_bytes(colors[i*8192:(i+1)*8192])
assert len(db)<=3,len(db)
for i in range(3):(p/f'dynamic{i}.bin').write_bytes(db[i] if i<len(db) else b'\xff')
with (p/'region.inc').open('w') as f:
 f.write('.segment "INDEXBANK"\nspanIndex: .incbin "region-index.bin"\n.segment "PTRBANK"\nregionGroup: .incbin "region-group.bin"\n.align 256\nlosVisible: .incbin "los-visible.bin"\n')
 f.write(f'LOSHI=losVisible+{((len(rows)+255)//256)*256}\n')
 for i in range(100):f.write(f'.segment "ROW{i}"\n.incbin "row{i}.bin"\n')
 for i in range(6):f.write(f'.segment "PAL{i}"\n.incbin "pal{i}.bin"\n')
 for i in range(3):f.write(f'.segment "APPEAR{i}"\n.incbin "appearance{i}.bin"\n.segment "DYN{i}"\n.incbin "dynamic{i}.bin"\n')
 f.write('.segment "RODATA"\n.align 256\nappearanceMeta:\n')
 for i in range(0,len(meta),16):f.write('.byte '+','.join(map(str,meta[i:i+16]))+'\n')
 raw=(p/'physics.bin').read_bytes()
 f.write('doorCX: .byte '+','.join(str(round(sum(i%S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('doorCY: .byte '+','.join(str(round(sum(i//S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('atlasRowLo: .byte '+','.join(str(v%256) for v in rowstarts)+'\natlasRowHi: .byte '+','.join(str(v//256) for v in rowstarts)+'\n')
print(json.dumps({'cells':len(rows),'directions_per_cell':256,'local_palettes':len(groups),'appearance_columns':len(cols),'state_count':len(statevec),'row_bytes':len(direct),'palette_bytes':len(pal),'dynamic_sets':len(dm)+len(single)//8,'single_gate_records':len(single)//8,'multi_gate_records':len(dm),'dynamic_banks8k':len(db),'dynamic_bytes':sum(map(len,db)),'appearance_bytes':len(cols)*16},indent=2))
