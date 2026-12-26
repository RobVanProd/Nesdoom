"""Empirical lossless storage comparison of actual native view selectors.
Offline sizing, not a claim that a native compression decoder fits timing."""
import sys,json,math,zlib
import numpy as np
A=np.load(sys.argv[1]);B=A.size;out=[]
for n in [2,3,4,6,8,12,16,18,24,32]:
 q=A.reshape(-1,n);count=len(np.unique(q,axis=0));ib=1 if count<=256 else 2 if count<65536 else 3;z=count*n+len(q)*ib
 out.append(dict(block_tiles=n,unique_blocks=count,index_bytes=ib,dictionary_bytes=count*n,reference_bytes=len(q)*ib,total_bytes=z,banks=math.ceil(z/8192),ratio=z/B))
print(json.dumps(dict(raw_scene_selector_bytes=B,banks=120,physical_bank_padding=120*128,native_code_other_banks=8,blocks=out,zlib_entire_atlas=len(zlib.compress(A.tobytes(),9)),independent_view_zlib_sum=sum(len(zlib.compress(x.tobytes(),9))for x in A),full_hangar_3146_cells_56_yaw_bytes=3146*56*576,room_all_1700_positions_256_yaw_bytes=1700*256*576,room_30_positions_256_yaw_bytes=30*256*576,note='Offline exact compression sizes only, not a qualified native decoder; fixed tile address group codebook means adjacent source atlas rows have little exact byte-block reuse. LZ whole-array random-access cost unmeasured.'),indent=2))
