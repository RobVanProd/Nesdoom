"""Shared visual native block dictionary, 120 static PRG banks.
Each bank indexes one 2x2 or 4x2 tile neighborhood by global source
camera state, then maps to 256 actual native codeword patterns.
Rate allocation chooses lower-error large blocks, not route-specific.
The 6502 decodes the dictionary before safe forced blank.
"""
import argparse,json,sys,math,hashlib
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from sklearn.cluster import MiniBatchKMeans
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('--workers',type=int,default=7);a=p.parse_args();B=Path(a.build)
G=json.load(open(B/'atlas-map.json'));N=G['state_count'];assert N<=8192
At=np.load(B/'direct-attrs.npy')
n0=np.array([[[0,0,0],[86,29,0],[79,79,79],[153,78,0]],[[0,0,0],[51,53,0],[79,79,79],[107,109,0]],[[0,0,0],[0,42,136],[79,79,79],[21,95,217]],[[0,0,0],[79,79,79],[102,102,102],[173,173,173]]],np.float32)
n1=np.array([[[16,16,16],[98,22,0],[88,88,88],[172,64,20]],[[16,16,16],[68,36,0],[88,88,88],[120,100,0]],[[16,16,16],[0,38,142],[88,88,88],[32,92,220]],[[16,16,16],[88,88,88],[108,108,108],[170,170,170]]],np.float32)
P=(n0+n1)*.5;L=np.array([.2126,.7152,.0722],np.float32)
C=np.fromfile(B/'tiles.chr',np.uint8).reshape(64,256,2,8);z=np.unpackbits(C[:62,:240],axis=-1);pat=(z[:,:,0]+2*z[:,:,1]).reshape(62,240,8,8)
tile=np.zeros((240,256,8,8,3),np.float32)
for k in range(4):tile[:,k*64:k*64+62]=P[k][pat].transpose(1,0,2,3,4)
def feat(X):
 M=X.reshape(*X.shape[:-3],4,2,4,2,3).mean((-4,-2));l=M@L
 K=M.reshape(*M.shape[:-3],2,2,2,2,3).mean((-4,-2))
 return np.concatenate([K.reshape(*K.shape[:-3],12)*2.4,l.reshape(*l.shape[:-2],16)*.8,np.diff(l,axis=-1).reshape(*l.shape[:-2],12)*.9,np.diff(l,axis=-2).reshape(*l.shape[:-2],12)*.9],axis=-1)
F=feat(tile)
med=np.load(B/'medoid-map.npy');axis=np.load(B/'axis-map.npy')
W0=np.empty(N,np.float32);W0[:G['base_state_count']]=np.repeat(np.bincount(med[med<255],minlength=G['base_medoid_count']),32)
for ori,off,n in G['axis_offsets']:
 mm=axis[ori%4];W0[off:off+n]=np.bincount(mm[mm<65535],minlength=n)
assert np.all(W0>0) and W0.sum()==G['legal_count']*40
# Weight by sqrt of true physical coverage so densely sampled
# depth states retain influence while all physical/yaw cells count.
W=np.sqrt(W0);W=W/W.mean()
def init():
 global source
 source=np.load(B/'source-views.npy',mmap_mode='r')
