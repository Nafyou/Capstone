"""Render the README illustration with Pillow and Liberation Sans.
Only original plot geometry and actual values in synthetic core/sample.json.
The fixture's reference labels are from core/benchmark.py (not diagnoses).
Run: python render_review.py.
"""
from functools import lru_cache
from pathlib import Path
import json, math
from PIL import Image, ImageDraw, ImageFont, ImageColor
R=Path(__file__).resolve().parent
report=json.loads((R/'core/sample.json').read_text())
assert report['synthetic'] is True
cases=[next(q for q in report['queue'] if q['episode']==i) for i in [2,4]]
assert all(q['kind']=='flag' for q in cases)
BG='#080b12'; INK='#e9effa'; MUTED='#9caabd'; WORLD='#0d1625'; ICE='#a7f4f4'
INDIGO='#acb5ff'; WARN='#ffbc90'; MAGENTA='#ff75b9'; GRID='#28374f'; BLUE='#668bff'
palette=Image.new('P',(1,1));raw=[]
for a,b in [(BG,INK),(BG,MUTED),(WORLD,ICE),(WORLD,INDIGO),(WORLD,WARN),(WORLD,MAGENTA),(WORLD,BLUE),(WORLD,GRID),(WORLD,INK),(BG,WORLD)]:
    for i in range(24):
        raw.extend(round(u+(v-u)*i/23) for u,v in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
palette.putpalette(raw+[0]*(768-len(raw)))
S=2
@lru_cache(None)
def font(n,b): return ImageFont.truetype('LiberationSans-'+('Bold' if b else 'Regular')+'.ttf',n*S)
def blend(a,b,u):
    return tuple(round(x*(1-u)+y*u) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
def ease(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def frame(t):
    im=Image.new('RGB',(800*S,542*S),BG); d=ImageDraw.Draw(im)
    def xy(*p):return tuple(round(x*S) for x in p)
    def txt(x,y,n,s,c=INK,anchor='mm',b=True):
        d.text(xy(x,y),s,font=font(n,b),fill=c,anchor=anchor)
    def ln(q,c,w=1):
        if len(q)>1:d.line([xy(*p) for p in q],fill=c,width=max(1,round(w*S)),joint='curve')
    def dot(x,y,r,c): d.ellipse(xy(x-r,y-r,x+r,y+r),fill=c)
    d.ellipse(xy(29,22,57,50),outline=ICE,width=2*S)
    ln([(34,33),(51,27)],ICE,1.6);ln([(34,43),(51,37)],INDIGO,1.6)
    txt(69,36,26,'TakeCheck',INK,'lm')
    txt(772,36,18,'SYNTHETIC FIXTURE',MUTED,'rm')
    reveal=t>=4
    txt(28,93,47,'Unusual ≠ wrong.' if reveal else 'Two traces flagged.',INK,'lm')
    txt(30,137,24,'Review the recording, not just the score.' if reveal else 'Both show abrupt changes in action values.',MUTED,'lm')
    d.rounded_rectangle(xy(24,166,776,451),16*S,fill=WORLD,outline=GRID,width=S)
    ln([(400,183),(400,435)],GRID,1)
    for i,q in enumerate(cases):
        x0=80+376*i; x1=375+376*i; cx=212+376*i
        txt(cx,193,23,f"EPISODE {q['episode']}",INDIGO)
        tr=q['trace']; start,end=tr[0]['frame'],tr[-1]['frame']
        values=[r['action'][0] for r in tr]; lo=min(values);hi=max(values)
        mn,mx=(-1,9) if i==0 else (-1,1)
        assert mn<=lo<=hi<=mx
        plot_top,plot_bottom=230,367
        def X(f): return x0+(x1-x0)*(f-start)/(end-start)
        def Y(v): return plot_bottom-(plot_bottom-plot_top)*(v-mn)/(mx-mn)
        for yval in ((8,4,0) if i==0 else (mx,0,mn)):
            y=Y(yval);ln([(x0,y),(x1,y)],GRID,1)
            txt(x0-8,y,17,str(yval),MUTED,'rm',False)
        txt(x0,387,18,str(start),MUTED,'lm',False)
        txt(x1,387,18,str(end),MUTED,'rm',False)
        pts=[(X(r['frame']),Y(r['action'][0])) for r in tr]
        mid=next(j for j,r in enumerate(tr) if r['frame']==q['frame'])
        fx,fy=pts[mid]; ln([(fx,plot_top-5),(fx,plot_bottom)],blend(WORLD,MAGENTA,.33),1.5)
        ln(pts,blend(WORLD,INDIGO,.20),2)
        progress=ease((t-.25)/2.8)
        idx=round(progress*(len(tr)-1))
        if t>=3.2: idx=len(tr)-1
        ln(pts[:idx+1],blend(WORLD,BLUE,.35),8)
        ln(pts[:idx+1],blend(WORLD,BLUE,.70),4)
        for j in range(1,idx+1):
            ln(pts[j-1:j+1], [INDIGO,BLUE,ICE,MAGENTA][min(3,(j*4)//len(pts))],2)
        if idx>=mid:
            dot(fx,fy,8,blend(WORLD,MAGENTA,.23))
            dot(fx,fy,3.8,MAGENTA)
        x,y=pts[idx];dot(x,y,6,blend(WORLD,ICE,.35));dot(x,y,3,INK)
        txt(cx,423,23,('Injected error' if i==0 else 'Designed valid case') if reveal else f"Flagged at frame {q['frame']}",WARN if not reveal or i==0 else ICE)
    txt(400,474,20,'action[0] against frame index · separate y-axis ranges',MUTED)
    txt(400,511,26,'Inspect first. Keep valuable rare behaviors.' if reveal else 'A flag points to a moment worth checking.',ICE)
    return im.resize((800,542),Image.Resampling.LANCZOS).quantize(palette=palette,dither=Image.Dither.NONE)
if __name__=='__main__':
    fs=[frame(i/10) for i in range(72)]
    fs[0].save(R/'review.gif',save_all=True,append_images=fs[1:],duration=100,loop=0,disposal=1)
