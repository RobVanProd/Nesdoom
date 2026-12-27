"""Instrumented candidate only. Real native marker intervals, counting
multi-refresh stages without confusing refresh cadence with publication."""
import argparse,csv,collections,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('trace');p.add_argument('log');p.add_argument('out');a=p.parse_args();rows=list(csv.DictReader(open(a.trace)));f=-1;active=None;blocks=[]
for l in open(a.log):
 z=l.split()
 if not z:continue
 if z[0]=='HOSTFRAME':f=int(z[1])
 if z[0]=='MARK':
  k=int(z[1]);t=f*29780.5+int(z[2])
  if k==2:active=[(k,t,f)]
  elif active is not None:
   active.append((k,t,f))
   if k==7:blocks.append(active);active=None
out={}
for mode in ('0','1'):
 b=next(b for b in blocks if rows[b[0][2]]['mode']=='1'and rows[b[0][2]]['doors']==mode and any(k==10 for k,t,f in b));d=collections.defaultdict(float);ct=collections.Counter();start={};pairs={10:2,12:11,14:13,16:15,18:17};names={10:'path_decode_and_setup',12:'mixed_program_plane_base',14:'actual_physical_profiles',16:'mixed_wall_span_copy',18:'opaque_bottom_copy'}
 for k,t,f in b:
  start[k]=t
  if k in pairs and pairs[k]in start:d[names[k]]+=t-start[pairs[k]];ct[names[k]]+=1
 d['total_render_marker2_to7']=b[-1][1]-b[0][1];d['unattributed']=d['total_render_marker2_to7']-sum(v for k,v in d.items()if k!='total_render_marker2_to7');out[mode]=dict(callback=b[0][2],cycles=dict(d),counts=dict(ct),note='Instrumented separate ROM, marks incur 12 cycles each; cross-refresh estimates ±1 cycle/refresh.')
Path(a.out).write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
