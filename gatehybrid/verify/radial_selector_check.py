"""Read-only native ray-ID and bottom-row proof for both stock cores.
Every physical camera heading selects authentic independent radial LUT,
not route index or screenplay. Verify exact bytes for every local tick."""
import numpy as np,csv,json,sys
from pathlib import Path
B=Path(sys.argv[1]);C=Path(sys.argv[2]);R=np.load(B/'ray-ids.npy');S=np.load(B/'profile-selectors.npy');E=np.load(B/'edge-ids.npy')if (B/'edge-ids.npy').exists()else np.full((len(R),256),65535,np.uint16);G=np.fromfile(B/'grid.bin',np.uint16).reshape(2,16,26);groups=np.fromfile(B/'groups.bin',np.uint8)if (B/'groups.bin').exists()else np.zeros(len(R),np.uint8)
if S.ndim==2:S=S[None]
offs=np.array([233,234,235,236,238,239,241,242,244,245,247,248,250,252,253,255,1,3,4,6,8,9,11,12,14,15,17,18,20,21,22,23])
out={}
for f in sorted(C.glob('*-ram.bin')):
 ram=np.fromfile(f,np.uint8).reshape(-1,2048);trace=list(csv.DictReader(open(f.with_name(f.name.replace('-ram.bin','.csv')))));bad=0;st=[];scene=0;frame_ids=[];physical=[]
 for j in range(len(ram)):
  r=trace[j];x=int(r['x'])/8-800;y=-2016-int(r['y'])/8;d=int(r['doors']);ix=int((x-1456)//8);iy=int((-2432-y)//8);row=int(G[d,iy,ix])if d in (0,1)and 0<=ix<26 and 0<=iy<16 else 65535
  local=r['mode']=='1' and row!=65535
  if r['mode']!='1':continue
  assert (ram[j,0x6ef]==1)==local,(f.name,j,x,y,d,row,ram[j,0x6ef])
  if local:
   edge=E[row,0]!=65535;ids=E[row,(int(r['yaw'])+offs)&255]if edge else R[row,((int(r['yaw'])+offs+1)&255)//2]
   assert (ram[j,0x6f5]==1)==edge
   group=int(groups[row]);got=ram[j,0x540:0x560].astype(np.uint16)+256*(ram[j,0x580:0x5a0].astype(np.uint16)-(32+2*group))
   if S.shape[0]>1:assert (ram[j,0x6f6]!=0)==bool(group)
   assert np.array_equal(ids,got),(f.name,j,ids,got)
   assert np.array_equal(ram[j,0x300+416:0x300+448],S[group,ids,15]),(f.name,j)
   if not edge:assert all(np.array_equal(ram[j,0x300+416+32*k:0x300+448+32*k],S[group,ids,15+k])for k in range(3)),(f.name,j)
   st.append(j);frame_ids.append(hash(bytes(got)));physical.append([x,y,int(r['yaw']),d])
 out[f.stem]=dict(local_callbacks=len(st),distinct_camera_states=len(set(tuple(z)for z in physical)),selected_rays=len(st)*32,first=st[0]if st else None,last=st[-1]if st else None,all_ray_ID_and_unmodified_bottom_bytes_exact=True)
print(json.dumps(out,indent=2))
