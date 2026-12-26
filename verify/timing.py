"""Summarize optional nonintrusive Nestopia marker stdout/stderr and compare budgets."""
from pathlib import Path
import json,sys,statistics
res={}
for f in sys.argv[1:]:
 marks={k:[] for k in range(1,7)}
 for s in Path(f).read_text().splitlines():
  if not s.startswith('MARK '):continue
  _,ph,x=s.split();ph=int(ph)
  if ph:marks[ph].append(int(x))
 n=len(marks[1]);assert all(len(z)==n for z in marks.values()),'dropped marker'
 def stats(series):
  series=sorted(series);return {'median':statistics.median(series),'p99':series[int(.99*(len(series)-1))],'max':max(series)}
 def diff(i,j):return stats([b-a for a,b in zip(marks[i],marks[j])])
 res[Path(f).stem]={'ticks':n,'logic_1_to_2':diff(1,2),'walls_floor_or_title_2_to_3':diff(2,3),'sprite_3_to_4':diff(3,4),'visible_wait_4_to_5':diff(4,5),'ppu_upload_5_to_6':diff(5,6),'latest_upload_end_cpu_cycle_in_ntsc_frame':max(marks[6]),'conservative_cycles_to_next_29780_boundary':29780-max(marks[6])}
print(json.dumps(res,indent=2))
