"""Conservative source phase-transition guard. Do not create RGB jumps
for previously identical geometry/profile outputs. For differing
original phase outputs, native wall RGB adjacent jump magnitude must
not exceed old magnitude +5% on either actual core palette. Training
candidate gain breaks rollback ties; no heldout/native route data used
for choosing. This is a bounded rollback control, not continuous UV."""
import argparse,json,re,hashlib,collections,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,'worldmaterial/src');from pack_world import measure
p=argparse.ArgumentParser();p.add_argument('parent_rom');p.add_argument('build');p.add_argument('floor');p.add_argument('proposed');p.add_argument('plane');p.add_argument('out');a=p.parse_args();B=Path(a.build);F=Path(a.floor);S=Path(a.proposed);P=Path(a.plane);O=Path(a.out);O.mkdir(exist_ok=True,parents=True);rom=Path(a.parent_rom).read_bytes();base=np.load(F/'columns.npy');N=len(base);d=np.load(S/'selection.npz');C=d['columns'];parents=d['parent'];q=json.load(open(S/'patch-material-selection.json'));R=d['states'];oldC=np.load(B/'appearance-training.npz')['columns'];kk=np.array(json.load(open(B/'exram-row-tiles.json')))&255;K=np.where((kk>=208)&(kk<216),2,np.where((kk>=216)&(kk<224),1,3));CAT=K[np.arange(18)[None,:],oldC&63];s=(B/'region.inc').read_text();banks=np.array([int(x)for x in re.search(r'^patchBank: .byte (.*)$',s,re.M)[1].split(',')]);pages=np.array([int(x)for x in re.search(r'^patchPage: .byte (.*)$',s,re.M)[1].split(',')]);groups=len(banks)*256*5;prior=np.zeros(groups,np.int32);off=np.zeros((groups,2),np.int32)
for i in range(groups):
 ptr,ph=divmod(i,5);g,lo=divmod(ptr,256);pos=16+(int(banks[g])&127)*8192+(int(pages[g])-128)*256+ph*256+lo;off[i]=(pos,pos+5*256);prior[i]=rom[pos]+256*(rom[pos+5*256]&31)
current=prior.copy();records={}
for z in q['phase_output_retargets']:
 i=z['slot']*5+z['phase'];assert parents[z['new_profile']]==prior[i];current[i]=z['new_profile'];records[i]=z
P0=['000000','561d00','994e00','ea9e22','000000','4f4f4f','333500','388700','000000','002a88','155fd9','64b0ff','000000','4f4f4f','666666','ffffff'];P1=['101010','621600','ac4014','ff9638','101010','585858','442400','586400','101010','00268e','205cdc','4ca0ff','101010','585858','6c6c6c','ffffff'];PAL=np.array([[[int(v[i:i+2],16)for i in (0,2,4)]for v in q]for q in (P0,P1)],np.float32).reshape(2,4,4,3)
def unpack(r,b):
 v=rom[16+1048576+b*4096+(160+r)*16:16+1048576+b*4096+(161+r)*16];return np.array([[(v[y]>>(7-x)&1)|((v[y+8]>>(7-x)&1)<<1)for x in range(8)]for y in range(8)],np.uint8)
pat=np.array([[unpack(r,b)for b in range(64)]for r in range(18)])
# Decode actual source-agnostic native RGB per profile and per core.
RGB=np.empty((2,len(C),18,8,8,3),np.float32)
for k in range(2):
 for r in range(18):RGB[k,:,r]=PAL[k,(C[:,r]>>6)[:,None,None],pat[r,C[:,r]&63]]
