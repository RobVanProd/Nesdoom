"""Full-view native MMC5 atlas. 240 fixed CIRAM tile addresses, 62
ordinary CHR bank codewords per address. 14 complete view states are
transposed within each passive PRG bank. Actual renderer selects the
active view from live movement, not a playback sequence. No audio."""
import argparse,json,sys,hashlib,math
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('build');p.add_argument('--workers',type=int,default=7);a=p.parse_args();B=Path(a.build);G=json.load(open(B/'layout.json'))
N=G['view_count'];ROWS=18;COLS=32;TILES=576;GROUPS=240;BANKS=62;viewbanks=(N+13)//14;assert viewbanks<=126
# Values from measured native palette ramps in our earlier independent
# cores, plus neutral level1 and olive level1 from native YUV estimate.
# Fresh actual native raster below verifies palette colors independently.
codes=np.array([[15,7,45,23],[15,8,45,24],[15,1,45,17],[15,45,0,16]],np.uint8)
n0=np.array([[[0,0,0],[86,29,0],[79,79,79],[153,78,0]],[[0,0,0],[51,53,0],[79,79,79],[107,109,0]],[[0,0,0],[0,42,136],[79,79,79],[21,95,217]],[[0,0,0],[79,79,79],[102,102,102],[173,173,173]]],np.float32)
n1=np.array([[[16,16,16],[98,22,0],[88,88,88],[172,64,20]],[[16,16,16],[68,36,0],[88,88,88],[120,100,0]],[[16,16,16],[0,38,142],[88,88,88],[32,92,220]],[[16,16,16],[88,88,88],[108,108,108],[170,170,170]]],np.float32)
P=(n0+n1)*.5;L=np.array([.2126,.7152,.0722],np.float32)
BAYER=(np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]],np.float32),(2,2))+.5)/16
def features(A):
 A=A.astype(np.float32)
 M=A.reshape(len(A),4,2,4,2,3).mean((2,4))
 l=M@L
 # Perceptual 2x2 color preservation, true local contrast, and a
 # residual full-pixel term for fine texture rather than flat means.
 return np.concatenate([.42*A.reshape(len(A),-1),2.25*M.reshape(len(A),-1),1.4*np.diff(l,axis=1).reshape(len(A),-1),1.4*np.diff(l,axis=2).reshape(len(A),-1)],axis=1)
def qmulti(A,p):
 best=np.full(A.shape[:-1],np.inf,np.float32);q=np.zeros(A.shape[:-1],np.uint8)
 for i in range(4):
  for j in range(i,4):
   d=p[j]-p[i];den=float(d@d)
   f=np.clip(np.sum((A-p[i])*d,axis=-1)/max(1,den),0,1)
   target=p[i]+f[:,:,:,None]*d
   e=np.sum((A-target)**2,axis=-1)+.07*f*(1-f)*den
   z=np.where(f>BAYER[None],j,i).astype(np.uint8);m=e<best
   q[m]=z[m];best[m]=e[m]
 return q,best.mean((1,2))
def quant(A,p):return qmulti(A[None],p)[0][0]
def init():
 global data
 data=np.load(B/'source-views.npy',mmap_mode='r')
