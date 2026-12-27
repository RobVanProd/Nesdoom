"""Pack shared world-conditioned full native tile-column vocabulary
for ordinary MMC5 extended attributes. No full view cache; live
source primary U/depth indexes each physical visibility recipe.
Two upper-15-row groups/8KiB bank, bottom triples separate. Geometry
run records hold direct physical recipe address (16-byte aligned),
not an extra program-directory lookup. The multiplier/log-depth
algorithm eliminates the prior 128KiB projection distance table.
"""
import argparse,collections,json,math,struct
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('paths');p.add_argument('v35data');p.add_argument('study');p.add_argument('vocab');p.add_argument('out');a=p.parse_args();D=Path(a.v35data);S=Path(a.study);V=Path(a.vocab);O=Path(a.out);O.mkdir(parents=True,exist_ok=True);L=json.load(open(D/'layout.json'));VR=json.load(open(V/'vocabulary.json'));C=np.load(V/'columns.npy');R=np.load(V/'recipes.npy');M=np.load(V/'recipe-map.npy');F=L['faces'];T=np.load(S/'math-tables.npz');phaseBits=int(VR['primary_phase_bits']);
sp=np.fromfile(a.paths+'-span-index.bin',np.uint16).reshape(384,2,512,4)[:,:,:,2];f=open(a.paths+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(k*2),'<u2').astype(int).tolist())
selected=sorted(set(sp.ravel()));fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))};ids={};unique={}
for i in selected:
 q=P[i];z=[]
 for k,e in zip(q[::2],q[1::2]):z.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(q)==2 and z[-1]<128 and z[0]==18:ids[i]=z[-1]
 else:ids[i]=unique.setdefault(bytes(z),len(unique)+256)
