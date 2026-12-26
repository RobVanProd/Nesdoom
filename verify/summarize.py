"""Summarize only observed emulator counters/visible changes; not wall clock."""
import csv,json,sys,statistics,re
def trace(path):
 rows=list(csv.DictReader(open(path)))
 b=rows[-1];n=lambda k:int(b[k])
 r=dict(callbacks=len(rows),hardware_nmi=n('nmi'),sim_ticks=n('sim'),scene_publications=n('pub'),missed_ticks=n('nmi')-n('sim'),deferred_restores=n('vblank_overlap'),late=n('late'),mode=n('mode'),hp=n('hp'),ammo=n('ammo'),frags=n('frags'),doors_mask=n('doors'),x=n('x'),y=n('y'),yaw=n('yaw'))
 for k in ('moving','turning'):
  z=[(a,b) for a,b in zip(rows,rows[1:]) if a['mode']==b['mode']=='1' and (((a['x'],a['y'])!=(b['x'],b['y'])) if k=='moving' else a['yaw']!=b['yaw'])]
  r[k]={'ticks':len(z),'scenery_changes':sum(a['scenery_hash']!=b['scenery_hash'] for a,b in z),'wall_changes':sum(a['wall_hash']!=b['wall_hash'] for a,b in z)}
 return r
if __name__=='__main__':print(json.dumps({p:trace(p) for p in sys.argv[1:]},indent=2))
