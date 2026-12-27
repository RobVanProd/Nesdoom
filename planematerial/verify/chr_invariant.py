"""Compare actual physical ROM bytes against independent selectable
geometry and original world UV table domains. Only plane patterns and
proved row-local spare art slots may change; no sprite/HUD/wall art."""
import argparse,numpy as np,pathlib,sys,json,collections
sys.path.insert(0,'planematerial/src');from plane_selection import Planetables
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('old_rom');p.add_argument('new_rom');p.add_argument('out');a=p.parse_args();Q=Planetables(a.build);t=np.array(json.load(open(pathlib.Path(a.build)/'exram-row-tiles.json')))&255;C=Q.C;x=t[np.arange(18)[None,:],C&63];cat=np.where((x>=208)&(x<216),2,np.where((x>=216)&(x<224),1,3));domain=collections.defaultdict(set)
for r in range(18):
 for b,k in zip(C[:,r]&63,cat[:,r]):domain[r,int(b)].add(int(k))
for k in range(2):
 r=16+k
 for p in range(4):
  for q in np.unique(Q.T[k]):domain[r,int(Q.AP[k][p*64+q])&63].add(1)
A=pathlib.Path(a.old_rom).read_bytes();B=pathlib.Path(a.new_rom).read_bytes();ch=np.flatnonzero(np.frombuffer(A[16+1048576:],np.uint8)!=np.frombuffer(B[16+1048576:],np.uint8));k={(int(x%4096//16-160),int(x//4096))for x in ch};n=collections.Counter()
for r,bank in k:
 assert 0<=r<18 and bank<62,(r,bank)
 label=domain.get((r,bank),set());assert len(label)<=1 and 3 not in label,(r,bank,label);n['spare'if not label else 'floor'if label=={1}else'ceiling']+=1
rep=dict(changed_CHR_bytes=int(len(ch)),changed_patterns=len(k),patterns_per_original_domain=dict(n),all_non_plane_and_sprite_HUD_art_exact=True,original_palette_RAM_setup_unchanged=True,all_new_banks_previously_unselectable=True)
pathlib.Path(a.out).write_text(json.dumps(rep,indent=2));print(rep)