roll=[];before=0;after=0;maxold=0.;maxnew=0.
for slot in range(groups//5):
 ii=np.arange(slot*5,slot*5+5)
 # If two phases had identical prior geometry/profile, any retained
 # texture refresh must be identical across those phases too.
 for pid in np.unique(prior[ii]):
  ix=ii[prior[ii]==pid];new=current[ix]
  if len(ix)>1 and len(np.unique(new))>1:
   # Roll back the whole equivalence class unless their actual decoded
   # wall bytes are identical. Retain no new artificial pure-art jump.
   if not all(np.array_equal(C[j],C[new[0]])for j in new):
    for i in ix:
     if current[i]!=prior[i]:roll.append(dict(slot=slot,phase=int(i%5),reason='identical original parent: no artificial phase jump'));current[i]=prior[i]
 # Pairwise conservative RGB step constraint, on the common wall rows.
 # Include corner/diagonal pairs so rapid movement cannot skip the guard.
 while True:
  bad=[]
  for j in range(5):
   for k in range(j+1,5):
    u,v=ii[j],ii[k];m=(CAT[prior[u]]==3)&(CAT[prior[v]]==3)
    if not m.any():continue
    old=((RGB[:,prior[u],m]-RGB[:,prior[v],m])**2).mean((1,2,3,4));new=((RGB[:,current[u],m]-RGB[:,current[v],m])**2).mean((1,2,3,4));limit=1.05*old+1e-6
    if np.any(new>limit):bad.append((float((new-limit).max()),u,v,old,new))
  if not bad:break
  _,u,v,old,new=max(bad,key=lambda z:z[0]);cand=[i for i in (u,v)if current[i]!=prior[i]];assert cand
  i=min(cand,key=lambda i:records[i]['training_feature_gain']);ids=ii[prior[ii]==prior[i]];# preserve same-parent equivalence when rolling back
  for j in ids:
   if current[j]!=prior[j]:roll.append(dict(slot=slot,phase=int(j%5),reason='pairwise native RGB step would exceed prior step',old_RGB_jump=old.tolist(),new_RGB_jump=new.tolist()));current[j]=prior[j]
 for j in range(5):
  for k in range(j+1,5):
   u,v=ii[j],ii[k];m=(CAT[prior[u]]==3)&(CAT[prior[v]]==3)
   if not m.any():continue
   old=((RGB[:,prior[u],m]-RGB[:,prior[v],m])**2).mean((1,2,3,4));new=((RGB[:,current[u],m]-RGB[:,current[v],m])**2).mean((1,2,3,4));assert np.all(new<=1.05*old+1e-6);before+=int(np.any(old));after+=int(np.any(new));maxold=max(maxold,float(old.max()));maxnew=max(maxnew,float(new.max()));
   if prior[u]==prior[v]:assert np.array_equal(RGB[:,current[u],m],RGB[:,current[v],m])
changed=np.flatnonzero(current!=prior);used=np.unique(current[changed]);used=used[used>=N];mp=np.arange(len(C),dtype=np.uint16);mp[used]=np.arange(N,N+len(used));newC=np.r_[base,C[used]];pp=np.r_[np.arange(N,dtype=np.uint16),parents[used]];newcur=mp[current];newrecords=[]
for j in changed:
 z=dict(records[int(j)]);z['new_profile']=int(newcur[j]);newrecords.append(z)
physical=measure(R,np.fromfile(B/'desc-bank.bin',np.uint8)>=128,len(newC));assert physical['feasible'];np.savez_compressed(O/'selection.npz',original_states=R,states=R,columns=newC,parent=pp,legacy_parent=np.load(B/'geometry-parent.npy')[pp]);dt=np.dtype([('x','<i2'),('y','<i2'),('yaw','u1'),('door','u1'),('app','<u2'),('cell','<u2'),('phase','u1'),('kind','u1')]);dd=np.dtype([('tex','<u2'),('u','<u2'),('v','<u2'),('depth','<u2'),('mask','u1')]);T=np.fromfile(P/'tasks.bin',dt);Y=np.memmap(P/'source.rgb',np.uint8,mode='r',shape=(len(T),144,8,3));D=np.memmap(P/'source-meta.bin',dd,mode='r',shape=(len(T),18));M=np.memmap(P/'source-mask.bin',np.uint8,mode='r',shape=(len(T),18,3));H=np.load(P/'held.npy');NC=np.load(P/'native-categories.npy');offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23]);ang=(T['yaw'].astype(int)+offs[T['phase']])&255;raw=R[T['cell'],ang];x=((T['x'].astype(int)+800)%32)//4;y=((-2016-T['y'].astype(int))%32)//4;phase=np.where((x>=3)&(x<5)&(y>=3)&(y<5),0,1+(y//4)*2+x//4);g=np.where((raw&0xc000)==0x4000,(raw&0x3fff).astype(int)*5+phase,-1);app=T['app'].astype(int);newapp=np.where(g>=0,current[np.maximum(0,g)],app);assert np.array_equal(parents[newapp],app);score=collections.defaultdict(lambda:np.zeros(3,np.float64))
for r in range(18):
 ix=np.flatnonzero(H&(NC[:,r]==3)&(D[:,r]['mask']==3)&(M[:,r,2]>=56));X=Y[ix,r*8:r*8+8].astype(np.float32);a0=((X-RGB[:,app[ix],r].mean(0))**2).mean((1,2,3));a1=((X-RGB[:,newapp[ix],r].mean(0))**2).mean((1,2,3));dep=D[ix,r]['depth'];chg=newapp[ix]!=app[ix]
 for k,z in [('all',np.ones(len(ix),bool)),('near',dep<128),('mid',(dep>=128)&(dep<320)),('far',dep>=320),('changed',chg),('all_existing_patch',g[ix]>=0)]:score[k]+=np.array([z.sum(),a0[z].sum(),a1[z].sum()])
rep=dict(proposed_patch_slots=len(records),retargeted_existing_patch_slots=len(newrecords),selected_art_profiles=len(newC)-N,rolled_back=len(roll),native_pairwise_transition_guard='all original identical-parent output phases exact, all other pairs <= 105% original RGB jump magnitude on both native core palettes',original_map_and_runtime_resolver_unchanged=True,all_actual_geometry_and_nonwall_preserved=True,physical=physical,source_heldout={k:dict(tiles=int(v[0]),base_MSE=v[1]/max(1,v[0]),new_MSE=v[2]/max(1,v[0]),reduction=1-v[2]/max(1,v[1]))for k,v in score.items()},rollbacks=roll,phase_output_retargets=newrecords)
(O/'patch-material-selection.json').write_text(json.dumps(rep,indent=2));print({k:v for k,v in rep.items()if k not in ('rollbacks','phase_output_retargets')},flush=True)
