"""Reapply original V21 local-palette immediate operands."""
import hashlib,sys
from pathlib import Path
b=bytearray(Path(sys.argv[1]).read_bytes());needle=bytes.fromhex('a92d8d0720a9008d0720a9178d0720');i=b.find(needle);assert i>=0
for k,v in enumerate([7,23,39]):b[i+5*k+1]=v
Path(sys.argv[2]).write_bytes(b);print(hashlib.sha256(b).hexdigest())
