import sys,json
from pathlib import Path
p=Path(sys.argv[1]);lay=json.loads((p/'layout.json').read_text())
for i,n in enumerate(('floorH','ceilH')):
 vals=[(r[i]+136)//8 for r in lay['heights']];(p/(n+'.txt')).write_text(' '.join(map(str,vals+[0]*(64-len(vals)))))
