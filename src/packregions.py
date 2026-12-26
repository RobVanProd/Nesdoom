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
pfreq=collections.Counter();profileWeights=collections.Counter();staticWeights=collections.Counter();riseFreq=collections.Counter()
# Rank common-window geometry by the same legacy 16-row coordinates,
# even though projection can now see an extra row above and below.
clamp=lambda x: max(0,min(16,x-1))
def geomkey(key):
 top=min(15,clamp(key>>5));bot=max(1,clamp((key&31)+1))
 if top>=bot:top=bot=8
 return (top<<4)|(bot-1)
def uk(key,mat,t,b,u,v):
 return (geomkey(key),mat,clamp(t),clamp(b),clamp(u),clamp(v))
def rk(key,mat,t,b,mask):
 return (geomkey(key),mat,clamp(t),clamp(b),(mask>>1)&65535)
for off in ptr:
 if off<0:continue
 start=0
 while True:
  end=rle[off];sid=rle[off+1]+256*rle[off+2]+65536*rle[off+3];off+=4
  w=end-start+1;start=end+1
  state=states[sid]
  for j in [0]+list(range(2,len(state),2)):
   g=profs[state[j]]
   profileWeights[state[j]]+=w
   if len(state)==1:staticWeights[state[j]]+=w
   if len(g)==14:
    key,mat,depth,t,b,door,u,v,pair,mask,cp,rt,rb,legacy=g
    mat=legacy
    if clamp(u)<clamp(v):pfreq[uk(key,mat,t,b,u,v)]+=w*(clamp(v)-clamp(u))
    old=((1<<clamp(b))-(1<<clamp(t)))
    changes=(((mask>>1)&65535)^old).bit_count()
    if mask and changes>=2:
     # Global source-direction weighted visible row correction, not
     # selected from a desired controller movie.
     riseFreq[rk(key,mat,t,b,mask)]+=w*changes*changes
  if end==255:break
