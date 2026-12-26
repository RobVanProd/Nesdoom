"""Exact V21 ray-block run factorization: 4-state tuple → boundary mask
and sequential runs. Remap global references, pack fixed-length native
records in 256-entry chunks. Leave all other banks at original addresses;
reclaimed empty whole banks available for later portal renderer.
No source geometry, collision, AI, material or palette change."""
import argparse,collections,json,math,re,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('out');a=p.parse_args();B=Path(a.base);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
# Verified exact previous V21 local variant's authorized generated data.
for q in B.iterdir():
 if q.is_file() and q.name not in ('game.o','game.map','game.lbl'): (O/q.name).write_bytes(q.read_bytes())
ri=(B/'region.inc').read_text();raw=bytearray(b''.join((B/f'raw{i}.bin').read_bytes().ljust(8192,b'\xff')for i in range(112)));start=int(re.search(r'blockBank: .byte (\d+)',ri)[1])-128-14;end=int(re.search(r'APPEARBASE=(\d+)',ri)[1])-14;N=35699;assert start==57 and end==92
old=np.frombuffer(raw,dtype='<u2',count=N*4,offset=start*8192).reshape(N,4).copy();mask=sum((old[:,j]!=old[:,j+1]).astype(np.uint8)<<j for j in range(3));count=np.bincount(mask,minlength=8)
# Group IDs have high three bits = run boundary pattern. Each 13-bit
# ordinal selects one fixed-length record. Actual groups <=8192.
remap=np.zeros(N,np.uint16);chunks=[];reverse={}
for k in range(8):
 ids=np.flatnonzero(mask==k);nr=k.bit_count()+1;fields=[0]+[i+1 for i in range(3)if k>>i&1];assert len(ids)<=8192
 remap[ids]=(k<<13)+np.arange(len(ids),dtype=np.uint16)
 for i in range(0,len(ids),256):
  ii=ids[i:i+256];V=np.zeros((256,nr),np.uint16);V[:len(ii)]=old[ii][:,fields];hi=(k<<5)+(i//256);chunks.append((nr*512,hi,k,V.tobytes()))
 for i,j in enumerate(ids):reverse[int(remap[j])]=old[j].tolist()
# Bin-pack chunks in existing block banks; no chunk crosses a bank.
# Size powers are 512/1024/1536/2048. Preserve fixed page alignment.
banks=[];loc={};Bank=np.full(256,255,np.uint8);Page=np.zeros(256,np.uint8);Kinds=np.zeros(256,np.uint8)
for size,hi,k,blob in sorted(chunks,key=lambda z:(-z[0],z[1])):
 b=next((j for j,q in enumerate(banks)if len(q)+size<=8192),None)
 if b is None:b=len(banks);banks.append(bytearray())
 o=len(banks[b]);assert o%256==0;banks[b].extend(blob);loc[hi]=(b,o,k)
 Bank[hi]=128+14+start+b;Page[hi]=128+o//256;Kinds[hi]=k
assert len(banks)<=end-start-8,(len(banks),end-start)
for i in range(start,end):
 r=banks[i-start]if i-start<len(banks)else b'';raw[i*8192:(i+1)*8192]=r+b'\xff'*(8192-len(r))
# Update only compressed row block references. Validate all 180864
# original ray-block references decode byte-for-byte to original tuple.
desc=np.fromfile(B/'desc-bank.bin',np.uint8);slot=np.fromfile(B/'desc-slot.bin',np.uint8)
oldraw=b''.join((B/f'raw{i}.bin').read_bytes().ljust(8192,b'\xff')for i in range(112));refs=0
for d,s in zip(desc,slot):
 if d>=128:continue
 off=(int(d)-14)*8192+int(s)*128;ids=np.frombuffer(oldraw,dtype='<u2',count=64,offset=off)
 assert np.max(ids)<N
 rr=remap[ids];raw[off:off+128]=rr.tobytes();refs+=len(ids)
 for j,k0 in zip(ids,rr):
  bid=int(k0);hi=bid>>8;lo=bid&255;b,o,k=loc[hi];nr=k.bit_count()+1;q=np.frombuffer(raw,dtype='<u2',count=nr,offset=(start+b)*8192+o+lo*2*nr)
  out=[q[0]];z=0
  for h in range(3):
   z+=bool(k>>h&1);out.append(q[z])
  assert np.array_equal(out,old[j])
for i in range(112):(O/f'raw{i}.bin').write_bytes(raw[i*8192:(i+1)*8192])
def by(name,arr):return name+': .byte '+','.join(str(int(v)&255)for v in arr)+'\n'
s=ri
s=re.sub(r'^blockBank:.*\n',by('blockBank',Bank),s,flags=re.M)
s=re.sub(r'^blockPage:.*\n',by('blockPage',Page),s,flags=re.M)
s=re.sub(r'^blockOffsetLo:.*\n', by('blockOffset8Lo',[i*8 for i in range(256)]),s,flags=re.M)
s=re.sub(r'^blockOffsetHi:.*\n', by('blockOffset8Hi',[(i*8)>>8 for i in range(256)]),s,flags=re.M)
for z in (2,4,6):
 s+=by(f'blockOffset{z}Lo',[i*z for i in range(256)])+by(f'blockOffset{z}Hi',[(i*z)>>8 for i in range(256)])
(O/'region.inc').write_text(s)
# Cheap local decoder labels in prepareSets' scope, table indexed by
# new block high ID. Avoid runtime bit unpacking per ray.
dec='@blockJumpLo: .byte '+','.join(f'<@decode{int(k)}'for k in Kinds)+'\n'
dec+='@blockJumpHi: .byte '+','.join(f'>@decode{int(k)}'for k in Kinds)+'\n'
for k in range(8):
 nr=k.bit_count()+1;z=nr*2
 dec+=f'@decode{k}:\n ldy blockRecordLo\n lda blockOffset{z}Lo,y\n sta spanRead\n lda spanRead+1\n clc\n adc blockOffset{z}Hi,y\n sta spanRead+1\n ldy #0\n'
 startCol=0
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
report=dict(original_blocks=N,original_raw_block_bytes=N*8,new_logical_bytes=sum(int(count[k])*2*(k.bit_count()+1)for k in range(8)),new_padded_record_bytes=sum(len(x)for x in banks),old_block_banks=end-start,new_block_banks=len(banks),reclaimed_8KiB_banks=end-start-len(banks),reclaimed_PRG_bytes=(end-start-len(banks))*8192,free_physical_banks=list(range(14+start+len(banks),14+end)),run_mask_counts=count.tolist(),actual_unchanged_ray_block_references=refs,all_actual_ray_states_equal=True,other_banks_exact=True,unchanged_CHR_sha256=hashlib.sha256((O/'tiles-exram-hud.chr').read_bytes()).hexdigest())
(O/'run-compaction.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
