"""Exact appearance, local 256-entry visibility palettes, direct 256-angle rows.
All precomputed values are geometry-conditioned tile spans. No animation frames.
Enemy visibility and use/collision remain live; no stored enemy or player motion.
"""
import pathlib,sys,json,struct
p=pathlib.Path(sys.argv[1]);lay=json.loads((p/'layout.json').read_text());S=lay['stride'];H=lay['height']
ptr=list(map(int,(p/'profile-ptr.txt').read_text().split()));rle=(p/'profile-rle.bin').read_bytes()
profs=[tuple(map(int,r.split())) for r in (p/'profiles.txt').read_text().splitlines()]
states=[list(map(int,r.split())) for r in (p/'states.txt').read_text().splitlines()]
# Spend the limited strip dictionary on frequent meaningful lintels.
# Each nonselected variant falls back to the already clipped far wall.
import collections
pfreq=collections.Counter();profileWeights=collections.Counter();riseFreq=collections.Counter()
for off in ptr:
 if off<0:continue
 start=0
 while True:
  end=rle[off];sid=rle[off+1]+256*rle[off+2];off+=3
  w=end-start+1;start=end+1
  state=states[sid]
  for j in [0]+list(range(2,len(state),2)):
   g=profs[state[j]]
   profileWeights[state[j]]+=w
   if len(g)==11:
    key,mat,depth,t,b,door,u,v,pair,mask,cp=g
    if u<v:pfreq[(key,mat,t,b,u,v)]+=w*(v-u)
    old=((1<<b)-(1<<t))
    changes=(mask^old).bit_count()
    if mask and changes>=2:
     # Global source-direction weighted visible row correction, not
     # selected from a desired controller movie.
     riseFreq[(key,mat,t,b,mask)]+=w*changes*changes
  if end==255:break
