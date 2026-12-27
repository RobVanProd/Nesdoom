"""Owner's WAD physical BSP segments and directed source sector/line data.
No textures/audio copied to source; generated geometry inputs private.
This supplies the native replacement renderer, not per-view imagery.
"""
import argparse,sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,'phase/verify')
from source_view import Wad
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('source');p.add_argument('out');a=p.parse_args();W=Wad(a.wad);S=Path(a.source);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
# Reuse already independently validated source.txt material IDs.
(O/'source.txt').write_bytes((S/'source.txt').read_bytes())
with open(O/'segments.txt','w')as f:
 f.write(f'{len(W.segs)} {len(W.subs)}\n')
 for v0,v1,ang,lid,side,off in W.segs:
  ax,ay=W.vertices[v0];bx,by=W.vertices[v1];line=W.lines[lid];sid=line[5+side];other=line[6-side]
  f.write(f'{ax} {ay} {bx} {by} {lid} {sid} {other} {off}\n')
 for n,index in W.subs:f.write(f'{n} {index}\n')
r=dict(source_linedefs=len(W.lines),source_BSP_nodes=len(W.nodes),source_BSP_subsectors=len(W.subs),source_BSP_segments=len(W.segs),axis_aligned_segments=sum(W.vertices[a][0]==W.vertices[b][0] or W.vertices[a][1]==W.vertices[b][1]for a,b,*_ in W.segs),source_door_sectors=W.doors,source_only=True)
(O/'geometry-summary.json').write_text(json.dumps(r,indent=2));print(r)
