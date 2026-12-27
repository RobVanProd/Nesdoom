"""Build a real passive-MMC5 shadow arithmetic probe by inserting code in
an actually unused physical PRG bank and a tiny fixed tail trampoline.
Only one original JSR operand changes, plus unused code/data ranges.
Original art, geometry rows, collision, source gameplay and CHR unchanged.
"""
import argparse,json,hashlib,subprocess
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('parent');p.add_argument('source_txt');p.add_argument('out');p.add_argument('--cols',type=int,choices=(1,4,8,32),required=True);p.add_argument('--line',type=int,default=367);a=p.parse_args();O=Path(a.out);O.mkdir(parents=True,exist_ok=True);P=Path(a.parent).read_bytes();assert len(P)==1310736
f=open(a.source_txt);nt,nl,ns,*_=map(int,f.readline().split());T=np.array([list(map(int,f.readline().split()))for _ in range(nt)]);L=np.array([list(map(int,f.readline().split()))for _ in range(nl)]);S=np.array([list(map(int,f.readline().split()))for _ in range(ns)]);line=L[a.line];assert line[1]==line[3] and line[2]>line[0] and T[S[line[5],4],0]==256
normal=-2016-int(line[1]);tangent=800+int(line[0])-int(S[line[5],0])
(Path(O/'config.inc')).write_text(f'PROBECOLS={a.cols}\nNORMAL={normal}\nTANGENT={tangent}\n')
def asmdata(name,ar):
 s=name+':\n'
 for i in range(0,len(ar),32):s+=' .byte '+','.join(f'${int(j)&255:02x}'for j in ar[i:i+32])+'\n'
 return s
x=np.arange(512,dtype=np.int32);q=(x*x)//4;qr=((255-x)**2)//4
# True perspective screen-column center heading rounded to quarter of
# native angular tick. This is arithmetic coeffs, not pose/scene pictures.
theta=np.arctan((np.arange(32)*8+4.5-128)/192.)*256/(2*np.pi);qoff=np.rint(theta*4).astype(int);ia=qoff//4;fp=qoff%4
sl=[]
for phase in range(4):
 h=(np.arange(256)+phase/4)*2*np.pi/256
 v=np.divide(np.cos(h),np.sin(h),out=np.full(256,1000.),where=abs(np.sin(h))>1e-12);z=np.rint(64*v).astype(int);z[(z< -127)|(z>127)]=-128;sl.extend(z.tolist())
b=''
coeff=np.arange(256,dtype=np.int32);coeff=np.where(coeff>=128,coeff-256,coeff)
for k,v in [('coarseTable',((np.arange(32)[:,None]*16*coeff[None,:])//64).ravel()),('fineTable',((np.arange(16)[:,None]*coeff[None,:])//64).ravel()),('slopes',sl),('slopePage',fp),('slopeAngle',ia)]: b+=asmdata(k,v)
(O/'tables.inc').write_text(b)
(O/'probe.cfg').write_text('MEMORY { B: start=$8000,size=$4000,file=%O,fill=yes,fillval=$ff; }\nSEGMENTS { CODE: load=B,type=ro,align=$100; }\n')
src=Path(__file__).with_name('native_lookup.s').resolve()
subprocess.run(['ca65','-I',str(O.resolve()),str(src),'-o',str(O/'probe.o'),'-l',str(O/'probe.lst')],check=True)
subprocess.run(['ld65','-C',str(O/'probe.cfg'),str(O/'probe.o'),'-m',str(O/'probe.map'),'-o',str(O/'probe.bin')],check=True)
probe=(O/'probe.bin').read_bytes();assert len(probe)==16384
# Locate unchanged game renderer call and switch routine by native
# code signatures, no handwaving about link addresses.
F=16+126*8192;fix=P[F:F+16384];sig=bytes.fromhex('a907854aa20120')
pos=fix.find(sig);assert pos>3 and fix.find(sig,pos+1)==-1 and fix[pos-3]==0x20
render=int.from_bytes(fix[pos-2:pos],'little');switch=int.from_bytes(fix[pos+7:pos+9],'little')
assert 0xc000<=render<0xf000 and 0xc000<=switch<0xf000 and fix[switch-0xc000:switch-0xc000+5]==bytes.fromhex('8a0a09808d'),(hex(switch),fix[switch-0xc000:switch-0xc000+5].hex())
bank=101;off=16+bank*8192;assert P[off:off+16384]==b'\xff'*16384
Q=bytearray(P);Q[off:off+16384]=probe;ad=0xfd00;stub=bytes([0xa9,0x80|bank,0x8d,0x14,0x51,0xa9,0x80|(bank+1),0x8d,0x15,0x51,0x20,0,0x80,0xa2,3,0x20,switch&255,switch>>8,0x4c,render&255,render>>8]);i=F+ad-0xc000;assert P[i:i+len(stub)]==b'\xff'*len(stub)
Q[i:i+len(stub)]=stub;Q[F+pos-2:F+pos]=ad.to_bytes(2,'little')
(O/'probe.nes').write_bytes(Q)
j=dict(cols=a.cols,physical_line=a.line,world_endpoints=line[:4].tolist(),normal_gridY=normal,tangent_gridX=tangent,source_width=256,probe_bank=[bank,bank+1],probe_code_segment='8000..BFFF',renderer_cpu_address=hex(render),switch_cpu_address=hex(switch),call_operand_address=hex(0xc000+pos-2),fixed_trampoline_address=hex(ad),fixed_trampoline_bytes=len(stub),rom_sha256=hashlib.sha256(Q).hexdigest(),parent_sha256=hashlib.sha256(P).hexdigest(),slope_bits=6,angle_quarter_tick=True,real_player_position_integer_world_units=True,finite_true_normal_distance_max=511,far_fold_explicit=True,factored_lookup_U_error_bound=1,original_art_physics_gameplay_bytes_unchanged=True,actual_visibility_free_one_fixed_line_probe=True,slope_invalid_sentinel=128,probe_output_ram='0626..062F')
(O/'probe.json').write_text(json.dumps(j,indent=2));print(j)
