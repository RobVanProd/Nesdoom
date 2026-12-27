"""Reversible source-only native V34 prototype patch of immutable V31G.
Reclaims only old renderer cache banks 14..105, replaces render/expand
calls and PPU scene upload. Original physics, controls, door interaction,
actor/pickup logic, floor phase update, CHR, HUD/title and mapper kept.
Explicit bounded relocated spawn; matching G control has exact same
spawn. Main/full playable V31G not changed.
"""
import argparse,json,hashlib,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('parent');p.add_argument('data');p.add_argument('labels');p.add_argument('out');p.add_argument('--cold-bank',type=int,default=-1);p.add_argument('--spawn-x',type=int,default=72);p.add_argument('--spawn-y',type=int,default=14);p.add_argument('--spawn-fx',type=int,default=128);p.add_argument('--spawn-fy',type=int,default=128);p.add_argument('--yaw',type=int,default=0);a=p.parse_args();D=Path(a.data);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
R=Path(a.parent).read_bytes();assert hashlib.sha256(R).hexdigest()=='cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c'
labels={}
for l in Path(a.labels).read_text().splitlines():
 k,v,n=l.split();labels[n.strip('.')]=int(v,16)
need={'getfloor':0xc3b5,'loadSpan':0xc5df,'render':0xcd42,'expand':0xcf0f,'switch':0xc1c1,'fresh':0xc202,'vwrite_scene':0x8038,'vwrite_status':0x9e99,'vwrite_titleScene':0x9e63}
assert all(labels[k]==v for k,v in need.items()),labels
F=16+126*8192;G=bytearray(R)
# Exact source original spawn code, replace only immediate values;
# control preserves every original art/physics byte otherwise.
sig=bytes([0xa9,58,0x85,10,0xa9,0,0x85,11,0xa9,50,0x85,12,0xa9,0,0x85,13,0xa9,192,0x85,14])
i=R.find(sig,F,F+16384);assert i>=0
for j,new in enumerate((a.spawn_x,a.spawn_fx,a.spawn_y,a.spawn_fy,a.yaw)):G[i+4*j+1]=new
(O/'control.nes').write_bytes(G);Q=bytearray(G);rec=json.load(open(D/'layout.json'));cb=rec['codebank']
for b in rec['allocated_banks']:
 assert 14<=b<119
 data=(D/'renderer.bin').read_bytes()if b==cb else(D/f'bank-{b:03d}.bin').read_bytes()
 assert len(data)==8192;Q[16+b*8192:16+(b+1)*8192]=data
# Original loop JSR render and JSR expand followed by proof markers.
sigR=bytes([0x20,labels['render']&255,labels['render']>>8,0xa9,7,0x85,0x4a]);sigE=bytes([0x20,labels['expand']&255,labels['expand']>>8,0xa9,8,0x85,0x4a])
ir=Q.find(sigR,F,F+16384);ie=Q.find(sigE,F,F+16384);assert ir>=0 and ie>=0
stubaddr=0xfd00
def jsr(k):v=labels[k];return [0x20,v&255,v>>8]
# Preserve AI/source cell/pickup lookup, NOT prepareSets/old ray decode.
if a.cold_bank>=0:
 # Physical x/y/door exact equality selects warm angle cache. Cold
 # translation/door/reset uses the simpler native direct calculation.
 # Each bank executes ordinary 6502 code at the same $8000 entry.
 q=bytearray(jsr('getfloor')+jsr('loadSpan'));branches=[]
 for addr,old,absold in [(0x0a,0xf1,False),(0x0c,0xf2,False),(0x0b,0x0496,True),(0x0d,0x0497,True),(0x12,0xf4,False)]:
  q.extend((0xa5,addr));q.extend((0xcd,old&255,old>>8)if absold else(0xc5,old));q.extend((0xd0,0));branches.append(len(q)-1)
 q.extend((0xa9,0x80|cb,0xd0,2));cold=len(q);q.extend((0xa9,0x80|a.cold_bank));q.extend((0x8d,0x14,0x51,0x20,0,0x80,0x60,0x60))
 for i in branches:q[i]=cold-i-1
 stub=bytes(q)
