"""Exact native geometry-preserving repack of unified material profiles.
Direct or run-compressed original ray states are unchanged in semantics:
new IDs are art variants of their exact original geometry parent.
Existing gate/phase record bytes unchanged. Geometry, plane/floor bits,
bottom selectors, CHR patterns and gameplay all remain intact."""
import argparse,hashlib,json,re,math,shutil
from pathlib import Path
import numpy as np
def dense_plan(R,direct):
 regs=[];assign={}
 for i in sorted(np.flatnonzero(direct),key=lambda i:(-len(np.unique(R[i])),int(i))):
  s=set(map(int,R[i]));best=-1;cost=257
  for j,p in enumerate(regs):
   n=len(s-p)
   if n<cost and len(p)+n<=256:best=j;cost=n
   if n==0 and len(p)<=256:break
  if best<0:best=len(regs);regs.append(set())
  regs[best].update(s);assign[int(i)]=best
 return [np.array(sorted(x),np.uint16)for x in regs],assign
def run_plan(R,direct):
 arr=R[~direct].reshape(-1,4)
 blocks,inv=np.unique(arr,axis=0,return_inverse=True);inv=inv.reshape(-1,64)
 mask=sum((blocks[:,j]!=blocks[:,j+1]).astype(np.uint8)<<j for j in range(3))
 counts=np.bincount(mask,minlength=8);chunks=[];remap=np.empty(len(blocks),np.uint16)
 if counts.max()>8192:return None
 for k in range(8):
  idx=np.flatnonzero(mask==k);nr=k.bit_count()+1;fields=[0]+[j+1 for j in range(3)if k>>j&1]
  remap[idx]=(k<<13)+np.arange(len(idx),dtype=np.uint16)
  for z in range(0,len(idx),256):
   ids=idx[z:z+256];A=np.zeros((256,nr),np.uint16);A[:len(ids)]=blocks[ids][:,fields]
   chunks.append((nr*512,(k<<5)+z//256,k,A.tobytes()))
 banks=[];loc={}
 for size,hi,k,v in sorted(chunks,key=lambda z:(-z[0],z[1])):
  i=next((i for i,b in enumerate(banks)if len(b)+size<=8192),None)
  if i is None:i=len(banks);banks.append(bytearray())
  o=len(banks[i]);assert not o%256;banks[i].extend(v);loc[hi]=(i,o,k)
 return blocks,inv,remap,banks,loc,counts
def measure(R,direct,N):
 d,ass=dense_plan(R,direct);r=run_plan(R,direct)
 if r is None:return dict(feasible=False,reason='13-bit per-mask run ordinal overflow')
 art_extra=max(0,math.ceil(N/512)-13);dense_extra=max(0,math.ceil(len(d)/16)-2);available=35-art_extra-dense_extra
 return dict(feasible=len(r[3])<=available,profiles=N,dense_palettes=len(d),dense_extra_banks=dense_extra,art_extra_banks=art_extra,block_banks=len(r[3]),block_available=available,block_records=len(r[0]),run_counts=r[-1].tolist(),reclaimed_banks_remaining=available-len(r[3]),record_logical_bytes=sum(int(x)*(k.bit_count()+1)*2 for k,x in enumerate(r[-1])))
def by(name,q):return name+': .byte '+','.join(str(int(x)&255)for x in q)+'\n'
def pack(B,O,R0,R,C,parent,base_rom,base_columns,floorbuild):
 B=Path(B);O=Path(O);O.mkdir(exist_ok=True,parents=True)
 oldC=np.load(base_columns);base_rom=Path(base_rom).read_bytes();F=Path(floorbuild);N=len(C);K=len(oldC);assert K==7424 and N<=8192 and len(parent)==N and np.array_equal(parent[:K],np.arange(K))
 desc=np.fromfile(B/'desc-bank.bin',np.uint8);slot=np.fromfile(B/'desc-slot.bin',np.uint8);direct=desc>=128
 assert np.array_equal(R[(R0&0xc000)!=0],R0[(R0&0xc000)!=0])
 z=(R0&0xc000)==0;assert np.array_equal(parent[R[z]],R0[z])
 # Keep prior EXACT source geometry profile, all plane selectors and
 # bottom triple. The B wall dictionary has already been qualified to
 # touch native wall art only; new variants preserve all non-wall bytes.
 original=np.load(B/'appearance-training.npz')['columns'];A=np.array(json.load(open(B/'exram-row-tiles.json')))&255;cat=np.where((A>=208)&(A<216),2,np.where((A>=216)&(A<224),1,3));c0=cat[np.arange(18)[None,:],original&63][parent];assert np.array_equal(C[c0!=3],oldC[parent][c0!=3])and np.array_equal(C[:,15:],oldC[parent,15:])
 d,ass=dense_plan(R,direct);r=run_plan(R,direct);report=measure(R,direct,N);assert report['feasible'],report
 blocks,inv,remap,banks,loc,counts=r
 for f in B.iterdir():
  if f.is_file()and f.name not in ('game.o','game.map','game.lbl'):(O/f.name).write_bytes(f.read_bytes())
 raw=[bytearray((B/f'raw{i}.bin').read_bytes().ljust(8192,b'\xff'))for i in range(112)]
 assert all(len(x)==8192 for x in raw)
 # Allocate extra art and dense palettes from exact reclaimed block
 # capacity, preserving all original immutable gate/phase/AI bank addresses.
 available=list(range(71,106));artbanks=list(range(106,119));nart=math.ceil(N/512)
 while len(artbanks)<nart:artbanks.append(available.pop())
 densebanks=[24,25]
 while len(densebanks)<math.ceil(len(d)/16):densebanks.append(available.pop())
 assert len(banks)<=len(available)
 for b in available:raw[b-14]=bytearray(b'\xff'*8192)
 for j,v in enumerate(banks):raw[available[j]-14][:len(v)]=v
 Bank=np.full(256,255,np.uint8);Page=np.zeros(256,np.uint8);Kinds=np.zeros(256,np.uint8)
 for hi,(j,o,k)in loc.items():Bank[hi]=128+available[j];Page[hi]=128+o//256;Kinds[hi]=k
 refs=0
 for j,i in enumerate(np.flatnonzero(~direct)):
  off=int(slot[i])*128;b=int(desc[i])-14
  v=remap[inv[j]];raw[b][off:off+128]=v.tobytes();refs+=len(v)
  # Verify actual run bytes decode the intended 4 ray words.
  for h,k0 in enumerate(v):
   bid=int(k0);hi=bid>>8;lo=bid&255;bb,o,m=loc[hi];n=m.bit_count()+1
   q=np.frombuffer(raw[available[bb]-14],'<u2',count=n,offset=o+lo*n*2)
   t=[q[0]];k=0
   for x in range(3):k+=bool(m>>x&1);t.append(q[k])
   assert np.array_equal(t,R[i,h*4:h*4+4])
 # Dense physical row positions remain untouched. Rebuild only each
 # palette and the byte-local index. Exact source states round trip.
 for b in densebanks:raw[b-14]=bytearray(b'\xff'*8192)
 DB=[];DP=[]
 for j,pal in enumerate(d):
  b=densebanks[j//16];o=(j%16)*512;v=np.zeros(256,np.uint16);v[:len(pal)]=pal
  raw[b-14][o:o+256]=(v&255).astype(np.uint8).tobytes();raw[b-14][o+256:o+512]=(v>>8).astype(np.uint8).tobytes();DB.append(b);DP.append(160+(j%16)*2)
 dg=np.zeros(320,np.uint8)
 for i in np.flatnonzero(direct):
  b=int(desc[i])-128-14;s=int(slot[i]);g=ass[int(i)];dg[b*32+s]=g
  pal=d[g];z=np.searchsorted(pal,R[i]);assert len(pal)<=256 and np.array_equal(pal[z],R[i]);raw[b][s*256:(s+1)*256]=z.astype(np.uint8).tobytes()
 (O/'dense-group.bin').write_bytes(dg.tobytes())
 # Unified 8K column art banks: two 256-entry groups per physical bank.
 # Existing 62 ordinary native CHR patterns/palette bytes untouched.
 art=np.zeros((nart,2,16,256),np.uint8)
 for k,c in enumerate(C):
  j=k//512;h=(k//256)&1;id=k&255;art[j,h,:15,id]=c[:15]
 for j,b in enumerate(artbanks[:nart]):raw[b-14]=bytearray(art[j].tobytes())
 for b in artbanks[nart:]:raw[b-14]=bytearray(b'\xff'*8192)
 # Existing V31G/B physical bottom triples only use IDs 0..181.
 # Every profile keeps its original exact shared triple; all three
 # aligned pages now reside in already-unused fixed PRG space.
 outer=16+4*8192;oldidx=np.frombuffer(base_rom[outer:outer+K],np.uint8);oldmeta=np.fromfile(B/'free-art1.bin',np.uint8);s=(B/'region.inc').read_text();oldbottom=int(re.search(r'BOTTOMBASE=(\d+)',s)[1]);bot=base_rom[outer+oldbottom:outer+oldbottom+768];count=int(oldidx.max())+1;assert count==182 and len(bot)==768
 (O/'free-art0.bin').write_bytes(oldidx[parent].tobytes().ljust(8192,b'\xff'));(O/'free-art1.bin').write_bytes(oldmeta[:K][parent].tobytes().ljust(8192,b'\xff'))
 for q in range(3):(O/f'bottom{q}.bin').write_bytes(bot[q*256:q*256+count])
 # Actual accepted G floor and optional explicitly selected wall tile
 # patterns from the supplied base ROM; no original art is reloaded.
 (O/'tiles-exram-hud.chr').write_bytes(base_rom[16+1048576:])
 for j,v in enumerate(raw):(O/f'raw{j}.bin').write_bytes(v)
 for name,arr in [('blockBank',Bank),('blockPage',Page),('denseBanks',DB),('densePages',DP)]:
  s=re.sub(r'^'+name+r':.*\n',by(name,arr),s,flags=re.M)
 s=re.sub(r'^BOTTOMBASE=\d+',f'BOTTOMBASE={N}',s,flags=re.M)
 for q in range(2):
  v=np.load(F/'newAP.npy')[q];label=f'exFloorApply{16+q}';body=label+':\n'+''.join('.byte '+','.join(str(int(x))for x in v[i:i+16])+'\n'for i in range(0,256,16));s=re.sub(r'^'+label+r':\s*\n(?:\s*\.byte[^\n]+\n){16}',lambda m:body,s,flags=re.M)
 artmap=[artbanks[min(j//2,len(artbanks)-1)]for j in range(32)]
 s=re.sub(r'^appearanceBank:.*\n',by('appearanceBank',artmap),s,flags=re.M)
 (O/'region.inc').write_text(s)
 dec='@blockJumpLo: .byte '+','.join(f'<@decode{int(k)}'for k in Kinds)+'\n'
 dec+='@blockJumpHi: .byte '+','.join(f'>@decode{int(k)}'for k in Kinds)+'\n'
 for k in range(8):
  nr=k.bit_count()+1;z=nr*2;dec+=f'@decode{k}:\n ldy blockRecordLo\n lda blockOffset{z}Lo,y\n sta spanRead\n lda spanRead+1\n clc\n adc blockOffset{z}Hi,y\n sta spanRead+1\n ldy #0\n';startCol=0
  for j in range(4):
   if j==3 or k>>j&1:
    dec+=' lda (spanRead),y\n'
    for m in range(startCol,j+1):dec+=f' sta blockCacheLo+{m},x\n'
    dec+=' iny\n lda (spanRead),y\n'
    for m in range(startCol,j+1):dec+=f' sta blockCacheHi+{m},x\n'
    if j<3:dec+=' iny\n'
    startCol=j+1
  dec+=' jmp @blockDecoded\n'
 (O/'run-decode.inc').write_text(dec)
 original=np.load(B/'appearance-training.npz');np.savez_compressed(O/'appearance-training.npz',cells=original['cells'],angle_apps=original['angle_apps'],columns=C);np.save(O/'geometry-parent.npy',parent);np.save(O/'raw-state-rows.npy',R)
 report.update(actual_state_rows_verified=int(R.size),direct_palettes_verified=len(ass),compressed_refs_verified=refs,retargeted_direct_rays=int((R!=R0).sum()),parent_geometry_exact=True,category_floor_bottom_exact=True,gate_phase_record_bytes_unchanged=True,actual_art_physical_banks=artbanks[:nart],actual_dense_banks=densebanks,actual_block_banks=available[:len(banks)],bottom_base=N,fixed_bottom_CPU_pages=[0xfd00,0xfe00,0xff00],fixed_bottom_used_entries=count,expanded_prior_parent=True,same_CHR_sha256=hashlib.sha256((O/'tiles-exram-hud.chr').read_bytes()).hexdigest())
 (O/'world-material-packing.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('selection');p.add_argument('out');p.add_argument('base_rom');p.add_argument('base_columns');p.add_argument('floorbuild');a=p.parse_args();D=np.load(a.selection);pack(a.base,a.out,D['original_states'],D['states'],D['columns'],D['parent'],a.base_rom,a.base_columns,a.floorbuild)
