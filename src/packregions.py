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
    if mask:
     # Global source-direction weighted visible row correction, not
     # selected from a desired controller movie.
     riseFreq[rk(key,mat,t,b,mask)]+=w*changes*changes
  if end==255:break
# Source-derived two-dimensional subcell patch candidates. Intermediate
# indices deliberately 32-bit; final shared records are compact.
patchmap=struct.unpack('<'+'I'*((p/'patchmap32.bin').stat().st_size//4),(p/'patchmap32.bin').read_bytes())
patchvec=[list(map(int,t.split())) for t in (p/'phase-patterns.txt').read_text().splitlines()]
freq=collections.Counter(patchmap);freq.pop(0,None)
for z,n in freq.items():
 for j in patchvec[z-1]:
  profileWeights[j]+=max(1,n//4);staticWeights[j]+=max(1,n//4)
  key,mat,depth,t,b,door,u,v,pair,mask,cp,rt,rb,legacy=profs[j]
  if clamp(u)<clamp(v):pfreq[uk(key,legacy,t,b,u,v)]+=n
  if mask:riseFreq[rk(key,legacy,t,b,mask)]+=n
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
 far,near=divmod(chosenPairs[i],4)
 if not any(216<=t<224 for t in cols[pm[i]][:14]):far=0
 if not any(216<=t<224 for t in cols[pm[i]][14:]):near=0
 normalized.append(far*4+near)
pairs=collections.Counter()
for i,weight in profileWeights.items():pairs[normalized[i]]+=weight
pairCodes=list(range(16))
def compressPair(raw):
 if raw in pairCodes:return pairCodes.index(raw)
 a,b=divmod(raw,4)
 return min(range(16),key=lambda i:(a!=pairCodes[i]//4)+(b!=pairCodes[i]%4))
assert len(cols)<=65536,len(cols)
for i in range(len(pm)):pm[i]|=compressPair(normalized[i])<<16
# MMC5 standard extended attributes: one byte per displayed tile includes
# 4 KiB CHR bank selector and independent 2-bit palette. Keep fixed row
# tile IDs in CIRAM. The full strip (including source floor/ceiling and
# independently chosen material palette) is a compact bank/color stream.
# 62 selector banks + title BG/sprites in bank 62/63 = 256KiB CHR ROM.
import numpy as np
atlas=(p/'tiles.chr16').read_bytes()[8192:12288]
patterns8=[atlas[16*i:16*(i+1)] for i in range(256)]
# Actual floor textures used only 0..2, so changing the NES palette alone
# could not make warm brown visible (palette 0 has amber only at index3).
# Retain the exact neutral/gray pattern. Color variants keep source texture
# structure and move the previously bright index2 texels to color index3;
# ordinary CHR banks hold both. Virtual ids >=256 are converter-only.
patterns8+= [bytes((a|b) for a,b in zip(v[:8],v[8:]))+v[8:] for v in patterns8[:256]]
weights=[collections.Counter() for _ in range(18)]
for c in cols:
 for j,t in enumerate(c):weights[j][t]+=1
for i,n in profileWeights.items():
 for j,tid in enumerate(cols[pm[i]&65535]):weights[j][tid]+=n
floorKeys=list(range(248,255))+list(range(1,10))
rowMap=[];bankTiles=[]
cat=lambda t: 'ceiling' if 208<=(t&255)<216 else 'floor' if 216<=(t&255)<224 or (t&255) in floorKeys else 'wall'
# Preserve each plane tile and the live floor LUT by construction;
# only substitute low-frequency wall patterns within their material.
def matof(t):
 t=t&255
 if 64<=t<112:return (t-64)//12
 if 112<=t<208:return (t-112)//24
 if 224<=t<240:return (t%8)//2
 return -1
dist=lambda a,b:sum((x^y).bit_count() for x,y in zip(patterns8[a],patterns8[b]))
allWeight=0;reductions=0
for r,w in enumerate(weights):
 required=sorted(set(w)&set(range(208,224)))
 required += [t+256 for t in required if 216<=t<224]
 if r>=16:required+=floorKeys+[t+256 for t in floorKeys]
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
 far,near=divmod(pairCodes[pairCode],4);mat=(baseMeta[old]>>1)&3
 pp=[]
 for r,t in enumerate(baseCols[old]):
  # MMC5 applies palette per tile, no 16x16 alias at a ledge.
  palette=3 if 208<=t<216 else [3,2,1,0][far if r<14 else near] if 216<=t<224 else 0 if 224<=t<232 else 3 if 232<=t<240 else (0,1,2,3)[mat]
  pp.append(palette*64+rowMap[r][t+256 if 216<=t<224 and palette!=3 else t])
 q=tuple(pp),baseMeta[old]
 if q not in newKeys:
  newKeys[q]=len(cols);cols.append(pp);meta.append(baseMeta[old])
 remap[k]=newKeys[q];return remap[k]
pmOriginal=pm
pm=[encoded(x&65535,x>>16) for x in pm]
farPm=[encoded(x,compressPair(normalized[i])) for i,x in enumerate(farPm)]
# Exact source geometry produces many more appearance combinations than
# 12-bit native strip IDs can address. Use a bounded global codebook,
# retaining the most frequent full category/material signatures first.
# Rare appearances fall back to a closest same-material codeword, with
# geometry error weighted explicitly above palette and texture error.
maxCols=int(__import__('os').environ.get('STRIP_BUDGET','3200'))
rawCount=len(cols)
arr=np.asarray(cols,dtype=np.uint8)
category=np.zeros(arr.shape,dtype=np.uint8)
for r in range(18):
 for i,t in enumerate(arr[:,r]):
  k=bankTiles[r][int(t)&63]&255
  category[i,r]=2 if 208<=k<216 else 1 if 216<=k<224 else 3
matgroups=np.asarray(meta,dtype=np.uint8)&6
weightsAppearance=np.ones(len(cols),dtype=np.int64)
for i,w in profileWeights.items():
 weightsAppearance[pm[i]]+=w
 # Gate-conditioned default neutral plane also appears; small weight
 # when same underlying source profile is used statically.
 weightsAppearance[farPm[i]]+=max(1,w-staticWeights[i])
# Preserve exact wall/floor/ceiling signature across materials first.
# Then protect explicit blue/earth floor usage, before prioritising
# remaining material/texture identity. A different material is less
# damaging than a wall that is rendered as a hole.
groupbest={};materialbest={};floorbest={}
for i,c in enumerate(category):
 k=bytes(c)
 q=(k,int(matgroups[i]))
 fp=bytes(np.where(c==1,arr[i]>>6,0))
 qq=(k,int(matgroups[i]),fp)
 if k not in groupbest or weightsAppearance[i]>weightsAppearance[groupbest[k]]:groupbest[k]=i
 if q not in materialbest or weightsAppearance[i]>weightsAppearance[materialbest[q]]:materialbest[q]=i
 if qq not in floorbest or weightsAppearance[i]>weightsAppearance[floorbest[qq]]:floorbest[qq]=i
selected=[];ss=set()
def addselected(ids):
 for i in ids:
  if len(selected)>=maxCols:break
  if i not in ss:selected.append(i);ss.add(i)
addselected(sorted(groupbest.values(),key=lambda i:(-weightsAppearance[i],i)))
# Keep all source-colored blue/earth representatives possible.
addselected(sorted(floorbest.values(),key=lambda i:(-weightsAppearance[i],i)))
addselected(sorted(materialbest.values(),key=lambda i:(-weightsAppearance[i],i)))
addselected(sorted(range(len(cols)),key=lambda i:(-weightsAppearance[i],i)))
remap2={i:j for j,i in enumerate(selected)}
categoryError=0;paletteError=0;totalWeight=0;exactGeometryWeight=0
can=np.asarray(selected)
for i in range(len(cols)):
 n=int(weightsAppearance[i]);totalWeight+=n
 if i in remap2:exactGeometryWeight+=n;continue
 ge=np.count_nonzero(category[can]!=category[i],axis=1)
 pe=np.count_nonzero((arr[can]>>6)!=(arr[i]>>6),axis=1)
 te=np.count_nonzero((arr[can]&63)!=(arr[i]&63),axis=1)
 materialError=matgroups[can]!=matgroups[i]
 floorError=np.count_nonzero((category[i]==1)&((arr[can]>>6)!=(arr[i]>>6)),axis=1)
 best=int(np.argmin(ge*10000+floorError*300+materialError*200+pe*10+te))
 chosen=int(can[best]);remap2[i]=remap2[chosen]
 categoryError+=n*int(ge[best]);paletteError+=n*int(pe[best])
 if ge[best]==0:exactGeometryWeight+=n
pm=[remap2[i] for i in pm];farPm=[remap2[i] for i in farPm]
cols=[cols[i] for i in selected];meta=[meta[i] for i in selected]
print('source codebook',rawCount,'->',len(cols),'category groups',len(groupbest),'weighted category mismatches',categoryError,'of',totalWeight*18,file=sys.stderr)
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
# Map exact source quarter-cell samples through the geometry-first
# codebook and deduplicate complete five-state records. Rank by source
# geometry benefit and number of actual whole-map directions represented.
fcats=category[selected]
records={};recordFreq=collections.Counter();recordBenefit=collections.Counter();rawToPatch={};rawGain=list(map(int,(p/"phase-gain.txt").read_text().split()))
for raw,n in freq.items():
 v=tuple(pm[j] for j in patchvec[raw-1])
 if len(set(v))<2:continue
 center=fcats[v[0]];benefit=sum(int(np.count_nonzero(fcats[k]!=center)) for k in v[1:])
 if not benefit:continue
 rawToPatch[raw]=v;recordFreq[v]+=n;recordBenefit[v]+=rawGain[raw-1]
budget=int(__import__('os').environ.get('PATCH_BUDGET','1024'))
patchRecords=sorted(recordFreq,key=lambda v:(-recordBenefit[v],-recordFreq[v],v))[:budget]
patchRecordIds={v:j for j,v in enumerate(patchRecords)}
patchSelect={raw:patchRecordIds[v] for raw,v in rawToPatch.items() if v in patchRecordIds}
# Held-out source subcell rays, never used in record ranking.
holdBase=holdPatched=holdRows=holdUsed=0
def truthcat(v):return np.asarray([(v>>(2*r))&3 for r in range(18)])
for line in (p/'phase-holdout.txt').read_text().splitlines():
 center,raw,phase,truth=map(int,line.split());target=truthcat(truth);b=pm[center]
 holdRows+=18;holdBase+=int(np.count_nonzero(fcats[b]!=target))
 if raw in patchSelect:
  holdUsed+=1;b=patchRecords[patchSelect[raw]][phase]
 holdPatched+=int(np.count_nonzero(fcats[b]!=target))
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
assert len(single)<=4096,len(single)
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
   if len(raw)==1 and pm[raw[0]]==patchRecords[pk][0]:
    row[a]=0x4000|pk
 rows.append(row);cellidx.append(index)

# Encoded global state IDs are shared across all cells. Four-angle
# blocks store eight bytes (no local palette). Dense direct rows are
# retained for the intrinsically most expensive geometry neighborhoods.
import numpy as np,os
training=np.asarray([[patchRecords[x&0x3fff][0] if x&0x4000 else statevec[x][0] for x in row] for row in rows],dtype=np.uint16)
np.savez_compressed(p/'appearance-training.npz',cells=np.asarray(cellidx,dtype=np.uint16),angle_apps=training,columns=np.asarray(cols,dtype=np.uint8))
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
assert len(cols)<=8192,len(cols)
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
# Reclaim the old two physically empty ART PRG banks in the same 1MiB
# V16 cartridge. Each table occupies a single bank; existing low/high
# selector routines address these constants without added CPU work.
outerBase=4
metaBase=5
(p/'free-art0.bin').write_bytes(outer)
(p/'free-art1.bin').write_bytes(bytes(meta).ljust(8192,b"\xff"))
useBase=addBanks((p/"use-atlas.bin").read_bytes())
pickupBank=addBanks((p/"pickup-atlas.bin").read_bytes())
# Each patch group is 256 records × 5 low + 5 high byte pages.
# Three groups per 8KiB bank. Ordinary passive ROM banks; no runtime
# host data or stored camera movie.
patchData=bytearray()
groups=(len(patchRecords)+255)//256
for b in range((groups+2)//3):
 blob=bytearray(8192)
 for k in range(3):
  g=b*3+k
  for phase in range(5):
   for i in range(256):
    j=g*256+i
    if j<len(patchRecords):
     v=patchRecords[j][phase];blob[k*2560+phase*256+i]=v&255;blob[k*2560+(phase+5)*256+i]=v>>8
 patchData.extend(blob)
patchBase=addBanks(patchData or b'\xff')

singleBase=addBanks(bytes(single_soa).ljust(((len(single_soa)+8191)//8192)*8192,b'\xff'))
multiBank=addBanks(m)
print('BANK BREAKDOWN',dict(total=len(banks),direct=directBase,dense=densePalBase,comp=compBase,block=blockBase,appearance=appearanceBase,outer=outerBase,meta=metaBase,use=useBase,pickup=pickupBank,patch=patchBase,single=singleBase,multi=multiBank,single_records=len(single),dense_groups=len(denseGroups),bottom=len(bottomTriples),blocks=len(blocks),patch_records=len(patchRecords),holdout=holdPatched),file=sys.stderr)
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
 f.write('.segment "FREEART0"\n.incbin "free-art0.bin"\n.segment "FREEART1"\n.incbin "free-art1.bin"\n')
 for i in range(112):
  tag=f'ROW{i}' if i<100 else f'PAL{i-100}' if i<106 else f'APPEAR{i-106}' if i<109 else f'DYN{i-109}'
  f.write(f'.segment "{tag}"\n.incbin "raw{i}.bin"\n')
 f.write('.segment "RODATA"\n')
 raw=(p/'physics.bin').read_bytes()
 f.write('doorCX: .byte '+','.join(str(round(sum(i%S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write('doorCY: .byte '+','.join(str(round(sum(i//S for i,v in enumerate(raw) if v==192+d)/sum(v==192+d for v in raw))) for d in range(4))+'\n')
 f.write(f'APPEARBASE={appearanceBase}\nOUTERBASE={outerBase}\nBOTTOMBASE={bottomBase}\nMETABASE={metaBase}\nUSEBANK={useBase}\nPICKUPBANK={pickupBank}\nMULTIBANK={multiBank}\nDIRECTBASE={directBase}\n')
 f.write('denseBanks: .byte '+','.join(str(densePalBase+i//16) for i in range(max(1,len(denseGroups))))+'\n')
 f.write('densePages: .byte '+','.join(str(0xa0+2*(i%16)) for i in range(max(1,len(denseGroups))))+'\n')
 f.write('blockBank: .byte '+','.join(str(128+blockBase+i//4 if blockBase+i//4<128 else 255) for i in range(256))+'\n')
 f.write('blockPage: .byte '+','.join(str(128+8*(i%4)) for i in range(256))+'\n')
 f.write('blockOffsetLo: .byte '+','.join(str((i*8)&255) for i in range(256))+'\n')
 f.write('blockOffsetHi: .byte '+','.join(str(i>>5) for i in range(256))+'\n')
 f.write('singleBank: .byte '+','.join(str(128+singleBase+i//4) for i in range(16))+'\n')
 f.write('singlePage: .byte '+','.join(str(128+8*(i%4)) for i in range(16))+'\n')
 f.write('patchBank: .byte '+','.join(str(128+patchBase+i//3) for i in range(max(1,groups)))+'\n')
 f.write('patchPage: .byte '+','.join(str(128+10*(i%3)) for i in range(max(1,groups)))+'\n')
 f.write('.segment "GFXBANK"\n')
 # Compose immutable floor texture class lookup and row-bank selection.
 import re
 floor_lut=[int(x) for x in re.findall(r'\d+', (p/'tables.inc').read_text().split('floorlut:\n',1)[1].split('shiftr4:',1)[0].replace('.byte',''))]
 assert len(floor_lut)==256
 for r in (16,17):
  f.write('exFloor'+str(r)+':\n')
  vals=[floorKeys.index(t) for t in floor_lut]
  for i in range(0,256,16):f.write('.byte '+','.join(map(str,vals[i:i+16]))+'\n')
  f.write('exFloorApply'+str(r)+':\n')
  vals=[(i&192)+rowMap[r][floorKeys[i&15]+(0 if i>>6==3 else 256)] for i in range(256)]
  for i in range(0,256,16):f.write('.byte '+','.join(map(str,vals[i:i+16]))+'\n')
 f.write('.segment "RODATA"\n')
 f.write('atlasRowLo: .byte '+','.join(str(v%256) for v in rowstarts)+'\natlasRowHi: .byte '+','.join(str(v//256) for v in rowstarts)+'\n')
print(json.dumps({'cells':len(rows),'heavy_rows':len(heavy),'compressed_rows':len(rows)-len(heavy),'direct_row_bytes':len(direct),'dense_palettes':len(denseGroups),'dense_palette_bytes':len(densePalette),'compressed_row_bytes':len(refs),'blocks':len(blocks),'block_dictionary_bytes':len(blockData),'bottom_triples':len(bottomTriples),'bottom_bytes':len(outer),'raw_banks':len(banks),'spare_8k_banks':112-len(banks),'raw_source_appearances':rawCount,'codebook_category_groups':len(groupbest),'codebook_material_groups':len(materialbest),'codebook_floor_groups':len(floorbest),'codebook_weighted_category_error':categoryError,'codebook_weighted_total_rows':totalWeight*18,'appearance_columns':len(cols),'near_variants_available':len(nearFreq),'near_variants_selected':len(selectedNear),'near_variant_budget':nearBudget,'state_count':len(statevec),'single_gate_records':len(single),'multi_gate_records':len(dm),'appearance_bytes':len(cols)*18,'riser_variant_selected':len(selectedRisers),'upper_variant_selected':len(selectedUpper),'weighted_source_tile_uses':allWeight,'weighted_low_frequency_tile_substitutions':reductions,'exram_pattern_banks':62,'phase_holdout_rows':holdRows,'phase_holdout_center_errors':holdBase,'phase_holdout_selected_patch_errors':holdPatched,'phase_holdout_records_used':holdUsed,'phase_patch_records':len(patchRecords),'patch_direction_slots':sum(1 for row in rows for v in row if v&0x4000)},indent=2))
