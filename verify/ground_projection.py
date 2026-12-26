"""Compare actual actor foot coordinates with independent WAD floor projection
at a stationary matched camera. V13 actor OAM is slots 1..24, V14 36..59.
Reference clamps to the actual gameplay viewport; no sprite pixels fabricated.
"""
import json,numpy as np,math,csv,statistics,sys
from source_view import Wad
w=Wad(sys.argv[1]);b=sys.argv[2];g=json.load(open(b+'/layout.json'));graph=json.load(open(b+'/enemygraph-preview.json'));j=2;res={}
for d,ver,slots in [(sys.argv[3],'V13',slice(1,25)),(sys.argv[4],'V14',slice(36,60))]:
 m=np.fromfile(d+'/stationary-peek-ram.bin',np.uint8).reshape(-1,2048);z=list(csv.DictReader(open(d+'/stationary-peek.csv')));records=[]
 for f in range(1511,1542):
  p=np.array([g['origin'][0]+int(z[f]['x'])/8,g['origin'][1]-int(z[f]['y'])/8]);dest=graph['nodes'][int(m[f,0x690+j])];q=np.array(dest,dtype=float)
  if ver=='V14':
   v=int(m[f,0x52c+j])/12;q=q*v+np.array(graph['nodes'][int(m[f,0x520+j])])*(1-v)
  a=np.array([g['origin'][0]+q[0]*16,g['origin'][1]-q[1]*16]);theta=-int(z[f]['yaw'])*math.tau/256;depth=float((a-p)@np.array([math.cos(theta),math.sin(theta)]));eye=w.secs[w.sector(*p)][0]+40;floor=w.secs[w.sector(*a)][0];ref=float(np.clip(96+(eye-floor)*192/max(.001,depth),40,167))
  s=m[f,0x200:0x300].reshape(64,4)[slots];vis=s[s[:,0]<239];foot=int(vis[:,0].max()+8);records.append({'callback':f,'physical_depth':depth,'reference_clamped_ground_y':ref,'actual_oam_foot_y':foot,'abs_error':abs(foot-ref)})
 res[ver]={'median_clamped_ground_error_px':statistics.median(x['abs_error']for x in records),'mean_clamped_ground_error_px':statistics.mean(x['abs_error']for x in records),'records':records}
print(json.dumps(res,indent=2))
