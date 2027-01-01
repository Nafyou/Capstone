"""Render a wordless README loop using the same SVG assets and forward kinematics as dist/index.html.
Python 3 + Pillow; Linux's librsvg-2 and cairo via ctypes (no browser).
Install e.g. librsvg2-2 and libcairo2 if absent.
Run from any directory: python render_gif.py.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from ctypes import CDLL, POINTER, Structure, c_char_p, c_int, c_size_t, c_void_p, c_double, byref
from ctypes.util import find_library
import math, re, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parent
source=(ROOT/'dist/index.html').read_text()
markup=re.search(r'<svg id="stage".*?</svg>',source,re.S).group()
ns='http://www.w3.org/2000/svg';ET.register_namespace('',ns)
tag=lambda t:f'{{{ns}}}{t}'
W,H=600,671
rsvg=CDLL(find_library('rsvg-2')); cairo=CDLL(find_library('cairo')); obj=CDLL(find_library('gobject-2.0'))
class Rectangle(Structure): _fields_=[(k,c_double) for k in ('x','y','width','height')]
def setup(lib,n,args,ret):
    fn=getattr(lib,n);fn.argtypes=args;fn.restype=ret;return fn
new=setup(rsvg,'rsvg_handle_new_from_data',[c_char_p,c_size_t,POINTER(c_void_p)],c_void_p)
render=setup(rsvg,'rsvg_handle_render_document',[c_void_p,c_void_p,POINTER(Rectangle),POINTER(c_void_p)],c_int)
surface=setup(cairo,'cairo_image_surface_create',[c_int,c_int,c_int],c_void_p)
context=setup(cairo,'cairo_create',[c_void_p],c_void_p)
save=setup(cairo,'cairo_surface_write_to_png',[c_void_p,c_char_p],c_int)
drop_ctx=setup(cairo,'cairo_destroy',[c_void_p],None)
drop_surf=setup(cairo,'cairo_surface_destroy',[c_void_p],None)
unref=setup(obj,'g_object_unref',[c_void_p],None)

def make_frame(t):
    svg=ET.fromstring(markup)
    def el(parent,typ,**kwargs):
        return ET.SubElement(parent,tag(typ),{k.replace('_','-'):str(v) for k,v in kwargs.items()})
    byid=lambda name:next(e for e in svg.iter() if e.get('id')==name)
    defs=svg.find(tag('defs'));gradient=el(defs,'radialGradient',id='gifBackground',cx='.5',cy='.37',r='.75')
    el(gradient,'stop',stop_color='#21243d');el(gradient,'stop',offset='.57',stop_color='#121421');el(gradient,'stop',offset='1',stop_color='#0b0c15')
    back=ET.Element(tag('rect'),{'width':'760','height':'850','fill':'url(#gifBackground)'})
    svg.insert(1,back)
    # Preserve original plate and link artwork; generate dynamic elements from the page's own construction.
    baseX,baseY=81,331
    rad=math.pi/180
    def point(a,b):return baseX+100*math.cos(a*rad)+100*math.cos((a+b)*rad),baseY-100*math.sin(a*rad)-100*math.sin((a+b)*rad)
    def ease(p):
        p=max(0,min(1,p));return p*p*p*(10+p*(-15+6*p))
    # Transition: gesture -> uncross -> both arms match. Brief reset followed by seamless initial state.
    correct=ease((t-1.65)/1.15)*(1-ease((t-5.05)/.65))
    b=5+38*correct
    goal=point(22,43)
    panels=byid('panels')
    for i,x in enumerate((16,384)):
        g=el(panels,'g',transform=f'translate({x} 23)')
        el(g,'rect',width=360,height=407,x=0,y=5,rx=31,fill='#070810',opacity=.8)
        el(g,'rect',width=360,height=407,rx=31,fill='url(#panel)',stroke='url(#panelEdge)')
        el(g,'rect',width=337,height=375,x=11.5,y=16,rx=22,fill='url(#grid)')
        el(g,'path',d='M25 356H335M25 367H335',stroke='#9099bb',stroke_opacity='.14',stroke_width=1)
        el(g,'ellipse',cx=baseX,cy=355,rx=48,ry=12,fill='#090c18',opacity=.65)
        el(g,'rect',x=baseX-23,y=331,width=46,height=22,rx=6,fill='url(#base)',stroke='#697394',stroke_width='.6')
        el(g,'rect',x=baseX-34,y=349,width=68,height=8,rx=4,fill='url(#base)')
        el(g,'path',d=f'M{baseX} {baseY}H{goal[0]+28}',stroke='#a2a8d8',stroke_dasharray='3 8',stroke_opacity='.12')
        target=el(g,'g',transform=f'translate({goal[0]} {goal[1]})')
        el(target,'use',href='#targetIcon',opacity=.62+.38*(correct if i else 1))
        pulse=.5+.5*math.sin(t*math.tau/1.8)
        el(target,'circle',r=37+3*pulse,fill='none',stroke='#bdb7ff',stroke_opacity=.12+.25*pulse,stroke_width=1)
        a=22;theta=b if i else 43
        ex,ey=baseX+100*math.cos(a*rad),baseY-100*math.sin(a*rad)
        px,py=point(a,theta)
        if i:
            el(g,'path',d=f'M{goal[0]} {goal[1]}L{px} {py}',stroke='#ff9862',stroke_dasharray='4 7',stroke_width=2,stroke_linecap='round',fill='none',opacity=min(1,abs(theta-43)/10))
        arm=el(g,'g',filter='url(#shadow)')
        first=el(arm,'g',transform=f'translate({baseX} {baseY}) rotate({-a})');el(first,'use',href='#link')
        second=el(arm,'g',transform=f'translate({ex} {ey}) rotate({-(a+theta)})');el(second,'use',href='#link')
        el(arm,'use',href='#hinge',x=baseX,y=baseY);el(arm,'use',href='#hinge',x=ex,y=ey)
        tool=el(arm,'g',transform=f'translate({px-20*math.cos((a+theta)*rad)} {py+20*math.sin((a+theta)*rad)}) rotate({-(a+theta)})');el(tool,'use',href='#tool')
        el(g,'circle',cx=px,cy=py,r=5,fill='url(#orange)' if i and correct<.9 else '#c7f7ea',filter='url(#glow)')
        cross=el(g,'g',transform='translate(24 27)',opacity=.48)
        for n in range(3):el(cross,'circle',cx=n*11,r=2.5 if n==0 else 1.4,fill='#abb3e2' if n==0 else '#7b83a7')
    for e in svg.iter():
        cls=e.get('class','').split()
        if 'statusX' in cls:e.set('opacity',str(1-correct))
        if 'statusCheck' in cls:e.set('opacity',str(correct))
        if 'trace' in cls:
            e.set('fill','none');e.set('stroke-linecap','round');e.set('stroke-linejoin','round')
        if 'signal' in cls:
            e.set('stroke-dasharray','3 16');e.set('stroke-dashoffset',str(-t*24))
    a=600+112*(1-correct);z=712-112*(1-correct)
    for ids,dd in [(('w1','w1g','p1'),f'M270 600 C366 600 394 {a} 490 {a}'),(('w2','w2g','p2'),f'M270 712 C366 712 394 {z} 490 {z}')]:
        for n in ids:byid(n).set('d',dd)
    byid('wireHint').set('opacity',str((1-correct)*(.5+.5*math.sin(t*math.pi/1.8)**2)))
    byid('finger').set('opacity',str((1-correct)*ease((t-.55)/.4)))
    byid('finger').set('transform',f'translate(380 {656+24*(1-ease((t-.55)/.5))})')
    return ET.tostring(svg,encoding='utf-8')

def png(data,path):
    err=c_void_p();h=new(data,len(data),byref(err))
    if not h:raise RuntimeError('SVG parse failed')
    s=surface(0,W,H);cr=context(s);rc=Rectangle(0,0,W,H)
    try:
        if not render(h,cr,byref(rc),byref(err)):raise RuntimeError('SVG draw failed')
        if save(s,str(path).encode()):raise RuntimeError('PNG write failed')
        return Image.open(path).convert('RGB').copy()
    finally:
        drop_ctx(cr);drop_surf(s);unref(h)
if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'frame.png'
        frames=[png(make_frame(i/10),f) for i in range(60)]
    # Fixed global palette avoids color fluctuations during the wire transition.
    sheet=Image.new('RGB',(W*3,H*2+100))
    for j,i in enumerate([0,12,19,24,34,54]):sheet.paste(frames[i],((j%3)*W,(j//3)*H))
    # Force small but meaningful wire/indicator colors into the global palette.
    d=ImageDraw.Draw(sheet)
    accents=['#f3a47f','#ff9862','#ffc5a6','#ffcea8','#fff1ce','#fb6b2d','#ffb47e','#382526','#eea17f',
             '#1a2f37','#90e3d6','#b4ffee','#c7f7ea','#76baf6','#bda8ff','#a8b7ff','#c2c7f5','#eff8ff']
    for j,c in enumerate(accents):
        d.rectangle((j*100,H*2,(j+1)*100-1,H*2+99),fill=c)
    pal=sheet.quantize(colors=192)
    frames=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in frames]
    frames[0].save(ROOT/'firstdiff.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=1)
