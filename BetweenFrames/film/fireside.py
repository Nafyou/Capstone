"""Silent, short CloseCall prediction challenge made from original 17 s animation.
Usage: python fireside.py [CloseCall-Afterimage.mp4]
Requires ffmpeg, Pillow, NumPy. All objects are synthetic simulated discs.
"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,subprocess as sp,math,sys,os
from pathlib import Path
W,H,FPS=540,720,24
source=Path(sys.argv[1] if len(sys.argv)>1 else 'CloseCall-Afterimage.mp4')
raw=sp.check_output(['ffmpeg','-v','error','-i',str(source),'-vf','crop=680:628:20:144,scale=492:454,fps=24','-f','rawvideo','-pix_fmt','rgb24','-'])
frames=np.frombuffer(raw,dtype=np.uint8).reshape((-1,454,492,3))
assert len(frames)>=405
fonts={}
def f(size,mono=False):
 key=(size,mono)
 if key not in fonts: fonts[key]=ImageFont.truetype('/usr/share/fonts/truetype/artifacts/'+('dm-mono/DMMono_400Regular.ttf' if mono else 'space-grotesk/SpaceGrotesk_700Bold.ttf'),size)
 return fonts[key]
BG=(19,14,13); cream=(255,242,213); honey=(247,184,101); dim=(183,155,129); red=(255,102,61)
def text(d,x,y,w,size=20,c=cream,a='lm',mono=False):
 d.text((x,y),w,font=f(size,mono),fill=c,anchor=a)
rng=np.random.default_rng(1801)
embers=[(rng.uniform(3,W-3),rng.uniform(0,H),rng.uniform(4,17),rng.uniform(.4,1.7),rng.uniform(0,math.tau)) for _ in range(34)]
y,x=np.ogrid[:H,:W];p=np.exp(-((x-260)**2+(y-660)**2)/74000)
background=Image.fromarray((np.array(BG)+p[:,:,None]*np.array([25,9,2])).astype(np.uint8))
def source_image(t,scaled=(492,454)):
 i=min(len(frames)-1,max(0,round(t*FPS)));a=frames[i].astype(np.float32)
 r,g,b=a.transpose(2,0,1)
 # retain the colors that encode robot identity, shift cool cyan to warmer gold.
 nr=.45*r+.53*g+.18*b
 ng=.28*r+.48*g+.19*b
 nb=.18*r+.16*g+.40*b
 # Preserve hot orange overlap state and augment contrast across individual robots.
 hot=(r>120)&(r>g*1.6)&(r>b*1.4)
 nr=np.where(hot,r,nr);ng=np.where(hot,g,ng);nb=np.where(hot,b,nb)
 v=np.stack([nr+5,ng+1,nb-4],axis=-1).clip(0,255).astype(np.uint8)
 return Image.fromarray(v).resize(scaled,Image.Resampling.LANCZOS)
# Memoize exact key poses for the opening/closing split-screen.
A=source_image(0,(234,216));B=source_image(.8,(234,216));X=source_image(4.7,(234,216));Y=source_image(10.3,(234,216))
def card(im,d,p,title,tag,color):
 x=17 if p==0 else 277;y=244
 d.rounded_rectangle((x,y,x+246,y+285),radius=11,fill=(22,18,17),outline=(105,74,50),width=1)
 im.paste((A if title=='0.000 s' else B if title=='1.000 s' else X if p==0 else Y),(x+6,y+31))
 text(d,x+123,y+15,title,15,cream,'mm',True)
 text(d,x+123,y+262,tag,19,color,'mm')
def frame(s):
 im=background.copy();d=ImageDraw.Draw(im)
 # Deliberately peripheral fireplace sparks.
 for x0,y0,v,r,p in embers:
  xp=x0+5*math.sin(s*.45+p);yp=(y0-v*s)%H
  if 15<xp<W-15 and 112<yp<628:continue
  q=.45+.4*math.sin(p+s*1.4);cr=(round(132+90*q),round(57+52*q),round(20+21*q))
  d.ellipse((xp-r,yp-r,xp+r,yp+r),fill=cr)
 text(d,23,25,'CLOSECALL  /  SIMULATION',15,dim,'lm',True)
 text(d,W-23,25,'001',15,honey,'rm',True)
 d.line((23,48,W-23,48),fill=(115,74,44),width=1)
 if s<4.4:
  text(d,23,86,'256 robots.',43)
  text(d,23,127,'Only two position samples.',29)
  text(d,23,166,'Any overlaps in between?',35,honey)
  card(im,d,0,'0.000 s','0 pairs',honey);card(im,d,1,'1.000 s','0 pairs',honey)
  text(d,27,565,'A / None',30)
  text(d,513,565,'B / Some',30,cream,'rm')
  text(d,270,614,'MAKE YOUR CALL',16,dim,'mm',True)
  d.rounded_rectangle((23,638,517,646),4,fill=(70,43,26))
  d.rounded_rectangle((23,638,23+max(1,494*(1-s/4.4)),646),4,fill=honey)
  text(d,270,675,'Pause here to predict.',18,cream,'mm')
 elif s<9.5:
  ts=2.5+(s-4.4)/5.1*4.65
  i=source_image(ts)
  d.rounded_rectangle((20,201,520,657),radius=12,fill=(70,40,25))
  im.paste(i,(24,202))
  # Match the original renderer's eased straight-motion timestamps.
  t=round(ts*30)/30
  ease=lambda u:(1-math.cos(math.pi*min(1,max(0,u))))/2
  t=.5*ease((t-2.5)/1.5)+.5*ease((t-5.6)/1.7)
  count=2*16*15 if math.hypot(1-t,t)<=.8 else 0
  text(d,23,87,'Straight paths.',45)
  text(d,23,135,'480 pairs overlap.' if count else 'Only endpoints look clear.',31,red if count else honey)
  text(d,23,683,'0.235–0.765 s overlap window',17,cream,'lm',True)
  text(d,514,161,'B' if count else ' ',17,red,'rm',True)
 elif s<13.5:
  ts=8.58+(s-9.5)/4*3.49
  text(d,23,87,'Or turn together.',45)
  text(d,23,135,'Same endpoints. Zero overlaps.',29,honey)
  d.rounded_rectangle((20,201,520,657),radius=12,fill=(70,40,25));im.paste(source_image(ts),(24,202))
  text(d,23,683,'Pairwise distances stay constant.',17,cream,'lm',True)
 else:
  text(d,23,88,'Both are possible.',43)
  text(d,23,136,'Exactly the same position logs.',29,honey)
  card(im,d,0,'STRAIGHT','480 pairs',red);card(im,d,1,'ROTATION','0 pairs',honey)
  text(d,270,578,'Where would you put',30,cream,'mm')
  text(d,270,609,'one more frame?',34,honey,'mm')
  text(d,270,672,'Same endpoints ≠ same path.',20,dim,'mm')
 return im
if __name__=='__main__':
 out=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','22','-maxrate','2000k','-bufsize','2500k','-pix_fmt','yuv420p','-movflags','+faststart','CloseCall-Fireside.mp4'],stdin=sp.PIPE)
 for n in range(17*FPS):out.stdin.write(frame(n/FPS).tobytes())
 out.stdin.close();assert out.wait()==0
