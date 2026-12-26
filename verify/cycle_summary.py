"""Cycle marker observer summary for complete active-play callbacks.
An independent instrumented emulator reports actual 2A03 cycle markers;
ordinary stock cores used separately for all correctness captures."""
import pathlib,csv,json,statistics,sys
D=pathlib.Path(sys.argv[1]);out={}
for f in sorted(D.glob('*.log')):
 p=f.with_suffix('.csv')
 if not p.is_file():continue
 z=list(csv.DictReader(open(p)));M={};i=-1
 for l in open(f):
  t=l.split()
  if not t:continue
  if t[0]=='HOSTFRAME':i=int(t[1]);M[i]={}
  elif t[0]=='MARK':M.setdefault(i,{})[int(t[1])]=int(t[2])
 k=[j for j,row in enumerate(z)if row['mode']=='1'and all(n in M.get(j,{})for n in (1,4,5,6,8,9))]
 if k:out[f.stem]={'callbacks':len(k),'logic_max_cycles':max(M[j][4]-M[j][1]for j in k),'publication_max_cycles':max(M[j][6]-M[j][5]for j in k),'min_to_publish_cycles':min(M[j][5]-M[j][4]for j in k),'floor_median_cycles':statistics.median(M[j][9]-M[j][8]for j in k),'late':sum(row['late']!='0'for row in z if row['mode']=='1')}
print(json.dumps(out,indent=2))
