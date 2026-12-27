"""Capacity-only control: move the already shared three bottom table
pages (182 live entries per page) into real unused aligned fixed PRG
space. Three absolute indexed LDA high bytes change; no instructions
or cycles added, no bank/mapper change. Reclaim 768 profile index slots.
Input ROM remains unmodified; output exact short page lookup proof."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--report',required=True);a=p.parse_args();r=Path(a.input).read_bytes();z=bytearray(r);fixed=16+126*8192;outer=16+4*8192;N=7424;bi=np.frombuffer(r[outer:outer+N],np.uint8);K=int(bi.max())+1;assert K==182 and len(np.unique(bi))==K;loc=[]
for k in range(3):
 old=0xbd+k;new=0xfd+k;addr=fixed+(new*256-0xc000);data=r[outer+N+k*256:outer+N+k*256+K];assert all(v==255 for v in r[addr:addr+K]);assert addr+K<=fixed+0x3fc0
 needle=bytes([0xb9,0,old,0x9d,0xa0+32*k,4]);i=r.find(needle,fixed,16+1048576);assert i>=0 and r.find(needle,i+1,16+1048576)<0;z[i+2]=new;z[addr:addr+K]=data;loc.append(dict(row=15+k,opcode_CPU_address=hex(0xc000+i-fixed),old_table_CPU_address=hex(old*256),new_table_CPU_address=hex(new*256),used_entries=K,cycle_identical=True))
Path(a.output).write_bytes(z);rep=dict(parent_sha256=hashlib.sha256(r).hexdigest(),candidate_sha256=hashlib.sha256(z).hexdigest(),original_profile_capacity=7424,new_profile_capacity=8192,physical_fixed_tail_bytes=K*3,only_three_LDA_operands_changed=True,all_table_pages_aligned=True,all_actual_indices_under_182=True,unchanged_mapper_and_CPU_code_length=True,locations=loc)
Path(a.report).write_text(json.dumps(rep,indent=2));print(rep)