upperBudget=int(__import__('os').environ.get('UPPER_BUDGET','200'))
selectedUpper={k for k,w in pfreq.most_common(upperBudget)}
riserBudget=int(__import__('os').environ.get('RISER_BUDGET','128'))
selectedRisers={k for k,w in riseFreq.most_common(riserBudget)}
# Choose close-up texture patches globally by visible area/usage.
# Far strips retain two horizontal source-UV bins. Near strips can use
# four bins and unclipped projected wall height to select the visible
# subsection of the original texture rather than repeat the full image.
specs=[];nearFreq=collections.Counter();chosenPairs=[]
for i,(key,mat,depth,t,b,door,u,v,pair,mask,cp,rt,rb,legacy) in enumerate(profs):
 norm=mat&~1
 if rk(key,legacy,t,b,mask) in selectedRisers:pair=cp
 else:mask=0
 chosenPairs.append(pair)
 if uk(key,legacy,t,b,u,v) not in selectedUpper:u=v=18
 farKey=(key,norm,t,b,u,v,mask,())
 nearKey=None
 if rb>rt:
  bands=tuple(max(0,min(5,(6*(2*(row-rt)+1))//(2*max(1,rb-rt)))) for row in range(18))
  nearKey=(key,mat,t,b,u,v,mask,bands)
  top=key>>5;bot=(key&31)+1
  area=sum(top<=r<bot and not((mask>>r)&1 if mask else t<=r<b) and not(u<=r<v) for r in range(18))
  if area and staticWeights[i]:nearFreq[nearKey]+=staticWeights[i]*area*max(1,(rb-rt)//18)
 specs.append((farKey,nearKey))
nearBudget=int(__import__('os').environ.get('NEAR_BUDGET','256'))
selectedNear={k for k,w in nearFreq.most_common(nearBudget)}
appear={};colhash={};cols=[];meta=[];pm=[]
# Keep the base far keys available for certified subcell patches,
# even if some occurrences elect the close-up appearance.
def appearance(k):
 key,mat,t,b,u,v,mask,bands=k
 if k in appear:return appear[k]
 top=key>>5;bot=(key&31)+1;tiles=[];material=mat//4;phase=mat&3;m=material*2+(phase>>1)
 for row in range(18):
  if row<top:tile=208+min(7,max(0,8-row))
  elif row>=bot:tile=216+min(7,max(0,row-9))
  elif bot<=top:tile=208+min(7,max(0,8-row))
  elif bands:tile=112+material*24+phase*6+bands[row]
  else:tile=64+material*12+(phase>>1)*6+min(5,(6*(2*(row-top)+1))//(2*(bot-top)))
  if ((mask>>row)&1 if mask else t<=row<b):tile=224+(m&7)
  if u<=row<v:tile=232+(m&7)
  tiles.append(tile)
 for row in (15,16,17):
  if row>=bot and not((mask>>row)&1 if mask else t<=row<b) and not(u<=row<v):m|=1<<(row-12)
 q=(tuple(tiles),m)
 if q not in colhash:colhash[q]=len(cols);cols.append(tiles);meta.append(m)
 appear[k]=colhash[q]
 return appear[k]
farPm=[]
for far,near in specs:
 base=appearance(far);farPm.append(base)
 pm.append(appearance(near) if near in selectedNear else base)
# Actual per-tile decoded floor palette availability (no quadrant alias).
normalized=[]
for i,g in enumerate(profs):
 far,near=divmod(chosenPairs[i],3)
 if not any(216<=t<224 for t in cols[pm[i]][:14]):far=0
 if not any(216<=t<224 for t in cols[pm[i]][14:]):near=0
 normalized.append(far*3+near)
pairs=collections.Counter()
for i,weight in profileWeights.items():pairs[normalized[i]]+=weight
pairCodes=[0]+[k for k,n in pairs.most_common() if k!=0][:7]
pairCodes += [0]*(8-len(pairCodes))
def compressPair(raw):
 if raw in pairCodes:return pairCodes.index(raw)
 a,b=divmod(raw,3)
 return min(range(8),key=lambda i:(a!=pairCodes[i]//3)+(b!=pairCodes[i]%3))
assert len(cols)<=65536,len(cols)
for i in range(len(pm)):pm[i]|=compressPair(normalized[i])<<16
# Frequency-ranked all-phase-certified near-wall patches. A patch is a
# dynamic choice of exact existing appearance at the actual normal fraction.
import collections
patchmap=struct.unpack('<'+'H'*((p/'patchmap.bin').stat().st_size//2),(p/'patchmap.bin').read_bytes())
patchvec=[list(map(int,t.split())) for t in (p/'patches.txt').read_text().splitlines()]
freq=collections.Counter(patchmap);freq.pop(0,None)
patchSelect={};patchRecords=[]
for idx,n in freq.most_common():
 v=patchvec[idx-1]
 keys=[(v[1+2*j],v[2+2*j],18,18,18,18,0,()) for j in range(8)]
 if not all(k in appear for k in keys):continue
 patchSelect[idx]=len(patchRecords);patchRecords.append((v[0],[appear[k] for k in keys]))
 if len(patchRecords)>=int(__import__('os').environ.get('PATCH_BUDGET','256')):break
# MMC5 standard extended attributes: one byte per displayed tile includes
# 4 KiB CHR bank selector and independent 2-bit palette. Keep fixed row
# tile IDs in CIRAM. The full strip (including source floor/ceiling and
# independently chosen material palette) is a compact bank/color stream.
# 62 selector banks + title BG/sprites in bank 62/63 = 256KiB CHR ROM.
import numpy as np
atlas=(p/'tiles.chr16').read_bytes()[8192:12288]
patterns8=[atlas[16*i:16*(i+1)] for i in range(256)]
weights=[collections.Counter() for _ in range(18)]
for c in cols:
 for j,t in enumerate(c):weights[j][t]+=1
for i,n in profileWeights.items():
 for j,tid in enumerate(cols[pm[i]&65535]):weights[j][tid]+=n
floorKeys=list(range(248,255))+list(range(1,10))
rowMap=[];bankTiles=[]
cat=lambda t: 'ceiling' if 208<=t<216 else 'floor' if 216<=t<224 or t in floorKeys else 'wall'
# Preserve each plane tile and the live floor LUT by construction;
# only substitute low-frequency wall patterns within their material.
def matof(t):
 if 64<=t<112:return (t-64)//12
 if 112<=t<208:return (t-112)//24
 if 224<=t<240:return (t%8)//2
 return -1
dist=lambda a,b:sum((x^y).bit_count() for x,y in zip(patterns8[a],patterns8[b]))
allWeight=0;reductions=0
for r,w in enumerate(weights):
 required=sorted(set(w)&set(range(208,224)))
 if r>=16:required+=floorKeys
 # At least one valid candidate for each material group.
 for m in range(4):
  z=[t for t in w if matof(t)==m]
  if z:required.append(max(z,key=w.get))
 chosen=list(dict.fromkeys(required))
 for t,n in w.most_common():
  if t not in chosen and len(chosen)<62:chosen.append(t)
 assert len(chosen)<=62
 choices={t:j for j,t in enumerate(chosen)}
 for t,n in w.items():
  allWeight+=n
  if t not in choices:
   candidates=[q for q in chosen if cat(q)==cat(t) and (cat(t)!='wall' or matof(q)==matof(t))]
   assert candidates,(r,t)
   q=min(candidates,key=lambda q:(dist(t,q),-w.get(q,0),q))
   choices[t]=choices[q];reductions+=n
 rowMap.append(choices);bankTiles.append(chosen)
chrData=bytearray(256*1024)
# Font/marker in bank0 for the extended HUD. Title uses the final pair.
chrData[:4096]=atlas
title=(p/'tiles.chr16').read_bytes()[:8192]
chrData[62*4096:64*4096]=title
for r,chosen in enumerate(bankTiles):
 for bank,tid in enumerate(chosen):
  off=bank*4096+(160+r)*16
  chrData[off:off+16]=patterns8[tid]
(p/'tiles-exram.chr').write_bytes(chrData)
(p/'exram-row-tiles.json').write_text(json.dumps(bankTiles))
# New compact appearance includes actual per-tile color. Reuse identical
# streams; reserve the old metadata floor bits for world-space sampling.
baseCols=cols;baseMeta=meta;cols=[];meta=[];newKeys={};remap={}
def encoded(old,pairCode):
 k=old,pairCode
 if k in remap:return remap[k]
 far,near=divmod(pairCodes[pairCode],3);mat=(baseMeta[old]>>1)&3
 pp=[]
 for r,t in enumerate(baseCols[old]):
  # MMC5 applies palette per tile, no 16x16 alias at a ledge.
  palette=3 if 208<=t<216 else [3,2,1][far if r<14 else near] if 216<=t<224 else mat
  pp.append(palette*64+rowMap[r][t])
 q=tuple(pp),baseMeta[old]
 if q not in newKeys:
  newKeys[q]=len(cols);cols.append(pp);meta.append(baseMeta[old])
 remap[k]=newKeys[q];return remap[k]
pmOriginal=pm
pm=[encoded(x&65535,x>>16) for x in pm]
farPm=[encoded(x,0) for x in farPm]
# Remap the full ordered gate state with its exact independent dynamic
# collision selection. Palette is baked into the display appearance only.
smap={};stm=[];statevec=[]
for v in states:
 q=(pm[v[0]],)+tuple(x for i in range(1,len(v),2) for x in (v[i],pm[v[i+1]]))
 if len(v)>1:
  q=(farPm[v[0]],)+tuple(x for i in range(1,len(v),2) for x in (v[i],farPm[v[i+1]]))
 if q not in smap:smap[q]=len(statevec);statevec.append(q)
 stm.append(smap[q])
assert len(statevec)<16384,len(statevec)
# Build color-conditioned phase patches, preserving the certified source
# geometry and selecting globally frequent (not route-derived) variants.
oldPatchRecords=patchRecords;patchRecords=[];patchRecordIds={}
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
 row=[];originalRow=[];st=0
 while True:
  e=rle[off];i=rle[off+1]+256*rle[off+2]+65536*rle[off+3];off+=4
  row.extend([stm[i]]*(e-st+1));originalRow.extend([i]*(e-st+1));st=e+1
  if e==255:break
 assert len(row)==256
 cell=len(rows)
 for a in range(256):
  z=patchmap[cell*256+a]
  if z in patchSelect:
   pk=patchSelect[z];raw=states[originalRow[a]]
   if len(raw)!=1:continue
   q=pmOriginal[raw[0]]
   if q&65535!=oldPatchRecords[pk][1][4]:continue
   code=q>>16
   patch=(oldPatchRecords[pk][0],tuple(encoded(j,code) for j in oldPatchRecords[pk][1]))
   if patch not in patchRecordIds and len(patchRecords)<256:
    patchRecordIds[patch]=len(patchRecords);patchRecords.append(patch)
   if patch in patchRecordIds:
    row[a]=0x4000|patchRecordIds[patch]
 rows.append(row);cellidx.append(index)

# Offline material study: all reachable cell-centre open-gate geometry.
# This manifest is for training only and never linked into cartridge ROM.
# Every entry is a reusable strip ID; it contains no player trajectory.
training=np.asarray([[patchRecords[x&255][1][4] if x&0x4000 else statevec[x][0] for x in row] for row in rows],dtype=np.uint16)
np.savez_compressed(p/'appearance-training.npz',cells=np.asarray(cellidx,dtype=np.uint16),angle_apps=training,columns=np.asarray(cols,dtype=np.uint8))
# Encoded global state IDs are shared across all cells. Four-angle
# blocks store eight bytes (no local palette). Dense direct rows are
# retained for the intrinsically most expensive geometry neighborhoods.
import numpy as np,os
globalRows=np.asarray([[x if x&0x4000 else encode[x] for x in row] for row in rows],dtype=np.uint16)
rays=np.asarray([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
angleWindow=(np.arange(256)[:,None]+rays[None,:])&255
scores=[]
indexOf={v:i for i,v in enumerate(cellidx)}
vis=(p/'los-visible.bin').read_bytes();visStride=((len(rows)+255)//256)*256
spawnIndex=lay['player'][2]*S+lay['player'][0]
for start in range(0,len(rows),64):
 q=globalRows[start:start+64,angleWindow]
 distinct=np.ones(q.shape,dtype=bool)
 distinct[:,:,1:]=q[:,:,1:]!=q[:,:,:-1]
 weight=50+120*((q&0xc000)==0x8000)+220*((q&0xc000)==0xc000)+45*((q&0xc000)==0x4000)
 resolve=np.sum(weight*distinct,axis=2)
 for j in range(len(q)):
  i=start+j;c=cellidx[i]
  change=np.zeros(256,dtype=np.int16)
  for d in (-1,1,-S,S):
   nb=indexOf.get(c+d)
   if nb is not None:
    delta=(globalRows[i]!=globalRows[nb])[angleWindow]
    change=np.maximum(change,np.sum(delta,axis=1))
  cnt=(vis[i].bit_count()+vis[i+visStride].bit_count())
  scores.append(int(np.max(resolve[j]+85*change))+300*cnt+450*min(cnt,2)+(1000000 if c==spawnIndex else 0))
heavyN=int(os.environ.get('HEAVY_ROWS','128'))
heavy=set(sorted(range(len(rows)),key=lambda i:(-scores[i],i))[:heavyN])
banks=[]
def addBanks(blob):
 base=14+len(banks)
 for i in range(0,len(blob),8192):banks.append(blob[i:i+8192])
 return base
# Dense rows retain one-byte local vocabulary indices; only the
# bounded expensive subset needs regional palettes. Their runtime path
# is the already-qualified V6 direct lookup.
denseGroups=[];denseAssignment={}
for i in sorted(heavy,key=lambda k:-len(set(globalRows[k]))):
 u=set(map(int,globalRows[i]));best=-1;score=257
 for j,g in enumerate(denseGroups):
  n=len(u-g)
  if n<score and len(g)+n<=256:best=j;score=n
  if n==0:break
 if best<0:best=len(denseGroups);denseGroups.append(set())
 denseGroups[best].update(u);denseAssignment[i]=best
densePalette=bytearray();maps=[]
for g in denseGroups:
 q=sorted(g);maps.append({v:i for i,v in enumerate(q)});q+= [0]*(256-len(q))
 densePalette.extend(v&255 for v in q);densePalette.extend(v>>8 for v in q)
direct=bytearray();denseOrdinal={};denseGroupIds=bytearray()
for i in sorted(heavy):
 denseOrdinal[i]=len(direct)//256
 group=denseAssignment[i];denseGroupIds.append(group)
 direct.extend(maps[group][int(x)] for x in globalRows[i])
directBase=addBanks(direct)
densePalBase=addBanks(densePalette)
(p/'dense-group.bin').write_bytes(denseGroupIds or b'\xff')
blockids={};blocks=[];refs=bytearray();compOrdinal={}
for i,r in enumerate(globalRows):
 if i in heavy:continue
 compOrdinal[i]=len(refs)//128
 for k in range(0,256,4):
  q=tuple(int(x) for x in r[k:k+4])
  if q not in blockids:blockids[q]=len(blocks);blocks.append(q)
  j=blockids[q];refs.extend(struct.pack('<H',j))
assert len(blocks)<=65536,len(blocks)
compBase=addBanks(refs)
# Contiguous eight-byte blocks: offset computation via two fixed
# byte tables. Consecutive input loads increment Y, not the costly
# pointer high byte between each field.
blockData=bytearray()
for block in blocks:
 for v in block:blockData.extend(struct.pack('<H',v))
blockBase=addBanks(blockData)
assert len(cols)<=4096,len(cols)
colors=bytearray()
for page in range(2*((len(cols)+511)//512)):
 for r in range(16):
  for i in range(256):
   j=page*256+i;colors.append(cols[j][r] if j<len(cols) else 0)
appearanceBase=addBanks(colors)
# Exactly intern the three bottom-row attribute bytes in one bank.
# One byte per appearance plus a three-page dictionary. Unlike a new
# quantisation this preserves all selected native attributes exactly.
bottomTriples=list(dict.fromkeys(tuple(col[15:18]) for col in cols))
assert len(bottomTriples)<=256,len(bottomTriples)
bottomIds={t:i for i,t in enumerate(bottomTriples)}
outer=bytearray(bottomIds[tuple(col[15:18])] for col in cols)
outer.extend(b'\0'*((-len(outer))%256));bottomBase=len(outer)
for r in range(3):
    outer.extend(bytes(t[r] for t in bottomTriples).ljust(256,b'\0'))
assert len(outer)<=8192,len(outer)
outerBase=addBanks(outer)


singleBase=addBanks(bytes(single_soa[:8192]).ljust(8192,b'\xff')+bytes(single_soa[8192:]).ljust(8192,b'\xff'))
multiBank=addBanks(m)
pickupBank=addBanks((p/"pickup-atlas.bin").read_bytes())
assert len(banks)<=112,len(banks)
# Descriptor for each compact cell: physical bank, bit7 direct vs block
# representation, and aligned row slot. No palette-group table required.
descBank=bytearray();descSlot=bytearray()
for i in range(len(rows)):
 if i in heavy:
  j=denseOrdinal[i];descBank.append(128+directBase+j//32);descSlot.append(j%32)
 else:
  j=compOrdinal[i];descBank.append(compBase+j//64);descSlot.append(j%64)
(p/'desc-bank.bin').write_bytes(descBank);(p/'desc-slot.bin').write_bytes(descSlot)
idx=bytearray([255]*len(ptr));rowstarts=[];n=0
for y in range(H):
 rowstarts.append(n);ordinal=0
 for x in range(S):
  q=y*S+x
  if ptr[q]>=0:idx[q]=ordinal;ordinal+=1;n+=1
(p/'region-index.bin').write_bytes(idx)
for i in range(112):
 (p/f'raw{i}.bin').write_bytes(banks[i] if i<len(banks) else b'\xff')
print("block geometry",len(blocks),"dense",len(heavy),"raw PRG banks",len(banks),"spare",112-len(banks),file=sys.stderr)
with (p/'region.inc').open('w') as f:
 f.write('.segment "INDEXBANK"\nspanIndex: .incbin "region-index.bin"\n.segment "PTRBANK"\n.align 256\ndescBank: .incbin "desc-bank.bin"\n.align 256\ndescSlot: .incbin "desc-slot.bin"\n.align 256\ndenseGroup: .incbin "dense-group.bin"\n.align 256\nlosVisible: .incbin "los-visible.bin"\n')
 f.write(f'LOSHI=losVisible+{((len(rows)+255)//256)*256}\n')
 for i in range(112):
  tag=f'ROW{i}' if i<100 else f'PAL{i-100}' if i<106 else f'APPEAR{i-106}' if i<109 else f'DYN{i-109}'
  f.write(f'.segment "{tag}"\n.incbin "raw{i}.bin"\n')
 f.write('.segment "RODATA"\n.align 256\nappearanceMeta:\n')
 for i in range(0,len(meta),16):f.write('.byte '+','.join(map(str,meta[i:i+16]))+'\n')
 raw=(p/'physics.bin').read_bytes()
 f.write('doorCX: .byte '+','.join(str(round(sum(i%S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('doorCY: .byte '+','.join(str(round(sum(i//S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write(f'APPEARBASE={appearanceBase}\nOUTERBASE={outerBase}\nBOTTOMBASE={bottomBase}\nMULTIBANK={multiBank}\nPICKUPBANK={pickupBank}\nDIRECTBASE={directBase}\n')
 f.write('denseBanks: .byte '+','.join(str(densePalBase+i//16) for i in range(max(1,len(denseGroups))))+'\n')
 f.write('densePages: .byte '+','.join(str(0xa0+2*(i%16)) for i in range(max(1,len(denseGroups))))+'\n')
 f.write('blockBank: .byte '+','.join(str(128+blockBase+i//4 if blockBase+i//4<128 else 255) for i in range(256))+'\n')
 f.write('blockPage: .byte '+','.join(str(128+8*(i%4)) for i in range(256))+'\n')
 f.write('blockOffsetLo: .byte '+','.join(str((i*8)&255) for i in range(256))+'\n')
 f.write('blockOffsetHi: .byte '+','.join(str(i>>5) for i in range(256))+'\n')
 f.write('singleBank: .byte '+','.join(str(128+singleBase+i//4) for i in range(8))+'\n')
 f.write('singlePage: .byte 128,136,144,152,128,136,144,152\n')
 f.write('.align 256\npatchAxis:\n.byte '+','.join(str(v[0]) for v in patchRecords+[ (0,[0]*8) ]*(256-len(patchRecords)))+'\n')
 for label,shift in [('patchLo',0),('patchHi',8)]:
  f.write('.align 256\n'+label+':\n')
  for frac in range(8):
   vals=[(v[1][frac]>>shift)&255 for v in patchRecords]+[0]*(256-len(patchRecords))
   for i in range(0,256,16):f.write('.byte '+','.join(map(str,vals[i:i+16]))+'\n')
 f.write('.segment "GFXBANK"\n')
 for r in (16,17):
  f.write('exFloor'+str(r)+':\n')
  vals=[rowMap[r].get(t,0) for t in range(256)]
  for i in range(0,256,16):f.write('.byte '+','.join(map(str,vals[i:i+16]))+'\n')
 f.write('.segment "RODATA"\n')
 f.write('atlasRowLo: .byte '+','.join(str(v%256) for v in rowstarts)+'\natlasRowHi: .byte '+','.join(str(v//256) for v in rowstarts)+'\n')
print(json.dumps({'cells':len(rows),'heavy_rows':len(heavy),'compressed_rows':len(rows)-len(heavy),'direct_row_bytes':len(direct),'dense_palettes':len(denseGroups),'dense_palette_bytes':len(densePalette),'compressed_row_bytes':len(refs),'blocks':len(blocks),'block_dictionary_bytes':len(blockData),'bottom_triples':len(bottomTriples),'bottom_bytes':len(outer),'raw_banks':len(banks),'spare_8k_banks':112-len(banks),'appearance_columns':len(cols),'near_variants_available':len(nearFreq),'near_variants_selected':len(selectedNear),'near_variant_budget':nearBudget,'state_count':len(statevec),'single_gate_records':len(single),'multi_gate_records':len(dm),'appearance_bytes':len(cols)*18,'riser_variant_selected':len(selectedRisers),'upper_variant_selected':len(selectedUpper),'weighted_source_tile_uses':allWeight,'weighted_low_frequency_tile_substitutions':reductions,'exram_pattern_banks':62,'phase_patch_records':len(patchRecords),'patch_direction_slots':sum(1 for row in rows for v in row if v&0x4000)},indent=2))
