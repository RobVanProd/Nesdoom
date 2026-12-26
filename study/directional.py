"""Conservative directional free-span atlas for exact fine-grid DDA.
For each valid origin cell and eight-angle group, any starting 8-bit
DDA phase and integer ray angle in the group must remain in the same
height class and open occupancy for every certified crossing. No pixels.
"""
import json,math,sys,pathlib,collections
p=pathlib.Path(sys.argv[1]);layout=json.loads((p/'layout.json').read_text())
raw=(p/'physics.bin').read_bytes();S=layout['stride'];W=layout['width'];H=layout['height']
angles=[i*2*math.pi/256 for i in range(256)]
slopes=[min(255,round(256*abs(math.sin(a))/(abs(math.cos(a))+abs(math.sin(a))))) for a in angles]
idx=bytearray([255]*len(raw));atlas=bytearray();rows=[];n=0;hist=collections.Counter()
for y in range(H):
 rows.append(n);ordinal=0
 for x in range(W):
  v=raw[y*S+x]
  if 128<=v<192:continue
  idx[y*S+x]=ordinal;ordinal+=1;n+=1
  for g in range(32):
   dx=1 if g<8 or g>=24 else -1;dy=1 if g<16 else -1
   lo=min(slopes[8*g:8*g+8]);hi=max(slopes[8*g:8*g+8])
   k=0
   if v<128:
    for j in range(1,38):
     # For ANY err in [0,255], after j exact carry steps the
     # y count is floor((err+j*sl)/256). Enclose all endpoints.
     amin=(j*lo)//256;amax=(j*hi+255)//256
     if any(not(0<=x+dx*(j-a)<W and 0<=y+dy*a<H) or raw[(y+dy*a)*S+x+dx*(j-a)]!=v for a in range(amin,amax+1)):break
     k=j
   atlas.append(k);hist[k]+=1
assert len(atlas)==32*n and len(atlas)<=8*16384
(p/'atlas.bin').write_bytes(atlas);(p/'atlas-index.bin').write_bytes(idx)
for k in range(8):(p/f'atlas{k}.bin').write_bytes(atlas[k*16384:(k+1)*16384])
with (p/'atlas.inc').open('w') as f:
 f.write('.segment "INDEXBANK"\natlasIndex: .incbin "atlas-index.bin"\n')
 for k in range(8):f.write(f'.segment "ATLAS{k}"\n.incbin "atlas{k}.bin"\n')
 f.write('.segment "RODATA"\natlasRowLo: .byte '+','.join(str(v%256) for v in rows)+'\natlasRowHi: .byte '+','.join(str(v//256) for v in rows)+'\n')
print(json.dumps({'cells':n,'atlas_bytes':len(atlas),'index_bytes':len(idx),'groups':32,'angles_per_group':8,'certificate_histogram':hist,'at_least_four_percent':100*sum(v for k,v in hist.items() if k>=4)/sum(hist.values()),'mean_safe_crossings':sum(k*v for k,v in hist.items())/sum(hist.values())},indent=2))
