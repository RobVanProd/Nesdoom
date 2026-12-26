"""Import the owner's actual Doom status art into ordinary MMC5 CHR tile
patterns, using only a previously unused slice of extended BG bank 61.
All face/digit choices at runtime derive from live 6502 state.
"""
import argparse,struct,zipfile,json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
p=argparse.ArgumentParser();p.add_argument('wad');p.add_argument('build');a=p.parse_args();d=Path(a.build)
b=Path(a.wad).read_bytes()
if b.startswith(b'PK'):
 with zipfile.ZipFile(a.wad) as z:b=z.read(next(n for n in z.namelist()if n.upper().endswith('DOOM1.WAD')))
_,n,off=struct.unpack_from('<4sII',b);lumps={}
for i in range(n):
 o,L,k=struct.unpack_from('<II8s',b,off+16*i);lumps[k.rstrip(b'\0').decode()]=b[o:o+L]
pal=np.frombuffer(lumps['PLAYPAL'][:768],np.uint8).reshape(256,3)
def patch(k):
 q=lumps[k];w,h,_,_=struct.unpack_from('<hhhh',q);img=Image.new('RGBA',(w,h));px=img.load()
 for x in range(w):
  o=struct.unpack_from('<I',q,8+4*x)[0]
  while q[o]!=255:
   y,m=q[o:o+2];o+=3
   for j,z in enumerate(q[o:o+m]):
    if y+j<h:px[x,y+j]=tuple(int(v)for v in pal[z])+(255,)
   o+=m+1
 return img
bar=patch('STBAR').convert('RGB');L=Image.Resampling.LANCZOS
canvas=Image.new('RGB',(256,24));
for x,w,lo,hi in [(0,56,0,47),(56,56,47,105),(112,32,143,178),(144,48,105,143)]:canvas.paste(bar.crop((lo,0,hi,32)).resize((w,24),L),(x,0))
# Right-hand region keeps real source metal, without unsupported armor/weapon labels.
metal=bar.crop((177,2,235,20)).resize((64,24),L);canvas.paste(metal,(192,0))
q=np.asarray(canvas.convert('L')).copy();gray=np.digitize(q,[25,75,140]).astype(np.uint8)
# Source numeric glyphs have shared black backdrop and warm hardware palette.
# The dark box is tile-aligned, not an extra texture upload.
cols=[2,9,20]
for c in cols:gray[:16,c*8:(c+2)*8]=0
# Source face in its central real WAD status-panel opening.
gray[:,14*8:18*8]=0
faces=['STFST00','STFST20','STFST40','STFDEAD0']
# Face uses ordinary warm palette 0, the same one already present in gameplay.
# The face is deliberately 24 pixels high in the actual 3-row HUD.
facecols=range(14,18);ids={};patterns=[]
def alloc(v):
 key=bytes(v.ravel());i=ids.get(key)
 if i is None:i=len(patterns);ids[key]=i;patterns.append(np.array(v,dtype=np.uint8,copy=True))
 return i
def tilemap(im):return [alloc(im[y:y+8,x:x+8])for y in range(0,im.shape[0],8)for x in range(0,im.shape[1],8)]
faceids=[]
for k in faces:
 im=patch(k).resize((24,24),L);v=np.asarray(im);palette=np.array([[0,0,0],[79,79,79],[102,102,102],[153,78,0]],dtype=float);f=np.argmin(((v[:,:,:3,None].transpose(0,1,3,2).astype(float)-palette[None,None,:,:])**2).sum(axis=3),axis=2).astype(np.uint8);f[v[:,:,3]<96]=0;g=np.zeros((24,32),np.uint8);g[:,4:28]=f;faceids.extend(tilemap(g))
digit0=[];digit1=[]
for j in range(10):
 im=patch(f'STTNUM{j}');v=np.asarray(im);R=v[:,:,0].astype(int);G=v[:,:,1].astype(int);body=((v[:,:,3]>=96)&(R>84)&(R>G+20)).astype(np.uint8)*255;mask=np.asarray(Image.fromarray(body).resize((8,16),L));f=np.zeros((16,8),np.uint8);f[mask>=85]=3
 z=tilemap(f);digit0.append(z[0]);digit1.append(z[1])
