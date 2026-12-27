"""Native physical interval microprogram compiler (real 6502 code).
A000 bank contains source interval-specific code + compact exact map.
Entry sets only immediate immutable physical recipe metadata, and
selected native routine calls shared live physical scalar kernels then
loads actual map bytes by absolute indexed addressing. C000 maps
independent scalar coefficients; no self-modifying code, pose atlas,
or custom mapper. All native program pointers are actual ROM addresses.
"""
import argparse,collections,json,struct,shutil,re
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('compiled');p.add_argument('base');p.add_argument('study');p.add_argument('v35data');p.add_argument('out');p.add_argument('--no-scalar-lut',action='store_true');a=p.parse_args()
Q=Path(a.compiled);D=Path(a.base);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
L=json.load(open(D/'layout.json'));F=json.load(open(Path(a.v35data)/'layout.json'))['faces'];T=np.load(Path(a.study)/'math-tables.npz')['tan'].astype(np.int32)
banks={};payload=collections.Counter();fix=[];top=L['topBank'];bottom=L['bottomBank']
for b in sorted(set(top+bottom)):banks[b]=np.fromfile(D/f'bank-{b:03}.bin',np.uint8)
alloc=58;buf=np.full(8192,255,np.uint8);used=0
def room(n):
 global alloc,buf,used
 if used+n>8192:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
 assert alloc<119
def allocate(z,kind):
 global used
 z=np.frombuffer(z,np.uint8)if isinstance(z,bytes)else np.asarray(z,np.uint8)
 room(len(z));ret=alloc,used;buf[used:used+len(z)]=z;used+=len(z);payload[kind]+=len(z);return ret
def flush():
 global alloc,buf,used
 if used:banks[alloc]=buf;alloc+=1;buf=np.full(8192,255,np.uint8);used=0
def recode(z,addr):
 fi,lo,hi,m,mask,high,n,_=z[:8];n=n or 256;data=z[8:];assert len(data)==n*(1 if high!=255 else 2)
 code=bytearray();rel=[]
 def emit(*s):code.extend(s)
 def imm(a0):emit(0xa9,a0)
 def sta(addr0):
  if addr0<256:emit(0x85,addr0)
  else:emit(0x8d,addr0&255,addr0>>8)
 def setv(a0,addr0):imm(a0);sta(addr0)
 def call(label):emit(0x20,0,0);rel.append((len(code)-2,label))
 setv(m,0x664);setv(mask,0x64d)
 if m&2:setv(lo,0x649);setv(hi,0x64a)
 if m:imm(fi);call('prepareExecFace')
 # Select native routine pointer, exact direct absolute map operands.
 loc=len(code);setv(0,0x31);setv(0,0x32);emit(0x60)
 select=addr+len(code);code[loc+1]=select&255;code[loc+5]=select>>8
 if m:
  call({1:'sourceIndexU',2:'sourceIndexD',3:'sourceIndexUD'}[m])
  ldloc=len(code);emit(0xb9,0,0);sta(0x650)
  if high==255:hiloc=len(code);emit(0xb9,0,0);sta(0x651)
  else:setv(high,0x651);hiloc=None
  emit(0x60);loaddr=addr+len(code);code[ldloc+1:ldloc+3]=loaddr.to_bytes(2,'little')
  if hiloc is not None:code[hiloc+1:hiloc+3]=(loaddr+n).to_bytes(2,'little')
  code.extend(data)
 else:
  setv(data[0],0x650);setv(high if high<255 else data[n],0x651);emit(0x60)
 return bytes(code),rel
f=open(Q/'records.bin','rb');nrecords=struct.unpack('<I',f.read(4))[0];ptr=[]
for i in range(nrecords):
 k=struct.unpack('<H',f.read(2))[0];z=f.read(k);bcode,rel=recode(z,0xa000);room(len(bcode));b,o=alloc,used
 bcode,rel=recode(z,0xa000+o);assert allocate(bcode,'native_microprograms_and_maps')==(b,o)
 fix.extend((b,o+i,lab)for i,lab in rel);ptr.append((b|128,o&255,0xa0+(o>>8)))
assert f.read()==b''
flush()
V=np.fromfile(Q/'interval-index.bin',np.uint16).reshape(384,2,2,2,128);path=np.empty((384,2,2,2,3),np.uint8);uniq={};runs=0
for j in range(384):
 for d in range(2):
  for h in range(2):
   for q in range(2):
    z=V[j,d,h,q];ends=np.r_[np.flatnonzero(np.diff(z)!=0),127]
    hdr=[8+4*int(np.searchsorted(ends,x))for x in range(0,128,16)];rec=bytes(hdr+[byte for e in ends for byte in (int(e),*ptr[int(z[e])])]);assert len(rec)<256
    if rec not in uniq:uniq[rec]=allocate(rec,'native_compiled_quadrants');runs+=len(ends)
    b,o=uniq[rec];path[j,d,h,q]=[b|128,o&255,0xa0+(o>>8)]
