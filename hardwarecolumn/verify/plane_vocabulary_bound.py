"""Conservative exact G common-plane integration bound for the V36
whole-column vocabulary. Factor source geometry programs and material
column IDs; no route or stored camera images. Include both original
half-heading rounding choices and all primary-profile map outputs.
"""
import argparse,sys,json,struct,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,'worldmaterial/src');from global_strip import GlobalStrip
p=argparse.ArgumentParser();p.add_argument('paths');p.add_argument('study');p.add_argument('vocab');p.add_argument('parentrom');p.add_argument('parentgeometry');p.add_argument('parentbuild');p.add_argument('layout');p.add_argument('out');a=p.parse_args();V=Path(a.vocab);BG=Path(a.parentgeometry);B=Path(a.parentbuild);C=np.load(V/'columns.npy');R=np.load(V/'recipes.npy');mp=np.load(V/'recipe-map.npy');rec={int(q[0]):np.unique(mp[q[4]:q[4]+q[5]])for q in R};G=GlobalStrip(a.parentrom,BG);GC=np.load(B/'columns.npy');Gcat=np.load(B/'categories.npy');GT=np.load(BG/'appearance-training.npz');ci={int(c):i for i,c in enumerate(GT['cells'])};st=np.load(BG/'raw-state-rows.npy');GM=np.fromfile(BG/'free-art1.bin',np.uint8);L=json.load(open(a.layout));S=np.fromfile(a.paths+'-span-index.bin',np.uint16).reshape(16,24,2,512,4)[:,:,:,:,2];f=open(a.paths+'-spans.bin','rb');nn=struct.unpack('<I',f.read(4))[0];P=[]
for i in range(nn):k=struct.unpack('<H',f.read(2))[0];P.append(np.frombuffer(f.read(2*k),'<u2').astype(int).tolist())
selected=sorted(set(S.ravel()));fc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if 0<x<32768}))};pc={v:i for i,v in enumerate(sorted({x for i in selected for x in P[i][::2]if x>=32768}))};ids={};unique={}
for i in selected:
 r=[]
 for k,e in zip(P[i][::2],P[i][1::2]):r.extend((e,fc[k] if k in fc else 128+pc[k]if k in pc else 255))
 if len(r)==2 and r[-1]<128 and r[0]==18:ids[i]=r[-1]
 else:ids[i]=unique.setdefault(bytes(r),len(unique)+256)
gprofiles={};gc={};bind=collections.defaultdict(set);h=np.arange(512)
def g_row(x,y,d):
 c=int((x+800)//32)+160*int((-2016-y)//32);xx=int((x+800)%32)//4;yy=int((-2016-y)%32)//4;ph=0 if 3<=xx<5 and 3<=yy<5 else 1+(yy//4)*2+xx//4;key=(c,ph,d)
 if key not in gc:
  q=np.array([G.resolve(x,y,d,int(v)&255,int(v)>>8)for v in st[ci[c]]]);v=GC[q];k=Gcat[np.arange(18)[None,:],v&63];m=GM[q]&48;gc[key]=np.array([gprofiles.setdefault((np.where(bb!=3,aa,0).tobytes(),np.where(bb!=3,bb,0).tobytes(),int(mm)),len(gprofiles))for aa,bb,mm in zip(v,k,m)],np.uint16)
 return gc[key]
for j in range(32):
 for i in range(48):
  x=1472+4*i+2;y=-2432-4*j-2
  for d in (0,1):
   q=S[j//2,i//2,d];u=g_row(x,y,d)
   for idx in (h//2,(h+1)//2%256):
    for a0,b0 in zip(q,u[idx]):
     rid=ids[int(a0)]
     if rid>=256:bind[rid].add(int(b0))
profiles=[None]*len(gprofiles)
for k,i in gprofiles.items():profiles[i]=k
pairs=set();allcols=set();base_count=len(C);original_used=set()
for rid,v in rec.items():
 if rid<256:
  original_used.update(map(int,v));continue
 for q in v:
  for g in bind[rid]:pairs.add((int(q),g))
row=np.arange(18);cv=Gcat[row[None,:],C[:,:18]&63];needed=collections.Counter();same=0
for q,g in sorted(pairs):
 val,cat,mask=profiles[g];v=np.frombuffer(val,np.uint8);k=np.frombuffer(cat,np.uint8);out=C[q].copy();m=(cv[q]>0)&(cv[q]!=3)&(cv[q]==k);out[:18][m]=v[m]
 for rr,b in ((16,16),(17,32)):
  if m[rr]and k[rr]==1:out[18]=(int(out[18])&~b)|(mask&b)
 allcols.add(out.tobytes());same+=int(np.array_equal(out,C[q]));needed[q]+=1
for q in original_used:allcols.add(C[q].tobytes())
# Optimistic exact memory: final direct 18-byte column and a 3-byte
# local sparse baseID->Gprofile->mergedID record for each pair. Need
# additional per baseID metadata/directory and initial recipe map.
colbytes=len(allcols)*18;pairbytes=len(pairs)*3;sourcebytes=L['payload_bytes']['direct_recipe_records']+L['payload_bytes']['physical_path_rle']+L['payload_bytes']['angle_directory']+L['payload_bytes']['physical_cell_transforms'];report=dict(base_V36_columns=len(C),old_G_reusable_plane_profiles=len(gprofiles),unique_G_phase_rows=len(np.unique(np.array(list(gc.values())),axis=0)),geometry_plane_bindings=sum(map(len,bind.values())),conservative_material_column_plane_pairs=len(pairs),pairs_unchanged=same,merged_exact_common_plane_columns=len(allcols),median_G_variants_per_base=float(np.median(list(needed.values()))),max_G_variants_per_base=max(needed.values()),optimistic_full_column_bytes=colbytes,optimistic_sparse_pair_map_bytes=pairbytes,base_source_recipe_path_bytes=sourcebytes,optimistic_total_without_G_profile_dir_and_code=colbytes+pairbytes+sourcebytes,max_reclaimed_bytes=105*8192,note='Conservative cross product over every reachable G plane profile and every primary profile map output of this geometry program. Exact common-plane RGB, same physical wall selectors. No view images; direct native full-column pair storage bound.')
Path(a.out).write_text(json.dumps(report,indent=2));print(report)
