"""AFTERIMAGE / CloseCall. Python 3, Pillow, numpy, ffmpeg (libx264)."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np, math, sys, subprocess, os, functools, multiprocessing as mp
from pathlib import Path
from math import pi,sin,cos
W,H,S,FPS = 720,960,2,30
X,Y=360,460
L=30
N=16
A=np.array([complex(i-7.5,j-7.5) for i in range(N) for j in range(N)])
ii,jj=np.triu_indices(len(A),1)
D=np.abs((A[ii]-A[jj]))
d=.8 # diameter in pitches
crossings=np.where(D/np.sqrt(2)<d)[0]
assert len(crossings)==480 and D.min()==1 and np.all(D[crossings]==1)
lo=(1-math.sqrt(2*d*d-1))/2
hi=1-lo
def z(t,arc):return complex(cos(t*pi/2),sin(t*pi/2)) if arc else complex(1-t,t)
def hits(t,arc):return np.flatnonzero(D*abs(z(t,arc))<=d)
def check():
 for arc in (0,1):
  for t in np.linspace(0,1,1001):
   assert len(hits(t,arc))==(480 if not arc and lo<t<hi else 0)
 for t in [0,1]: assert np.allclose(A*z(t,True),A*z(t,False))
 print('256 centers,',len(ii),'pairs; straight contacts at',lo,hi,'rotation minimum spacing 1.0 diameters of 0.8 pitch',flush=True)
def mix(a,b,q):return tuple(round(i+(j-i)*q) for i,j in zip(a,b))
ice=(74,245,225);fg=(248,247,245);sub=(164,179,196);red=(255,88,57);bg=(8,12,20);yellow=(255,210,102)
pal=[(164,123,255),(101,134,255),(63,206,255),ice,(176,255,145)]
def colour(c):
 f=(c.real+7.5+(c.imag+7.5)*.37)/20.55*3.999
 return mix(pal[int(f)],pal[int(f)+1],f%1)
colors=[colour(c) for c in A]
def xy(a,b):return round(S*a),round(S*b)
def pos(c):return xy(X+c.real*L,Y+c.imag*L)
def box(p,r):x,y=p;return (x-S*r,y-S*r,x+S*r,y+S*r)
@functools.lru_cache(None)
def font(sz,mono):
 path=Path('/usr/share/fonts/truetype/artifacts')/('dm-mono/DMMono_400Regular.ttf' if mono else 'space-grotesk/SpaceGrotesk_700Bold.ttf')
 return ImageFont.truetype(path if path.exists() else ('DejaVuSansMono.ttf' if mono else 'DejaVuSans-Bold.ttf'),sz*S)
def txt(g,x,y,s,sz,c=fg,anchor='lm',mono=False):
 while g.textlength(s,font(sz,mono))>655*S:sz-=1
 g.text(xy(x,y),s,c,font(sz,mono),anchor=anchor)
def line(g,x,y,u,v,c,w=1):g.line([xy(x,y),xy(u,v)],c,round(w*S))
def backdrop():
 y,x=np.ogrid[:H*S,:W*S];a=np.exp(-((y/S-Y)**2+(x/S-X)**2)/92000)
 arr=bg+a[:,:,None]*np.array([4,9,15])+np.random.default_rng(9).normal(0,1.55,(*a.shape,1))
 im=Image.fromarray(arr.clip(0,255).astype('uint8'));g=ImageDraw.Draw(im)
 for i in range(-11,12):
  for j in range(-10,11):
   p=xy(X+i*30,Y+j*30)
   g.ellipse(box(p,.85),(48,63,79))
 for i in range(120):
  b=2*pi*i/120
  g.line([pos(r*complex(cos(b),sin(b))) for r in (11,10.65 if i%5==0 else 10.88)],(66,84,105),2)
 for x,y,u,v in [(31,134,1,1),(689,134,-1,1),(31,786,1,-1),(689,786,-1,-1)]:
  line(g,x,y,x+u*14,y,sub);line(g,x,y,x,y+v*14,sub)
 return im
base=backdrop()
def ease(t):return .5-.5*cos(pi*min(1,max(0,t)))
def story(s):
 if s<2.5:return int(s/.625)%2,0,'256 robots. Any overlaps?','1 HZ LOG',0
 if s<7.3:
  t= .5*ease((s-2.5)/1.5)+.5*ease((s-5.6)/1.7)
  return t,0,('Take the shortest path.' if t<lo else '480 pairs overlap.' if t<=hi else 'Gone by the next sample.'),'STRAIGHT',1
 if s<8.4:return 1-ease((s-7.3)/1.1),0,'Rewind. Same endpoints.','REWIND',1
 if s<12.1:return ease((s-8.6)/3.3),1,'Now turn together.','ROTATION',1
 if s<14.5:return ease((s-12.1)/2.4),0,'Same logs. 480 overlaps.','STRAIGHT',1
 return ease((s-14.5)/2.4),1,'Same logs. Zero overlaps.','ROTATION',1
def frame(i):
 s=i/FPS;t,arc,title,name,paths=story(s);a=z(t,arc);arr=A*a
 active=hits(t,arc);n=len(active);c=red if n else ice
 im=base.copy();g=ImageDraw.Draw(im)
 # motion histories
 if paths:
  for idx,(u,col) in enumerate(zip(A,colors)):
   if idx%2 and (idx//16)%2: continue
   track=[pos(u*z(t*k/19,arc)) for k in range(20)]
   g.line(track,fill=mix(bg,col,.21),width=2)
   if idx%16 in (0,15) or idx//16 in (0,15):
    g.line(track,fill=mix(bg,col,.48),width=3)
    g.ellipse(box(pos(u),2),col)
 # circles at true scale, directional hue keyed to ID
 for idx,(u,col) in enumerate(zip(arr,colors)):
  p=pos(u);outer=(255,53,28) if n else col
  g.ellipse(box(p,12),fill=mix(bg,outer,.14),outline=outer,width=3)
  g.ellipse(box(p,6.25),red if n else col);g.ellipse(box(p,2),yellow if n else fg)
 if n:
  for k in active:
   p=pos(.5*(arr[ii[k]]+arr[jj[k]]))
   g.ellipse(box(p,2.65),fill=(255,103,54));g.ellipse(box(p,1.25),fill=fg)
  phase=(1 if s>=12 else min(1,(s-3)/.65))
  if 0<phase<1:
   for u in arr:
    if max(abs(u.real),abs(u.imag))<5:continue
    g.line([pos(u*(1+phase*.25)),pos(u*(1+phase*.6))],mix(red,bg,phase),2)
 small=im.resize((W//3,H//3),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(3.2))
 im=im.resize((W,H),Image.Resampling.LANCZOS)
 im=ImageChops.add(im,small.resize((W,H),Image.Resampling.BILINEAR),scale=1,offset=-12)
 # type overlay
 typ=Image.new('RGBA',xy(W,H));g=ImageDraw.Draw(typ)
 txt(g,32,39,'CLOSECALL   /   SIMULATION',18,sub,'lm',True)
 txt(g,688,39,name,18,c,'rm',True)
 txt(g,30,87,title,52)
 txt(g,32,155,'A' if t==0 else 'B' if t==1 else 'B to A' if name=='REWIND' else 'A to B',20,fg,'lm',True)
 txt(g,688,155,f'{round(t*1000):04d} ms',20,fg,'rm',True)
 txt(g,32,762,'PAIRS IN CONTACT',17,sub,'lm',True)
 txt(g,688,756,str(n),40,c,'rm')
 # collision band
 l=60;r=660;y=852
 line(g,l,y,r,y,(65,76,91),2)
 if paths and not arc:
  g.rectangle(xy(l+600*lo,y-12)+xy(l+600*hi,y+12),fill=(77,31,32))
  line(g,l+600*lo,y,l+600*hi,y,red,2)
 if paths and arc: line(g,l,y,r,y,ice,2)
 for x in (l,r):
  g.ellipse(box(xy(x,y),8),bg,ice,width=4)
  txt(g,x,895,'0 s' if x==l else '1 s',20,sub,'mm',True)
 g.ellipse(box(xy(l+t*600,y),7),fg)
 txt(g,360,894,('Only the endpoints were logged.' if not paths else ('No overlap at any time' if arc else 'Overlap: 235–765 ms')),24,ice if arc else red if paths else fg,'mm')
 im.paste(typ.resize((W,H),Image.Resampling.LANCZOS),(0,0),typ.getchannel('A').resize((W,H),Image.Resampling.BILINEAR))
 return im
def buf(i):return frame(i).tobytes()
if __name__=='__main__':
 check()
 if 'check' in sys.argv:
  grid=Image.new('RGB',(1080,960))
  for j,s in enumerate([0,3,4.5,7,10,16.5]):
   grid.paste(frame(round(FPS*s)).resize((360,480)),(j%3*360,j//3*480))
  grid.save('preview.jpg',quality=94);exit()
 with mp.get_context('fork').Pool(5) as pool:
  f=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-threads','3','-crf','25','-maxrate','2050k','-bufsize','2600k','-pix_fmt','yuv420p','-movflags','+faststart','CloseCall-Afterimage.mp4'],stdin=subprocess.PIPE)
  for data in pool.imap(buf,range(FPS*17)):f.stdin.write(data)
  f.stdin.close();assert f.wait()==0