def block(ids):
 g=ids%240
 Q=At[:,ids]
 X=np.stack([source[:,(i//32)*8:(i//32)*8+8,(i%32)*8:(i%32)*8+8]for i in ids],axis=1).astype(np.float32)
 X=255*np.power(X/255,.78)
 S=feat(X).reshape(N,-1);D=F[g[None,:],Q].reshape(N,-1)
 km=MiniBatchKMeans(n_clusters=256,random_state=1907+int(ids[0])*17+len(ids),n_init=1,max_iter=35,batch_size=512,init_size=1536)
 km.fit(S,sample_weight=W);lab=km.predict(S)
 cb=[];centers=[]
 for i in range(256):
  members=np.flatnonzero(lab==i)
  if not len(members):continue
  mu=np.average(S[members],axis=0,weights=W[members])
  # Candidate medoid is an already legal actual source selector
  # patch, minimizing distance to the source cluster centroid.
  j=members[int(np.argmin(((D[members]-mu)**2).sum(1)))]
  cb.append(Q[j]);centers.append(D[j])
 cb=np.array(cb,np.uint8);C=np.array(centers,np.float32)
 loss=np.maximum(0,(S*S).sum(1)[:,None]+(C*C).sum(1)[None]-2*S@C.T)
 ch=np.argmin(loss,axis=1).astype(np.uint8);pred=cb[ch]
 def low(z):return z.reshape(*z.shape[:-3],2,4,2,4,3).mean((-4,-2))
 U=low(X);V=low(tile[g[None,:],pred]);direct=low(tile[g[None,:],Q]);m=((U-V)**2).mean((1,2,3,4));d=((U-direct)**2).mean((1,2,3,4))
 return cb,ch,dict(codewords=len(cb),mean_source_MSE=float(m.mean()),weighted_source_MSE=float(np.average(m,weights=W0)),direct_source_MSE=float(d.mean()),weighted_direct_MSE=float(np.average(d,weights=W0)),mean_raw_RGB_MSE=float(((X-tile[g[None,:],pred])**2).mean()),exact_direct_selectors=float(np.mean(pred==Q)))
def one(job):
 j,ids=job;b,c,r=block(ids);return j,ids,b,c,r
if __name__=='__main__':
 blocks=[];jobs=[]
 for y in range(0,18,2):
  for x in range(0,32,4):
   i=len(blocks);ids=np.array([(y+j)*32+x+k for j in range(2)for k in range(4)])
   a0=ids[[0,1,4,5]];a1=ids[[2,3,6,7]]
   blocks.append((ids,a0,a1));jobs.extend([(i*3,ids),(i*3+1,a0),(i*3+2,a1)])
 C={}
 with Pool(a.workers,initializer=init)as pool:
  for i,(j,ids,b,ch,r)in enumerate(pool.imap_unordered(one,jobs,chunksize=1),1):
   C[j]=(ids,b,ch,r)
   if i%12==0:print(i,'/',len(jobs),'independent native neighborhood fits',file=sys.stderr,flush=True)
 # 103 index banks; 18 full dictionary banks; five map banks.
 # Separate banked dictionary planes let each region carry up to
 # 8192 actual source view indices, no new hardware.
 penalties=[]
 for i in range(len(blocks)):
  a0=C[i*3][3]['weighted_source_MSE'];b0=C[i*3+1][3]['weighted_source_MSE'];b1=C[i*3+2][3]['weighted_source_MSE']
  penalties.append((a0-(b0+b1)/2,i))
 merged={i for _,i in sorted(penalties)[:41]}
 encoded=np.zeros((N,576),np.uint8);decoder='decodeView:\n';reports=[];flat=[]
 for i in range(len(blocks)):
  flat.extend([3*i] if i in merged else [3*i+1,3*i+2])
 assert len(flat)==103
 # Pack larger 2048-byte dictionaries first, then 1024-byte
 # dictionaries, exact fit in eighteen ordinary 8KiB PRG banks.
 pack=bytearray();loc={}
 for bank,j in sorted(enumerate(flat),key=lambda q:-len(C[q[1]][0])):
  ids,cb,ch,r=C[j];K=len(ids);pc=np.zeros((256,K),np.uint8);pc[:len(cb)]=cb
  loc[bank]=(103+len(pack)//8192,len(pack)%8192)
  assert len(pack)%8192+K*256<=8192
  pack.extend(pc.T.copy().tobytes())
 assert len(pack)==18*8192
 for b in range(18):(B/f'view{103+b}.bin').write_bytes(pack[b*8192:(b+1)*8192])
 for bank,j in enumerate(flat):
  ids,cb,ch,r=C[j];K=len(ids);dBank,dOff=loc[bank]
  (B/f'view{bank}.bin').write_bytes(ch.tobytes()+b'\xff'*(8192-N));encoded[:,ids]=cb[ch]
  reports.append(dict(bank=bank,source_block=j,tiles=ids.tolist(),selector_states=N,dict_bytes=K*256,dict_bank=dBank,dict_offset=dOff,**r))
 last=-1
 for r in sorted(reports,key=lambda q:(q['dict_bank'],q['dict_offset'])):
  db,do=r['dict_bank'],r['dict_offset']
  if db!=last:decoder+=f' lda #${db+128:02x}\n sta $5115\n';last=db
  decoder+=f' lda #${r["bank"]+128:02x}\n sta $5114\n lda (statePtr),y\n tax\n'
  for k,v in enumerate(r['tiles']):decoder+=f' lda ${0xa000+do+256*k:04x},x\n sta drawbuf+{int(v)}\n'
 decoder+=' rts\n';(B/'decoder.inc').write_text(decoder);np.save(B/'shared-attrs.npy',encoded)
 assert sorted(t for r in reports for t in r['tiles'])==list(range(576))
 q=dict(state_count=N,region_banks=103,merged_4x2=41,split_2x2=62,index_bytes=N*103,dictionary_bytes=576*256,physical_view_PRG_bytes=121*8192,dictionary_padding_bytes=121*8192-N*103-576*256,mean_source_MSE=float(np.average([r['mean_source_MSE']for r in reports],weights=[len(r['tiles'])for r in reports])),mean_direct_source_MSE=float(np.average([r['direct_source_MSE']for r in reports],weights=[len(r['tiles'])for r in reports])),weighted_source_MSE=float(np.average([r['weighted_source_MSE']for r in reports],weights=[len(r['tiles'])for r in reports])),weighted_direct_source_MSE=float(np.average([r['weighted_direct_MSE']for r in reports],weights=[len(r['tiles'])for r in reports])),merged_regions=sorted(merged),all_blocks=reports,all_candidate_penalties=sorted(penalties),note='Exact native CHR retained. 256 shared native selector neighborhoods, adaptively 2x2 or 4x2, codec fits whole expanded geometry state set with sqrt of physical source-cell coverage. Native bank $8000 index lookup, separately mapped dictionary planes $a000...; fixed 6502 code rebuilds selector buffer. Source data not loaded at runtime.')
 (B/'blocks.json').write_text(json.dumps(q,indent=2))
 print(json.dumps({k:v for k,v in q.items()if k not in ('all_blocks','all_candidate_penalties')},indent=2))
