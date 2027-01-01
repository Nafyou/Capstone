"""Wordless README preview. Python + Pillow + Liberation Sans + Node.
Uses actual fixture and exact computed task assignments from dist/core.js.
Run from any directory: python render_gif.py.
"""
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageColor
import math,json,subprocess
ROOT=Path(__file__).resolve().parent
raw=subprocess.check_output(['node','-e',"const G=require('./dist/core.js');process.stdout.write(JSON.stringify([1,2,8].map(n=>G.simulate(G.fixture(),n))))"],cwd=ROOT)
runs=json.loads(raw)
assert [[r['stats']['downtime_s']/60 for r in pair] for pair in runs]==[[12,36],[12,20],[12,8]]
W,H=720,540;S=2
BG='#090a0d';PANEL='#131923';LINE='#29343e';INK='#eeece7';MUTED='#8796a8';TEAL='#7ce9c5';LILAC='#b6b4ff';AMBER='#ffb280';MINT='#d9f8df';BLUE='#7a9fe8';RED='#ff9b96';SOFT='#536071'
@lru_cache(None)
def font(n,b=True): return ImageFont.truetype('LiberationSans-'+('Bold' if b else 'Regular')+'.ttf',n*S)
@lru_cache(None)
def backdrop():
    im=Image.new('RGB',(W,H))
    pix=im.load()
    for y in range(H):
        for x in range(W):
            a=max(0,1-math.hypot((x-W*.5)/(W*.92),(y-H*.15)/(H*.87)))
            pix[x,y]=tuple(round(c*(1-a)+d*a) for c,d in zip((9,10,13),(24,31,39)))
    return im.resize((W*S,H*S),Image.Resampling.BICUBIC)
