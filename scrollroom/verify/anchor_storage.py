"""Exact same-yaw reference view deltas offline, no native decoder claim."""
import numpy as np,math,json,sys
A=np.load(sys.argv[1]).reshape(36,40,576);P,H,T=A.shape;cost=np.empty((H,P,P),int)
for y in range(H):
 for i in range(P):cost[y,i]=np.minimum(576,72+np.count_nonzero(A[:,y]!=A[i,y],axis=1)+2)
out=[]
for k in (1,2,3,4,6,8,12):
 total=0;deltas=[];fallback=0
 for y in range(H):
  cs=[];best=np.full(P,576,dtype=int)
  for _ in range(k):
   candidates=[]
   for i in range(P):
    if i in cs:continue
    C=np.minimum(best,cost[y,i]);C[cs+[i]]=576;candidates.append((int(C.sum()),i,C))
   z,i,best=min(candidates,key=lambda t:t[0]);cs.append(i)
  total+=int(best.sum());deltas.extend(best[[i for i in range(P)if i not in cs]].tolist());fallback+=int((best[[i for i in range(P)if i not in cs]]==576).sum())
 total+=P*H*3
 out.append(dict(anchors_per_heading=k,total_exact_packet_bytes=total,avg_bytes_per_view=total/(P*H),median_delta_bytes=float(np.median(deltas)),fallback_direct_views=fallback,ratio_to_direct=total/(P*H*T),min_banks=math.ceil(total/8192)))
print(json.dumps(dict(current_native_explicit_views=P*H,direct_selector_bytes=P*H*T,stored_view_banks=math.ceil(P*H/14),effective_yaw_pose_states=P*256,effective_direct_bytes_per_yaw_pose=P*H*T/(P*256),full_hangar_raw_3146_positions_40_keys=3146*40*T,anchor_mask_deltas=out,note='Offline exact same-yaw positional anchors +72-byte change mask/changed attr bytes, no chains, direct fallback. Includes3-byte random-access pointer per view and2-byte delta anchor overhead; actual bank packing/6502 decoder not qualified.'),indent=2))
