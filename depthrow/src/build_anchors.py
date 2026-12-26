"""Source-world anisotropic longitudinal depth-anchor control.
No controller route input. Build exact cardinal depth slices of every
connected legal same-sector cross-section; choose natural source
spawn-axis lane, and allocate remaining lanes by actual room geometry
coverage. Source camera coordinates derived from supplied WAD. All
old V23 physical grid, base state IDs, native CHR patterns unchanged.
"""
import argparse,sys,json,math,collections,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'verify'))
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('base');p.add_argument('out');p.add_argument('--workers',type=int,default=7);a=p.parse_args();B=Path(a.base);O=Path(a.out);O.mkdir(exist_ok=True,parents=True)
G=json.load(open(B/'layout.json'));H=G['headings'];assert H==40;P=np.array(G['positions']);N=G['view_count'];assert N==1440
X0,Y0,_,_=G['source_bounds'];STEP=G['step'];NX,NY=G['grid'];pose=np.fromfile(B/'pose-map.bin',np.uint8).reshape(NY,NX);sector=np.array(G['position_sectors'])
sec=np.where(pose<255,sector[np.minimum(pose,len(sector)-1)],-1);spx,spy=G['spawn_index'];cap=126*14-N;assert cap==324
baseCoords=np.array([(int((x-X0)//STEP),int((Y0-y)//STEP))for x,y in P]);baseIndex={tuple(xy):i for i,xy in enumerate(baseCoords)}
# Group by physical cardinal heading, exact longitudinal slice,
# connected legal lateral coordinates and source sector.
groups=[];present={};extras={}
def xy(ori,long,lat):return (long,lat)if ori%2==0 else (lat,long)
def add(g,lat):
 ori,long,k,run,selected=g;lat=int(lat);q=xy(ori,long,lat);selected.add(lat)
 state=(baseIndex[q]*H+ori*10)if q in baseIndex else None
 token=(ori,*q)
 if state is None and token not in extras:extras[token]=len(extras)
 present[token]=(state if state is not None else N+extras[token],k)
for ori in range(4):
 M=sec.T if ori%2==0 else sec
 natural=spy if ori%2==0 else spx
 for j,row in enumerate(M):
  for k in (38,40):
   ii=np.flatnonzero(row==k)
   if not len(ii):continue
   for run in np.split(ii,np.where(np.diff(ii)>1)[0]+1):
    g=(ori,j,k,run,set());groups.append(g)
    # Existing source-camera key views are free anchors; retain them
    # on their exact physical depth slices, if same sector.
    for lat in run:
     q=xy(ori,j,int(lat))
     if q in baseIndex:add(g,lat)
    # Primary source geometry natural axis, or midpoint of this
    # connected cross-section. All slices, independent of routes.
    primary=natural if natural in run else int(run[len(run)//2])
    add(g,primary)
assert len(extras)<=cap,len(extras)
initial=len(extras)
# Allocate remaining source lanes by greatest squared lateral coverage
# error reduction across all legal cardinal positions. No choice made
# by a controller replay or visual capture.
while len(extras)<cap:
 best=None
 for gi,g in enumerate(groups):
  ori,j,k,run,sel=g
  if len(sel)==len(run):continue
  old=((run[:,None]-np.array(sorted(sel))[None,:])**2).min(1)
  cand=np.array([z for z in run if z not in sel],int)
  if not len(cand):continue
  gain=(old[:,None]-np.minimum(old[:,None],(run[:,None]-cand[None,:])**2)).sum(0)
  ix=int(gain.argmax());q=(int(gain[ix]),-gi,int(cand[ix]))
  if best is None or q>best[0]:best=(q,gi,int(cand[ix]))
 if best is None or best[0][0]<=0:break
 add(groups[best[1]],best[2])
assert len(extras)==cap
tokens=sorted(extras,key=extras.get)
def init():
 global W
 W=Wad(a.wad)
def source(q):
 ori,x,y=q;pix,mask,dep=W.view(X0+STEP*x,Y0-STEP*y,ori*64,0,width=256,height=144)
 crop=(mask==3)[:,16:240];d=dep[:,16:240][crop];ds=np.percentile(d,[25,50,75]).tolist()if len(d)else [0.,0.,0.]
 return pix,[*ds,float(crop.mean())]
if __name__=='__main__':
 pix=np.empty((len(tokens),144,256,3),np.uint8);depth=np.empty((len(tokens),4),np.float32)
 with Pool(a.workers,initializer=init)as pool:
  for i,(im,ds)in enumerate(pool.imap(source,tokens,chunksize=4)):
   pix[i]=im;depth[i]=ds
   if (i+1)%32==0:print(i+1,'/',len(tokens),'actual cardinal source-depth anchors',file=sys.stderr,flush=True)
 np.save(O/'anchor-views.npy',pix);np.save(O/'anchor-depth.npy',depth)
 originalDepth=np.load(B/'source-depth-stats.npy');allDepth=np.concatenate([originalDepth,depth])
 def gain_tol(z):
  q1,med,q3,wall_frac=map(float,z)
  gain=int(np.clip(round(384/max(1,med)),0,5)) if med>=80 and q1>0 and q3<=1.8*q1 and wall_frac>=.35 else 0
  # Guarantee real overscan only for distant coherent wall depths;
  # near/incoherent views use exact lateral coordinate or ±2u.
  tol=min(8,int(12/max(1,gain)))if gain else (1 if med>=48 and q1>0 else 0)
  return gain,tol
 records=[[]for i in range(4*56)];allAnchors={}
 for token,(state,k)in present.items():
  ori,x,y=token;z=allDepth[state];gain,tol=gain_tol(z);long=x if ori%2==0 else y;lat=y if ori%2==0 else x
  record=dict(orientation=ori,longitudinal=long,lateral=lat,physical_x=x,physical_y=y,source_sector=int(k),state=int(state),bank=int(state//14),slot=int(state%14),gain=gain,tolerance=tol,depth_stats=[float(q)for q in z])
  records[ori*56+long].append(record);allAnchors[token]=record
 for r in records:r.sort(key=lambda z:(z['source_sector'],z['lateral'],z['state']))
 # Independently aggregate exact chosen physical source center over all
 # cardinal keys. Use native rule: same sector, lateral guard, nearest,
 # and at most Chebyshev baseline center error.
 coverage={};moves=[]
 for ori in range(4):
  c=collections.Counter();e0=[];e1=[];long0=[];long1=[]
  for y,x in np.argwhere(pose<255):
   px,py=int(x),int(y);p=int(pose[y,x]);bx,by=baseCoords[p];dx=abs(px-int(bx));dy=abs(py-int(by));mx=max(dx,dy)
   long=px if ori%2==0 else py;lat=py if ori%2==0 else px;kk=int(sec[y,x]);eligible=[r for r in records[ori*56+long] if r['source_sector']==kk and abs(lat-r['lateral'])<=min(mx,r['tolerance'])]
   q=min(eligible,key=lambda r:abs(lat-r['lateral']))if eligible else None
   c['physical_positions']+=1;c['anchor_selected']+=int(q is not None);c['exact_spatial_position']+=int(q is not None and q['lateral']==lat);c['base_exact_position']+=int(dx==dy==0)
   xa,ya=(q['physical_x'],q['physical_y'])if q else (int(bx),int(by))
   e0.append(math.sqrt(dx*dx+dy*dy)*STEP);e1.append(math.hypot(px-xa,py-ya)*STEP)
   long0.append((dx if ori%2==0 else dy)*STEP);long1.append(abs(long-(xa if ori%2==0 else ya))*STEP)
  coverage[str(ori*64)]=dict(c,base_mean_position_error=float(np.mean(e0)),new_mean_position_error=float(np.mean(e1)),base_mean_longitudinal_error=float(np.mean(long0)),new_mean_longitudinal_error=float(np.mean(long1)),new_zero_longitudinal_error=int(sum(z==0 for z in long1)))
 # Table entries 6 bytes: lateral, exact source sector, PRG bank, slot,
 # selected depth gain and conservative lateral source overscan tolerance.
 # All in fixed code bank; runtime lookup no extra PRG data-bank reads.
 inc='anchorGroupLo: .byte '+','.join(f'<anchorGroup{i}'for i in range(len(records)))+'\n'
 inc+='anchorGroupHi: .byte '+','.join(f'>anchorGroup{i}'for i in range(len(records)))+'\n'
 inc+='orientationForKey: .byte '+','.join(str(i//10 if i%10==0 else 255)for i in range(40))+'\n'
 inc+='orientationBase: .byte 0,56,112,168\n'
 inc+='poseSector: .byte '+','.join(map(str,G['position_sectors']))+'\n'
 for i,q in enumerate(records):
  inc+=f'anchorGroup{i}:\n.byte {len(q)}\n'
  for r in q:inc+='.byte '+','.join(str(r[k])for k in ('lateral','source_sector','bank','slot','gain','tolerance'))+'\n'
 (O/'anchors.inc').write_text(inc)
 report=dict(base_views=N,spare_native_slots=cap,additional_exact_source_views=len(tokens),primary_geometry_extra_states=initial,added_free_original_base_anchors=len(present)-len(tokens),total_anchor_records=len(present),lookup_ROM_bytes=2*len(records)+len(records)+6*len(present)+40+4+len(P),coverage=coverage,groups=records,extra_positions=[list(t)for t in tokens],note='Four cardinal source headings only; legal geometry cross-section sampling not based on any recorded route. Original V23 medoid states and artwork preserved; choose extra anchor if same true source sector, same longitudinal depth, lateral residual <= depth-sensitive tolerance and no worse than base Chebyshev pose error. Native fallback V23 for other headings/uncovered positions. Actual radial source view from original WAD; not arbitrary camera film. Source projection metadata generated locally.')
 (O/'anchor-map.json').write_text(json.dumps(report,indent=2))
 print(json.dumps({k:v for k,v in report.items()if k not in ('groups','extra_positions')},indent=2))