flush();adir=alloc
for h in (0,1):
 z=np.full(8192,255,np.uint8);rows=path[:,:,h,:,:].reshape(-1,3)
 for k in range(3):z[1536*k:1536*(k+1)]=rows[:,k]
 banks[alloc]=z;alloc+=1;payload['quadrant_directory']+=4608
# One independent coefficient bank: 24 page-aligned physical cell
# arrays, plus eleven source orientation offset tables. Each cell
# page stores Nlo, Nhi, Tlo at 0/64/128. Physical position within
# the cell is still computed exactly from live actual coordinates.
coeff=alloc;z=np.full(8192,255,np.uint8)
for j in range(24):
 x=-800+(71+j%6)*32+16;y=-2016-(13+j//6)*32-16
 for i,w in enumerate(F):
  delta=np.array([x-w['ax'],-(y-w['ay'])]);n0=int(round(delta@w['n']));t0=int(round(delta@w['t']))+w['offset'];z[256*j+i]=n0&255;z[256*j+64+i]=n0>>8&255;z[256*j+128+i]=t0&255
ori=[None]*(1+max(w['ori']for w in F))
for w in F:ori[w['ori']]=tuple(w['t'])
for i,(tx,ty) in enumerate(ori):
 n=np.array([-ty,tx]);d=np.arange(32)-16;z[6144+i*128:6144+(i+1)*128]=np.r_[np.rint(d*n[0]),np.rint(d*n[1]),np.rint(d*tx),np.rint(d*ty)].astype(int)&255
banks[alloc]=z;alloc+=1;payload['actual_cell_coefficients']=24*256+len(ori)*128
lut=alloc
q=((np.arange(256,dtype=np.int32)[:,None]*T[None,:]+128)>>8).astype(np.uint8);h=(np.arange(6,dtype=np.int32)[:,None]*T[None,:]).astype(np.uint8)
if not a.no_scalar_lut:
 for i in range(8):banks[alloc]=q[i*32:(i+1)*32].ravel();alloc+=1
 payload['exact_scalar_transfer']=65536
assert alloc<=119,alloc
for b,z in banks.items():(O/f'bank-{b:03}.bin').write_bytes(z.tobytes())
def asm(n,z):
 z=np.asarray(z).ravel();return n+':\n'+''.join(' .byte '+','.join('$%02x'%(int(x)&255)for x in z[k:k+32])+'\n'for k in range(0,len(z),32))
t=(D/'tables.inc').read_text();op=[0xd800+i*128 for i in range(len(ori))]
for name,vals in [('oriLo',[x&255 for x in op]),('oriHi',[x>>8 for x in op]),('cellBank',[coeff]*24),('cellLo',[0]*24),('cellHi',[0xc0+j for j in range(24)])]:
 t=re.sub(r'(?m)^'+name+r':\n(?: .byte [^\n]+\n)+',lambda m:asm(name,vals),t)
t+=asm('faceOri',[w['ori']for w in F])
if not a.no_scalar_lut:t+=' .align 256,$ff\n'+asm('highProduct',h.ravel())
(O/'tables.inc').write_text(t)
(O/'config.inc').write_text(f'CODEBANK=14\nCONSTBANK={coeff}\nADIRBANK={adir}\nNFACE={len(F)}\nNORI={len(ori)}\nNCOL={L["actual_shared_columns"]}\nLUTBASE={lut}\n')
shutil.copyfile(D/'top-bank.json',O/'top-bank.json')
N=dict(L);N.update(adirbank=adir,allocated_banks=sorted([14]+list(banks)),allocated_bytes=(len(banks)+1)*8192,cold_physical_pose_bank=-1,compiled_quadrant_paths=len(uniq),compiled_quadrant_runs=runs,compiled_native_records=nrecords,compiled_payload_bytes=dict(payload),compiled_native_microprograms=True,microprogram_link_relocations=len(fix),independent_C000_window=True,exact_scalar_transfer=not a.no_scalar_lut,coefficient_bank=coeff,scalar_transfer_base=lut if not a.no_scalar_lut else -1)
(O/'layout.json').write_text(json.dumps(N,indent=2));(O/'microprogram-relocations.json').write_text(json.dumps(fix));print('banks',alloc,'allocated',N['allocated_bytes'],'payload',payload,'relocations',len(fix))