else:stub=bytes(jsr('getfloor')+jsr('loadSpan')+[0xa9,0x80|cb,0x8d,0x14,0x51,0x20,0,0x80,0x60,0x60])
off=F+stubaddr-0xc000;assert R[off:off+len(stub)]==b'\xff'*len(stub)
Q[off:off+len(stub)]=stub;Q[ir+1:ir+3]=stubaddr.to_bytes(2,'little');Q[ie+1:ie+3]=(stubaddr+len(stub)-1).to_bytes(2,'little')
# Direct actual ExRAM selector publication replaces the old 32 profile
# table uploads. Same genuine PPU forced-blank timing and HUD/status.
# Old original title branch retained at exact address.
near_off=16+8*8192+labels['vwrite_floorOnly']-0x8000;assert R[near_off:near_off+2]==bytes.fromhex('a5f5');assert R[near_off+4]==0x4c;floorNear=int.from_bytes(R[near_off+5:near_off+7],'little')
top=json.load(open(D/'top-bank.json'))
src=['.setcpu "6502"','.segment "CODE"',' lda $06',' bne :+',f' jmp ${labels["vwrite_titleScene"]:04x}',': lda #$28',' sta $0625',' lda #$c0',' sta $068d',' lda #2',' sta $5104',' lda $8e',' bne :+',' jmp floorNear',': lda #$ff',' sta $90']
# One single exact upper-strip dictionary ID per column. Native
# dirty comparison performed during logic; direct banked ROM loads
# to ExRAM during original atomic forced-blank publication.
for c in range(32):
 src.extend([f' lda ${0xa0+c:04x}',f' bne dirty{c}',f' jmp done{c}',f'dirty{c}:',f' ldy ${0x580+c:04x}',' lda topBank,y',' cmp $90',f' beq bank{c}',' sta $90',' ora #$80',' sta $5115',f'bank{c}:',f' ldx ${0x540+c:04x}',' tya',' and #1',f' bne upper{c}'])
 for row in range(15):src.extend([f' lda ${0xA000+row*256:04x},x',f' sta ${0x5c60+row*32+c:04x}'])
 src.extend([f' jmp done{c}',f'upper{c}:'])
 for row in range(15):src.extend([f' lda ${0xB000+row*256:04x},x',f' sta ${0x5c60+row*32+c:04x}'])
 src.append(f'done{c}:')
for c in range(32):src.extend([f' lda ${0x4a0+c:04x}',f' sta ${0x5e40+c:04x}'])
src.append('floorNear:')
for row in (16,17):
 adr=0x4a0+32*(row-15)
 for c in range(32):src.extend([f' lda ${adr+c:04x}',f' sta ${0x5c60+row*32+c:04x}'])
src.append(' jsr $fe60');src.append(f' jmp ${labels["vwrite_status"]:04x}')
src+=['topBank:', ' .byte '+','.join(f'${x:02x}'for x in top)]
(O/'upload.s').write_text('\n'.join(src)+'\n');(O/'upload.cfg').write_text(f'MEMORY {{ B: start=${labels["vwrite_scene"]:04x},size=$1E20,file=%O; }}\nSEGMENTS {{ CODE: load=B,type=ro; }}\n')
subprocess.run(['ca65',str(O/'upload.s'),'-o',str(O/'upload.o')],check=True);subprocess.run(['ld65','-C',str(O/'upload.cfg'),str(O/'upload.o'),'-o',str(O/'upload.bin')],check=True)
U=(O/'upload.bin').read_bytes();assert labels['vwrite_scene']+len(U)<labels['vwrite_titleScene']
ui=16+8*8192+labels['vwrite_scene']-0x8000;assert R[ui:ui+2]==bytes([0xa5,6]);Q[ui:ui+len(U)]=U
# Emulator sprite/gun/HUD CHR and source physics/use/pickup/gfx banks
# must stay immutable; original title path unchanged.
assert Q[16+1048576:]==R[16+1048576:]
for b in [0,1,2,3,4,5,6,7,9,10,11,12,13,119,120,121,122,123,124,125]:
 assert Q[16+b*8192:16+(b+1)*8192]==R[16+b*8192:16+(b+1)*8192],b
(O/'segment.nes').write_bytes(Q)
out=dict(control_sha256=hashlib.sha256(G).hexdigest(),candidate_sha256=hashlib.sha256(Q).hexdigest(),parent_sha256=hashlib.sha256(R).hexdigest(),spawn=[a.spawn_x,a.spawn_fx,a.spawn_y,a.spawn_fy,a.yaw],render_call_CPU=hex(ir-F+0xc000),expand_call_CPU=hex(ie-F+0xc000),source_renderer_stub=hex(stubaddr),actual_native_code_data_banks=rec['allocated_banks'],new_direct_upload_bytes=len(U),same_mapper=True,CHR_exact=True,physics_use_pickup_and_actor_source_banks_exact=True,main_not_changed=True,bounded_first_gate_only=True,old_geometry_decode_and_expand_bypassed=True,direct_shared_full_column_dirty_publication=True,midrender_ExRAM_writes=False,cold_physical_pose_bank=a.cold_bank)
(O/'ROM.json').write_text(json.dumps(out,indent=2));print(out)