def frame(t):
    im=backdrop().copy();d=ImageDraw.Draw(im)
    def b(*p): return tuple(round(v*S) for v in p)
    def rect(p,r,fill,outline=None,width=1):
        d.rounded_rectangle(b(*p),radius=round(r*S),fill=fill,outline=outline,width=round(width*S))
    def line(p,c,w=1):
        d.line([b(*q) for q in p],fill=c,width=max(1,round(w*S)),joint='curve')
    def disc(x,y,r,fill,outline=None,width=1):
        d.ellipse(b(x-r,y-r,x+r,y+r),fill=fill,outline=outline,width=round(width*S))
    def text(x,y,n,s,c=INK,anchor='mm',bold=True):
        d.text(b(x,y),s,font=font(n,bold),fill=c,anchor=anchor)
    def hour(x,y,c,r=1):
        pp=lambda a,z:(x+a*r,y+z*r)
        line([pp(-5,-8),pp(5,-8)],c,1.8*r);line([pp(-5,8),pp(5,8)],c,1.8*r)
        line([pp(-4,-8),pp(-4,-4),pp(4,4),pp(4,8)],c,1.5*r);line([pp(4,-8),pp(4,-4),pp(-4,4),pp(-4,8)],c,1.5*r)
    def clock(x,y,c):
        disc(x,y,10,None,c,1.4);line([(x,y-6),(x,y),(x+5,y+3)],c,1.7)
    def wrench(x,y,c):
        line([(x-7,y+7),(x+1,y-1),(x-2,y-5),(x+1,y-8),(x+5,y-4),(x+8,y-7),(x+9,y-1),(x+5,y+3),(x+2,y+2),(x-6,y+9),(x-8,y+6)],c,1.5)
    def human(x,y,on):
        c=MINT if on else '#475360';f='#71968a' if on else '#202833'
        disc(x,y-10,6,f,c,1.2);rect((x-9,y-1,x+9,y+16),6,f,c,1.2)
        line([(x-4,y+9),(x-4,y+21)],c,1.7);line([(x+4,y+9),(x+4,y+21)],c,1.7)
    def robot(x,y,state,j):
        c={'future':SOFT,'queued':AMBER,'serving':MINT,'running':BLUE,'done':TEAL,'failed':RED}[state]
        fill={'future':'#1f2633','queued':'#36271f','serving':'#233b38','running':'#253149','done':'#192d2c','failed':'#352628'}[state]
        # Schematic mobile robot, modeled after original browser icon, not pose.
        if state in ('queued','serving'):
            pulse=.5+.5*math.sin(t*math.tau/1.0+j*.6)
            glow=ImageColor.getrgb(c)
            for rr,alpha in [(25,.035),(22,.06),(20,.08)]:
                q=tuple(round(k*(1-alpha)+v*alpha*(.6+.4*pulse)) for k,v in zip((12,17,25),glow))
                disc(x,y+3,rr,q)
        line([(x-16,y+17),(x-16,y+11),(x+16,y+11),(x+16,y+17)],c,1.2)
        rect((x-21,y+17,x+21,y+23),3,'#0b0e15',c,1)
        rect((x-14,y-10,x+14,y+11),7,fill,c,1.5)
        rect((x-19,y-2,x-14,y+6),2,fill,c,1)
        rect((x+14,y-2,x+19,y+6),2,fill,c,1)
        rect((x-6,y-15,x+6,y-10),2,fill,c,1)
        rect((x-8,y-5,x+8,y+2),3,'#101820',c,1)
        disc(x,y-1,3,c)
        line([(x-5,y+7),(x+5,y+7)],c,1)
    phase=min(2,int(t/2.5));h=[1,2,8][phase];local=t-phase*2.5
    # Restart clock for each independent staffing counterfactual. Include initial state and
    # replay actual allocated service starts/ends, never interpolate the numerical total.
    sim=max(0,min(120,(local-.65)*75))
    pair=runs[phase]
    # Small local-synthetic flask/lock motif (see README caption), no prose.
    rect((26,21,65,60),17,'#202730',LINE);hour(45,40,MINT,1.2)
    disc(676,39,17,'#171d25',LINE)
    line([(670,31),(682,31),(679,35),(679,39),(685,47),(667,47),(673,39),(673,35),(670,31)],MUTED,1.5)
    # Time cursor, shared between both release replays.
    clock(311,40,MUTED);text(331,40,20,f'{int(sim)//60:02d}:{int(sim)%60:02d}',MUTED,'lm',False)
    for i,run in enumerate(pair):
        cx=187+i*346;accent=TEAL if i==0 else LILAC
        left,right=cx-165,cx+165
        rect((left,78,right,401),23,PANEL,LINE,1)
        # Glass header edge, release glyph and numeric task count.
        line([(left+24,79),(right-24,79)],'#344653',1.4)
        disc(left+30,110,17,'#182832' if i==0 else '#222536',accent,1)
        text(left+30,110,18,'I' if i==0 else 'II',accent)
        text(right-24,110,20,str(run['stats']['count']),MUTED,'rm')
        # Exact stopped robot minutes from core.
        v=round(run['stats']['downtime_s']/60)
        text(left+23,166,62,str(v),accent,'lm')
        text(left+25+d.textlength(str(v),font=font(62))/S,166,28,'′',MUTED,'lm',False)
        clock(right-31,171,MUTED)
        # Stacked service and wait bar with globally fixed scale of 36 min.
        x0,x1=left+23,right-23
        rect((x0,202,x1,210),4,'#27313e')
        service=run['stats']['labor_s']/60;wait=run['stats']['wait_s']/60
        w=(x1-x0)*service/36;ww=(x1-x0)*wait/36
        if w:rect((x0,202,x0+w,210),3,'#9ccbc6')
        if ww:rect((x0+w,202,x0+w+ww,210),3,AMBER)
        # Replay status at this time; only actual fixture episodes displayed.
        def state(j):
            if sim<j['request_s']:return 'future'
            if j['service_s'] and sim<j['assist_start_s']:return 'queued'
            if j['service_s'] and sim<j['assist_end_s']:return 'serving'
            if sim<j['request_s']+j['total_s']:return 'running'
            return 'done' if j['completed'] else 'failed'
        states=[state(j) for j in run['jobs']]
        rect((left+17,223,right-17,361),15,'#0c1119','#222a36')
        for j,status in enumerate(states):
            xx=left+54+(j%4)*73
            yy=240+(j//4)*43
            robot(xx,yy,status,j)
        hour(left+29,381,AMBER,.85);text(left+43,381,20,str(states.count('queued')),AMBER,'lm')
        wrench(cx-9,381,MINT);text(cx+6,381,20,str(states.count('serving')),MINT,'lm')
        disc(right-49,381,9,None,TEAL,1.5);line([(right-54,381),(right-50,385),(right-44,377)],TEAL,1.6);text(right-34,381,20,str(states.count('done')),TEAL,'lm')
    rect((22,416,698,515),20,'#151a21',LINE)
    # Operator controls mirror the actual shared staffing setting.
    human(48,449,True);text(85,453,28,str(h),MINT)
    line([(122,480),(660,480)],'#34414b',4)
    line([(122,480),(122+(h-1)*538/7,480)],TEAL,4)
    disc(122+(h-1)*538/7,480,9,TEAL)
    for j in range(8):human(122+j*538/7,442,j<h)
    d.rectangle(b(0,535,W*t/7.5,540),fill=TEAL)
    return im.resize((W,H),Image.Resampling.LANCZOS)
if __name__=='__main__':
    frames=[frame(i/10) for i in range(75)]
    # fixed, weighted palette preserves small amber/mint indicators
    sheet=Image.new('RGB',(W*3,H+100))
    for j,i in enumerate([0,25,50]):sheet.paste(frames[i],(j*W,0))
    q=ImageDraw.Draw(sheet)
    for j,c in enumerate([MINT,TEAL,LILAC,AMBER,BLUE,RED,INK,MUTED,'#9ccbc6',LINE]):q.rectangle((j*216,H,j*216+215,H+100),fill=c)
    p=sheet.quantize(colors=128)
    fs=[f.quantize(palette=p,dither=Image.Dither.NONE) for f in frames]
    fs[0].save(ROOT/'shiftglass.gif',save_all=True,append_images=fs[1:],duration=100,loop=0,disposal=1)