# Original source lettering, scaled to one 8px row, centered in right panel.
def text_mask(t):
 glyphs=[]
 for c in t:
  if c==' ':glyphs.append(np.zeros((7,4),np.uint8));continue
  im=patch(f'STCFN{ord(c):03d}');v=np.asarray(im);R=v[:,:,0].astype(int);G=v[:,:,1].astype(int)
  body=((v[:,:,3]>=80)&(R>100)&(R>G+20)).astype(np.uint8)
  if body.any():
   yy,xx=np.where(body);body=body[min(yy):max(yy)+1,min(xx):max(xx)+1]
  if body.shape[0]!=7:body=np.asarray(Image.fromarray(body*255).resize((body.shape[1],7),Image.Resampling.NEAREST))//255
  glyphs.append(body)
 out=np.concatenate([np.zeros((7,1),np.uint8)]+[v for g in glyphs for v in (g,np.zeros((7,1),np.uint8))],axis=1)
 return np.pad(out,((0,1),(0,0)))
def text_on(panel,t):
 mask=text_mask(t);h,w=mask.shape
 if w>panel.shape[1]-2:mask=np.asarray(Image.fromarray(mask*255).resize((panel.shape[1]-2,8),Image.Resampling.NEAREST))//255;w=mask.shape[1]
 x=(panel.shape[1]-w)//2;panel[:,x:x+w][mask>0]=3
# Make the real counters readable with source red glyph strokes, not their
# opaque backing shadow. Keep the source metal around true numeric fields.
for x,w,label in [(0,56,'AMMO'),(56,56,'HEALTH'),(144,48,'FRAG')]:
 gray[16:24,x+2:x+w-2]=1;text_on(gray[16:24,x+2:x+w-2],label)
msgids=[]
for lines in [('E1M1','A FIRE','B USE'),('E1M1','CLEARED','START'),('E1M1','YOU DIED','START')]:
 panel=gray[:,192:256].copy()
 for i,t in enumerate(lines):
  panel[i*8:i*8+8,2:62]=1;text_on(panel[i*8:i*8+8,2:62],t)
 msgids.extend(tilemap(panel))
base=[];attrs=[]
for row in range(3):
 for col in range(32):
  attr=0xc0|61
  if 14<=col<18:k=faceids[row*4+col-14];attr=61
  elif col>=24:k=msgids[row*8+col-24]
  elif row<2 and any(c<=col<c+2 for c in cols):
   n=next(i for i,c in enumerate(cols)if c<=col<c+2);v=divmod((40,99,0)[n],10)[col-cols[n]];k=(digit0 if row==0 else digit1)[v];attr=61
  else:k=alloc(gray[row*8:row*8+8,col*8:col*8+8])
  base.append(k);attrs.append(attr)
# Only tile indices 0..159 are assigned. These ordinary CHR addresses are
# unused by the previously qualified row-bank renderer (which uses 160..177).
assert len(patterns)<=160,len(patterns)
r=bytearray((d/'tiles-exram-rich.chr').read_bytes());start=61*4096
assert not any(r[start:start+16*len(patterns)]),'HUD would overwrite existing nonblank CHR art'
def planar(q):return bytes(sum(((int(q[y,x])>>bit)&1)<<(7-x)for x in range(8))for bit in(0,1)for y in range(8))
pat=b''.join(planar(q)for q in patterns);r[start:start+len(pat)]=pat;(d/'tiles-exram-hud.chr').write_bytes(r)
with (d/'hud.inc').open('w')as f:
 def arr(k,z):f.write(k+':\n');f.write(''.join('.byte '+','.join(map(str,z[i:i+16]))+'\n'for i in range(0,len(z),16)))
 for k,z in [('hudMap',base),('hudAttrs',attrs),('hudDigitTop',digit0),('hudDigitBottom',digit1),('hudFaces',faceids),('hudMessages',msgids)]:arr(k,z)
(d/'hud-preview.json').write_text(json.dumps({'bank':61,'tiles':len(patterns),'digits_top':digit0,'digits_bottom':digit1,'faces':faceids,'messages':msgids,'map':base,'attrs':attrs,'source_faces':faces,'source_digit_lumps':[f'STTNUM{j}'for j in range(10)]},indent=2))
# Offline design preview only. This is not an emulator capture.
pre=np.zeros((24,256,3),np.uint8);P=[np.array([[0,0,0],[79,79,79],[102,102,102],[153,78,0]]),np.array([[0,0,0],[79,79,79],[102,102,102],[255,255,255]])]
for i,k in enumerate(base):pre[(i//32)*8:(i//32+1)*8,(i%32)*8:(i%32+1)*8]=P[attrs[i]>>6!=0][patterns[k]]
Image.fromarray(pre).resize((1024,96),Image.Resampling.NEAREST).save(d/'hud-design-preview.png')
print(json.dumps({'bank':61,'unique_ordinary_8px_tiles':len(patterns),'pattern_bytes':len(pat),'source_faces':faces,'source_digit_count':10,'unchanged_BG_row_patterns_160_to_177':True},indent=2))