codebank=14;constbank=15;alloc=16;banks={};payload=collections.Counter();buf=np.full(8192,255,np.uint8);used=0
# Direct full native strip publication: each 8K bank hosts two 4K
# groups. Lower 8-bit column ID selects a shared 15-tile column;
# the PPU fetches actual 8x8 tiles and ExRAM per-tile palette/bank.
ng=(len(C)+255)//256;topbank=[]
for j in range((ng+1)//2):
 z=np.full(8192,255,np.uint8)
 for h in range(2):
  k=2*j+h
  if k>=ng:break
  topbank.append(alloc);q=C[k*256:(k+1)*256]
  for r in range(15):z[h*4096+r*256:h*4096+r*256+len(q)]=q[:,r]
 banks[alloc]=z;alloc+=1
payload['upper_direct_strips']=len(C)*15
# Bottom triple selector banks, 10 groups in a physical 8K bank. No
# dictionary lookup and no materialization of the upper tile rows.
bottomBank=[];bottomPage=[]
for j in range((ng+9)//10):
 z=np.full(8192,255,np.uint8)
 for h in range(10):
  k=j*10+h
  if k>=ng:break
  bottomBank.append(alloc);bottomPage.append(0xa0+3*h);q=C[k*256:(k+1)*256]
  for r in range(3):z[(h*3+r)*256:(h*3+r)*256+len(q)]=q[:,15+r]
 banks[alloc]=z;alloc+=1
payload['bottom_direct_triples']=len(C)*3
# Direct recipe record: [primary face, minDepth*16,maxDepth*16,
# phase shift,count (0=256), floor mask], then low and high column IDs.
# Align 16 bytes, encode physical record bank and 9-bit slot in 16 bits.
def allocate(q,kind,align=1):
 global alloc,buf,used
 q=np.frombuffer(q,np.uint8)if isinstance(q,bytes)else np.asarray(q,np.uint8)
 at=(used+align-1)//align*align
 if at+len(q)>8192:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0;at=0
 assert len(q)<=8192;buf[at:at+len(q)]=q;used=at+len(q);payload[kind]+=len(q);return alloc,at
def flush():
 global alloc,buf,used
 if used:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
refs={};record_unique={};recipe_refs=[]
for rid,fi,lo,hi,off,n in R:
 rid,fi,lo,hi,off,n=map(int,(rid,fi,lo,hi,off,n));q=M[off:off+n];shift=0 if rid<256 else 4-phaseBits;mask=int(C[q[0],18]);assert np.all(C[q,18]==mask)
 assert (n==(hi-lo+1)*(16>>shift) and fi<255)or(fi==255 and n==1),(rid,fi,lo,hi,n)
 z=bytes([fi,lo*16,hi*16,shift,n&255,mask])+bytes((q&255).astype(np.uint8))+bytes((q>>8).astype(np.uint8))
 if z not in record_unique:record_unique[z]=allocate(z,'direct_recipe_records',16)
 b,o=record_unique[z];slot=o//16;ref=(b*2+(slot>>8))*256+(slot&255);assert ref<65536;refs[rid]=ref;recipe_refs.append([rid,ref])
flush()
# Geometry-only 8u anchor angular RLE, direct recipe pointers rather
# than source material or screen-image state. Every native wall profile
# is still evaluated at the actual current subcell and heading.
raw=np.array([refs[ids[int(i)]]for i in sp.ravel()],np.uint16).reshape(-1,256);rledict={};ptrs=[];runcount=0
for v in raw:
 ends=np.r_[np.flatnonzero(np.diff(v)!=0),255];header=[16+3*int(np.searchsorted(ends,x))for x in range(0,256,16)];rr=[]
 for e in ends:k=int(v[e]);rr.extend((int(e),k&255,k>>8))
 q=bytes(header+rr);assert len(q)<256
 if q not in rledict:rledict[q]=allocate(q,'physical_path_rle');runcount+=len(ends)
 ptrs.append(rledict[q])
flush();adirbank=alloc;z=np.full(8192,255,np.uint8)
for i,(b,o)in enumerate(ptrs):z[i]=b;z[1536+i]=o&255;z[3072+i]=0xa0+(o>>8)
banks[alloc]=z;alloc+=1;payload['angle_directory']=len(ptrs)*3
# Physical line-local transforms, per actual source cell. Preserve same
# integer native source direction and exact signed source U origin.
cptr=[]
for py in range(13,17):
 for px in range(71,77):
  x=-800+px*32+16;y=-2016-py*32-16;q=[]
  for w in F:
   delta=np.array([x-w['ax'],-(y-w['ay'])]);n0=int(round(delta@w['n']));t0=int(round(delta@w['t']))+w['offset'];q.extend((n0&255,n0>>8&255,t0&255,t0>>8&255,w['angle']&255,w['angle']>>8,w['ori'],0))
  cptr.append(allocate(q,'physical_cell_transforms'))
flush()
# V35 uses eleven physical line orientations. Reconstruct from its
# own actual geometry face ordering, not a view or render fixture.
ori=[None]*(1+max(w['ori']for w in F))
for w in F:ori[w['ori']]=tuple(w['t'])
const=np.full(8192,255,np.uint8);op=[]
for i,(tx,ty)in enumerate(ori):
 n=np.array([-ty,tx]);d=np.arange(32)-16;z=np.r_[np.rint(d*n[0]),np.rint(d*n[1]),np.rint(d*tx),np.rint(d*ty)].astype(int)&255;const[i*128:i*128+128]=z;op.append(0xa000+i*128)
banks[constbank]=const
assert max(banks)<119,(len(C),max(banks),payload)
# Compact hardware math data reside in low code bank, no switching.
def asm(n,z):
 z=np.asarray(z).ravel();return n+':\n'+''.join(' .byte '+','.join(f'${int(x)&255:02x}'for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
angles=np.rint(np.arctan((np.arange(32)*8+4.5-128)/192)*512/(2*np.pi)).astype(int);cos=np.cos(np.arctan((np.arange(32)*8+4.5-128)/192));cl=np.rint(16*np.log2(cos)).astype(int);widths=[w['width']for w in F];tan=T['tan'].astype(np.int32)
out=asm('rayHalf',angles)+asm('rayCosLog',cl)+asm('oriLo',[x&255 for x in op])+asm('oriHi',[x>>8 for x in op])+asm('cellBank',[x[0]for x in cptr])+asm('cellLo',[x[1]&255 for x in cptr])+asm('cellHi',[0xa0+(x[1]>>8)for x in cptr])+asm('faceAngle',[w['angle']&255 for w in F])+asm('bottomBank',bottomBank)+asm('bottomPage',bottomPage)
out+=' .align 256,$ff\n'+asm('tanLo',tan&255)+asm('tanHi',(tan>>8)&255)+asm('normalLog',T['normal_log'])+asm('secLog',T['sec_log'])+asm('logDepth',T['depth_band'])+' .align 256,$ff\n'
for w in sorted(set(widths)):out+=asm(f'phaseW{w}',((np.arange(256)&(w-1))*16)//w)
out+='phaseLo:\n .byte '+','.join(f'<phaseW{w}'for w in widths)+'\nphaseHi:\n .byte '+','.join(f'>phaseW{w}'for w in widths)+'\n'
(O/'tables.inc').write_text(out);(O/'config.inc').write_text(f'CODEBANK={codebank}\nCONSTBANK={constbank}\nADIRBANK={adirbank}\nNFACE={len(F)}\nNCOL={len(C)}\n');(O/'top-bank.json').write_text(json.dumps(topbank));(O/'recipe-refs.json').write_text(json.dumps(recipe_refs))
for b,z in banks.items():(O/f'bank-{b:03}.bin').write_bytes(z.tobytes())
report=dict(codebank=codebank,constbank=constbank,adirbank=adirbank,actual_shared_columns=len(C),upper_groups=ng,source_geometry_programs=len(refs),unique_direct_recipe_records=len(record_unique),path_unique_RLE_records=len(rledict),path_RLE_runs=runcount,allocated_banks=sorted([codebank]+list(banks)),allocated_bytes=(len(banks)+1)*8192,payload_bytes=dict(payload),physical_wall_faces=len(F),physical_projection='live signed Q8 via MMC5 actual multiplier + log art-depth',source_only=True,phase_bits=phaseBits,sparse_observed=VR.get('sparse_observed_material_profiles',False),top_bank_count=len(set(topbank)),bottom_bank_count=len(set(bottomBank)),topBank=topbank,bottomBank=bottomBank,bottomPage=bottomPage)
(O/'layout.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k not in ('allocated_banks','topBank','bottomBank','bottomPage')})