upperBudget=int(__import__('os').environ.get('UPPER_BUDGET','200'))
selectedUpper={k for k,w in pfreq.most_common(upperBudget)}
riserBudget=int(__import__('os').environ.get('RISER_BUDGET','128'))
selectedRisers={k for k,w in riseFreq.most_common(riserBudget)}
chosenPairs=[]
appear={};colhash={};cols=[];meta=[];pm=[]
for key,mat,depth,t,b,door,u,v,pair,mask,cp in profs:
 if (key,mat,t,b,mask) in selectedRisers:pair=cp
 else:mask=0
 chosenPairs.append(pair)
 if (key,mat,t,b,u,v) not in selectedUpper:u=v=16
 k=(key,mat,t,b,u,v,mask)
 if k not in appear:
  top=key>>4;bot=(key&15)+1;tiles=[];m=mat
  for row in range(16):
   if row<top:shape=0
   elif row>=bot:shape=1
   elif bot<=top:shape=0
   else:shape=2+min(5,(6*(2*(row-top)+1))//(2*(bot-top)))
   tile=(128+min(7,max(0,7-row)) if shape==0 else
         136+min(7,max(0,row-8)) if shape==1 else 64+mat*8+shape)
   if ((mask>>row)&1 if mask else t<=row<b):tile=144+mat
   if u<=row<v:tile=152+mat
   tiles.append(tile)
  for row in (13,14,15):
   if row>=bot and not((mask>>row)&1 if mask else t<=row<b) and not(u<=row<v):m|=1<<(row-10)
  q=(tuple(tiles),m)
  if q not in colhash:
   colhash[q]=len(cols);cols.append(tiles);meta.append(m)
  appear[k]=colhash[q]
 pm.append(appear[k])
# One role for each representative 16px vertical quadrant. The first
# quadrant includes the HUD; the final one includes the lower border.
def role(tiles,r):
 if r<0:return 3
 tile=tiles[min(15,r)]
 if 128<=tile<136:return 3
 if 136<=tile<144:return 1 if r<13 else 2
 return 0
roles=[];rolemap={};appearanceRoles=[]
for tiles in cols:
 q=tuple(role(tiles,2*j) if j else 3 for j in range(10))
 q=tuple(q[2*j]+4*q[2*j+1] for j in range(5))
 if q not in rolemap:rolemap[q]=len(roles);roles.append(q)
 appearanceRoles.append(rolemap[q])
assert len(roles)<=256,len(roles)
normalized=[]
for i,g in enumerate(profs):
 code=chosenPairs[i];far,near=divmod(code,3);r=roles[appearanceRoles[pm[i]]]
 rr=[q for z in r for q in (z&3,z>>2)]
 if 1 not in rr:far=0
 if 2 not in rr:near=0
 normalized.append(far*3+near)
pairs=collections.Counter()
for i,weight in profileWeights.items():pairs[normalized[i]]+=weight
pairCodes=[0]+[k for k,n in pairs.most_common() if k!=0][:7]
pairCodes += [0]*(8-len(pairCodes))
def compressPair(raw):
 if raw in pairCodes:return pairCodes.index(raw)
 a,b=divmod(raw,3)
 return min(range(8),key=lambda i:(a!=pairCodes[i]//3)+(b!=pairCodes[i]%3))
for i in range(len(pm)):pm[i]|=compressPair(normalized[i])<<11
# Frequency-ranked all-phase-certified near-wall patches. A patch is a
# dynamic choice of exact existing appearance at the actual normal fraction.
import collections
patchmap=struct.unpack('<'+'H'*((p/'patchmap.bin').stat().st_size//2),(p/'patchmap.bin').read_bytes())
patchvec=[list(map(int,t.split())) for t in (p/'patches.txt').read_text().splitlines()]
freq=collections.Counter(patchmap);freq.pop(0,None)
patchSelect={};patchRecords=[]
for idx,n in freq.most_common():
 v=patchvec[idx-1]
 keys=[(v[1+2*j],v[2+2*j],16,16,16,16,0) for j in range(8)]
 if not all(k in appear for k in keys):continue
 patchSelect[idx]=len(patchRecords);patchRecords.append((v[0],[appear[k] for k in keys]))
 if len(patchRecords)>=int(__import__('os').environ.get('PATCH_BUDGET','256')):break
# Map state IDs to exact appearance-only state (door profile order retained).
smap={};stm=[];statevec=[]
for v in states:
 q=(pm[v[0]],)+tuple(x for i in range(1,len(v),2) for x in (v[i],pm[v[i+1]]))
 if len(v)>1:
  # Keep door records compact with a neutral plane palette. They still
  # retain exact independent live gate selection and portal geometry.
  q=(q[0]&2047,)+tuple(x for i in range(1,len(q),2) for x in (q[i],q[i+1]&2047))
 if q not in smap:smap[q]=len(statevec);statevec.append(q)
 stm.append(smap[q])
# Direct state IDs are appearance IDs; dynamic states get sparse bank pointer IDs.
single=[];multi=[];encode={}
for i,v in enumerate(statevec):
 if len(v)==1:encode[i]=v[0]
 elif len(v)==3:
  # Eight-byte directly indexed fast path for the overwhelmingly common one-door case.
  n=len(single);d=v[1]
  encode[i]=0x8000|n
  single.append([1<<d,d,v[2]&255,v[2]>>8,v[0]&255,v[0]>>8,0,0])
 else:
  encode[i]=0xc000|len(multi);multi.append(v)
assert len(single)<=2048
# One 256-byte page per field, eight pages per group. Four groups fit
# the bank. Single gate index high selects bank+field page directly.
single_soa=bytearray()
for group in range((len(single)+255)//256):
 records=single[group*256:(group+1)*256]+[[0]*8]*(256-len(single[group*256:(group+1)*256]))
 for field in range(8): single_soa.extend(r[field] for r in records)
m=bytearray(2048)
for i,v in enumerate(multi):
 payload=bytearray(struct.pack('<HB',v[0],(len(v)-1)//2))
 for j in range(1,len(v),2):payload.extend([1<<v[j],v[j+1]&255,v[j+1]>>8])
 addr=0x8000+len(m);m[i]=addr&255;m[i+1024]=addr>>8;m+=payload
assert len(m)<=8192,len(m)
db=[single_soa[:8192],single_soa[8192:],m]
dm=multi
rows=[];cellidx=[]
for index,off in enumerate(ptr):
 if off<0:continue
 row=[];st=0
 while True:
  e=rle[off];i=rle[off+1]+256*rle[off+2];off+=3
  row.extend([stm[i]]*(e-st+1));st=e+1
  if e==255:break
 assert len(row)==256
 cell=len(rows)
 for a in range(256):
  z=patchmap[cell*256+a]
  if z in patchSelect:
   k=patchSelect[z];base=statevec[row[a]]
   if len(base)==1 and base[0]&2047==patchRecords[k][1][4]:
    row[a]=0x4000|((base[0]>>11)<<8)|k
 rows.append(row);cellidx.append(index)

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
print(f"appearance strips {len(cols)} palette groups {len(groups)} single gates {len(single)} multi gates {len(multi)}",file=__import__("sys").stderr)
assert len(groups)<=186,len(groups)
assert len(cols)<=1536,len(cols)
pal=bytearray();maps=[]
for g in groups:
 ordered=sorted(g);maps.append({n:i for i,n in enumerate(ordered)})
 q=[n if n&0x4000 else encode[n] for n in ordered]+[0]*(256-len(ordered))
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
for i in range(100):
 dat=(pal[96*512:112*512] if i==99 else direct[i*8192:(i+1)*8192])
 if i==98:dat=dat.ljust(2560,b'\xff')+pal[112*512:123*512]
 assert len(dat)<=8192
 (p/f'row{i}.bin').write_bytes(dat or b'\xff')
for i in range(6):(p/f'pal{i}.bin').write_bytes(pal[i*8192:(i+1)*8192] or b'\xff')
colors=bytearray()
for page in range(6):
 for row in range(16):
  for i in range(256):
   j=page*256+i;colors.append(cols[j][row] if j<len(cols) else 0)
for i in range(3):(p/f'appearance{i}.bin').write_bytes(colors[i*8192:(i+1)*8192])
assert len(db)<=3,len(db)
if len(groups)>123:
 # Extra palettes use the unused tail of the second single-gate bank,
 # and its two never-read fields per group. CPU still selects the
 # regular passive ROM bank; no additional memory hardware.
 assert len(db[1])<=6144,len(db[1])
 db[1]=db[1].ljust(6144,b'\xff')+pal[123*512:127*512]
for i in range(127,min(134,len(groups))):
 k=i-127;bank=k//4;offset=(k%4)*2048+1536
 z=bytearray(db[bank]);assert offset+512<=len(z),(i,len(z))
 z[offset:offset+512]=pal[i*512:(i+1)*512];db[bank]=bytes(z)
for i in range(3):(p/f'dynamic{i}.bin').write_bytes(db[i] if i<len(db) else b'\xff')
(p/'palart.bin').write_bytes(pal[134*512:150*512] or b'\xff')
(p/'palupload.bin').write_bytes(pal[150*512:166*512] or b'\xff')
# Remaining palette holes at the aligned tails of map/index/pointer/
# physics/graphics banks; these bytes are never part of gameplay arrays.
for label,a,b in [('palptr',166,178),('palmap',178,181),('palindex',181,184),('palphys',184,185),('palgfx',185,186)]:
 (p/(label+'.bin')).write_bytes(pal[a*512:b*512] or b'\xff')
with (p/'region.inc').open('w') as f:
 f.write('.segment "INDEXBANK"\nspanIndex: .incbin "region-index.bin"\n.segment "PTRBANK"\nregionGroup: .incbin "region-group.bin"\n.align 256\nlosVisible: .incbin "los-visible.bin"\n')
 f.write(f'LOSHI=losVisible+{((len(rows)+255)//256)*256}\n')
 for i in range(100):f.write(f'.segment "ROW{i}"\n.incbin "row{i}.bin"\n')
 for i in range(6):f.write(f'.segment "PAL{i}"\n.incbin "pal{i}.bin"\n')
 for i in range(3):f.write(f'.segment "APPEAR{i}"\n.incbin "appearance{i}.bin"\n.segment "DYN{i}"\n.incbin "dynamic{i}.bin"\n')
 f.write('.segment "PALART"\n.incbin "palart.bin"\n.segment "PALUPLOAD"\n.incbin "palupload.bin"\n')
 for tag in ('PTR','MAP','INDEX','PHYS','GFX'):
  f.write('.segment "PAL'+tag+'"\n.incbin "pal'+tag.lower()+'.bin"\n')
 f.write('.segment "RODATA"\n.align 256\nappearanceMeta:\n')
 for i in range(0,len(meta),16):f.write('.byte '+','.join(map(str,meta[i:i+16]))+'\n')
 raw=(p/'physics.bin').read_bytes()
 f.write('doorCX: .byte '+','.join(str(round(sum(i%S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('doorCY: .byte '+','.join(str(round(sum(i//S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('paletteBanks: .byte '+','.join(str(114+i//16 if i<96 else 113 if i<112 else 112 if i<123 else 124 if i<127 else 123+(i-127)//4 if i<134 else 5 if i<150 else 9 if i<166 else 13 if i<178 else 1 if i<181 else 11 if i<184 else 7 if i<185 else 3) for i in range(186))+'\n')
 f.write('palettePages: .byte '+','.join(str(0xa0+(2*(i%16) if i<112 else 2*(i-112+5) if i<123 else 24+2*(i-123) if i<127 else ((i-127)%4)*8+6 if i<134 else 2*(i-134) if i<150 else 2*(i-150) if i<166 else 8+2*(i-166) if i<178 else 26+2*(i-178) if i<181 else 26+2*(i-181) if i<184 else 30)) for i in range(186))+'\n')
 f.write('singleBank: .byte 251,251,251,251,252,252,252,252\nsinglePage: .byte 128,136,144,152,128,136,144,152\n')
 f.write('.align 256\npatchAxis:\n.byte '+','.join(str(v[0]) for v in patchRecords+[ (0,[0]*8) ]*(256-len(patchRecords)))+'\n')
 for label,shift in [('patchLo',0),('patchHi',8)]:
  f.write('.align 256\n'+label+':\n')
  for frac in range(8):
   vals=[(v[1][frac]>>shift)&255 for v in patchRecords]+[0]*(256-len(patchRecords))
   for i in range(0,256,16):f.write('.byte '+','.join(map(str,vals[i:i+16]))+'\n')
 f.write('.align 256\nappearanceRoles:\n')
 for i in range(0,len(appearanceRoles),16):f.write('.byte '+','.join(map(str,appearanceRoles[i:i+16]))+'\n')
 # The complete five-byte left quadrant pattern is reusable. Across
 # all actual source geometry/pair states and all certified phase
 # variants, the dictionary is small enough for 8-bit indexing.
 actualProfiles={(x&2047,x>>11) for x in pm}
 for v in statevec:actualProfiles.update((x&2047,x>>11) for x in v[::2])
 for row in rows:
  for x in row:
   if x&0x4000:
    actualProfiles.update((j,(x>>8)&7) for j in patchRecords[x&255][1])
 combos={(appearanceRoles[a],(meta[a]>>1&3)+4*p) for a,p in actualProfiles}
 assert len(roles)<=128
 colorMap=bytearray(32*128)
 patternIds={};patterns=[]
 for roleid,code in sorted(combos):
  wall=code&3;far,near=divmod(pairCodes[code>>2],3)
  palettes=[wall,[3,2,1][far],[3,2,1][near],3]
  q=tuple(palettes[z&3]+16*palettes[z>>2] for z in roles[roleid])
  if q not in patternIds:patternIds[q]=len(patterns);patterns.append(q)
  colorMap[code*128+roleid]=patternIds[q]
 assert len(patterns)<=255,len(patterns)
 f.write('colorMapLo: .byte '+','.join(str((j*128)&255) for j in range(32))+'\n')
 f.write('colorMapHi: .byte '+','.join('>colorMap+'+str(j//2) for j in range(32))+'\n')
 f.write('.segment "GFXBANK"\n.align 256\ncolorMap:\n')
 for i in range(0,len(colorMap),16):f.write('.byte '+','.join(map(str,colorMap[i:i+16]))+'\n')
 for side in ('Left','Right'):
  for j in range(5):
   f.write('.align 256\ncolor'+side+str(j)+':\n')
   values=[p[j]<<(0 if side=='Left' else 2) for p in patterns]+[0]*(256-len(patterns))
   for i in range(0,256,16):f.write('.byte '+','.join(map(str,values[i:i+16]))+'\n')
 f.write('.segment "RODATA"\n')
 f.write('atlasRowLo: .byte '+','.join(str(v%256) for v in rowstarts)+'\natlasRowHi: .byte '+','.join(str(v//256) for v in rowstarts)+'\n')
print(json.dumps({'cells':len(rows),'directions_per_cell':256,'local_palettes':len(groups),'appearance_columns':len(cols),'state_count':len(statevec),'row_bytes':len(direct),'palette_bytes':len(pal),'dynamic_sets':len(dm)+len(single),'single_gate_records':len(single),'multi_gate_records':len(dm),'dynamic_banks8k':len(db),'dynamic_bytes':sum(map(len,db)),'appearance_bytes':len(cols)*16,'upper_variant_budget':upperBudget,'upper_variant_available':len(pfreq),'upper_variant_selected':len(selectedUpper),'riser_variant_budget':riserBudget,'riser_variant_available':len(riseFreq),'riser_variant_selected':len(selectedRisers),'palette_pair_counts':dict(pairs),'palette_pair_codes':pairCodes,'role_patterns':len(roles),'quad_color_patterns':len(patterns),'phase_patch_records':len(patchRecords),'patch_direction_slots':sum(1 for row in rows for v in row if v&0x4000),'patch_candidates_frequency':sum(freq[i] for i in patchSelect)},indent=2))