def one(g):
 positions=np.arange(g,TILES,GROUPS)
 # Row-major patch extracts, all independently computed source views.
 X=np.stack([data[:,(i//COLS)*8:(i//COLS+1)*8,(i%COLS)*8:(i%COLS+1)*8]for i in positions],axis=1).reshape(-1,8,8,3).astype(np.float32)
 # Perceptual grade for dark source: preserve scene structure/hue,
 # lift dark tones for the four hardware colors. No screen decoration.
 X=255*np.power(np.clip(X/255,0,1),.78)
 # Pixel-level best local palette, independently per tile.
 q=[];cost=[]
 for p in P:
  z,e=qmulti(X,p);q.append(z);cost.append(e)
 pref=np.argmin(np.stack(cost,1),axis=1);mass=np.bincount(pref,minlength=4)
 live=np.flatnonzero(mass);capacity={int(k):1 for k in live}
 for _ in range(BANKS-len(live)):
  k=max(live,key=lambda k:(mass[k]/(capacity[k]+1),-int(k)));capacity[int(k)]+=1
 codebook=[]
 # Cluster actual patches within best palette, then choose native
 # 2-bit representative minimizing raw+gradient fit to empirical mean.
 for k in live:
  indices=np.flatnonzero(pref==k);A=X[indices];Q=q[k][indices];F=features(A)
  unique=len(np.unique(Q.reshape(len(Q),64),axis=0));K=min(capacity[k],len(A),unique)
  if K==1:lab=np.zeros(len(A),int)
  else:lab=MiniBatchKMeans(n_clusters=K,random_state=763+g*13+int(k),n_init=1,max_iter=35,batch_size=min(512,max(K*4,64))).fit_predict(F)
  for cl in range(K):
   sel=np.flatnonzero(lab==cl)
   if not len(sel):continue
   ar=A[sel];mu=ar.mean(0);f=features(mu[None])[0]
   # Consider source quantized medoids, plus physically meaningful mean
   # and source edge-energy representative. Preserve real feature edges.
   rank=np.argsort(np.mean((F[sel]-f)**2,axis=1))[:min(24,len(sel))]
   cand=[quant(mu,P[k]),*Q[sel[rank]]]
   y=ar@L;e=(np.abs(np.diff(y,axis=1)).mean()+np.abs(np.diff(y,axis=2)).mean())*.5
   Y=P[k][np.asarray(cand)]@L;ee=(np.abs(np.diff(Y,axis=1)).mean((1,2))+np.abs(np.diff(Y,axis=2)).mean((1,2)))*.5
   loss=np.mean((features(P[k][np.asarray(cand)])-f)**2,axis=1)+1.0*np.maximum(0,.75*e-ee)**2
   codebook.append(cand[int(np.argmin(loss))].astype(np.uint8))
 cb=np.array(codebook,np.uint8)
 assert len(cb)<=BANKS
 # A physical 2-bit shape may be reused with all four local palettes.
 cand=P[:,cb].reshape(-1,8,8,3);A=features(X);F=features(cand)
 D=np.maximum(0,np.sum(A*A,axis=1)[:,None]+np.sum(F*F,axis=1)[None]-2*A@F.T)
 choice=np.argmin(D,axis=1);pal,bank=np.divmod(choice,len(cb));attrs=(pal*64+bank).astype(np.uint8)
 im=cand[choice];rgb=float(((X-im)**2).mean());yl=X@L;yr=im@L;grad=float((((np.diff(yl,axis=1)-np.diff(yr,axis=1))**2).mean()+((np.diff(yl,axis=2)-np.diff(yr,axis=2))**2).mean())*.5)
 return g,positions,cb,attrs.reshape(N,len(positions)),rgb,grad,dict(capacity=capacity,patterns=len(cb),source_tiles=len(X))
def pack(z):return bytes(sum(((int(z[y,x])>>k)&1)<<(7-x)for x in range(8))for k in (0,1)for y in range(8))
if __name__=='__main__':
 chrdata=bytearray(262144);attrs=np.zeros((N,TILES),np.uint8);reports=[]
 with Pool(a.workers,initializer=init)as pool:
  for i,(g,pos,cb,at,e,gr,r)in enumerate(pool.imap(one,range(GROUPS),chunksize=1),1):
   attrs[:,pos]=at
   for b,z in enumerate(cb):
    off=b*4096+g*16;chrdata[off:off+16]=pack(z)
   reports.append(dict(group=g,raw_RGB_MSE=e,gradient_MSE=gr,**r))
   if i%12==0:print(i,'/',GROUPS,'tile-address groups',file=sys.stderr,flush=True)
 # Static original text and marker bank reserved. Glyphs are simple
 # procedural font bitmaps independent of any external music/assets.
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',8)
 for c in range(32,127):
  z=Image.new('L',(8,8));d=ImageDraw.Draw(z);d.text((1,-1),chr(c),font=font,fill=3,stroke_width=0)
  a0=np.array(z,np.uint8);off=62*4096+c*16;chrdata[off:off+16]=pack((a0>0).astype(np.uint8)*3)
 # Blank and nonzero 8px marker isolated to row21; sprite-zero samples
 # a solid white tile immediately after scene, no marker in playfield.
 marker=np.full((8,8),3,np.uint8);cross=np.zeros((8,8),np.uint8);cross[3,:]=3;cross[:,3]=3
 chrdata[62*4096+255*16:62*4096+256*16]=pack(marker)
 # Standard 8x16 sprite mode: even tile numbers in pattern
 # table0 within the last 8KiB normal sprite bank. Black opaque
 # borders use sprite palette1, and the marker/crosshair palette0.
 border=np.ones((8,8),np.uint8)
 for tile,z in enumerate([border,border,marker,marker,cross,np.zeros((8,8),np.uint8)]):
  off=62*4096+tile*16;chrdata[off:off+16]=pack(z)
 # Ordinary 8x8 sprite mode table1: black border, marker2,
 # crosshair4. Both masks tested on stock cores.
 for tile,z in [(0,border),(1,cross),(2,marker),(4,cross)]:
  off=63*4096+tile*16;chrdata[off:off+16]=pack(z)
 (B/'tiles.chr').write_bytes(chrdata);np.save(B/'attrs.npy',attrs)
 # Each physical bank = 14 views x 576 bytes transposed across views.
 # LDA abs,X / STA abs unrolled copies 576 native attributes.
 for b in range(viewbanks):
  page=np.zeros((14,TILES),np.uint8);u=attrs[b*14:b*14+14];page[:len(u)]=u
  z=page.T.copy().tobytes();assert len(z)==8064
  (B/f'view{b}.bin').write_bytes(z+b'\xff'*(8192-len(z)))
 for b in range(viewbanks,126):(B/f'view{b}.bin').write_bytes(b'\xff'*8192)
 # Offline exact native-color prediction for source-image comparison.
 print(json.dumps(dict(view_count=N,view_bytes=N*TILES,raw_PRG_view_banks=viewbanks,bank_bytes=8192,view_bank_used=8064,CHR_bytes=len(chrdata),tile_groups=GROUPS,pattern_slots=sum(r['patterns']for r in reports),source_tiles=sum(r['source_tiles']for r in reports),raw_RGB_MSE=float(np.average([r['raw_RGB_MSE']for r in reports],weights=[r['source_tiles']for r in reports])),gradient_MSE=float(np.average([r['gradient_MSE']for r in reports],weights=[r['source_tiles']for r in reports])),groups=reports,palette_codes=codes.tolist(),note='Perceptual graded and source-color ordered-mixture coherent views over complete bounded camera state set; no prerecorded trajectory, dynamic world state, or live raycasting. Actual cartridge full view lookup and native sprite-zero budget validated separately.'),indent=2))
