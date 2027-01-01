"""python render/pressure.py | Requires Pillow >=10 and Liberation Sans.
Animated explanation of the paired observations, not a trace of network timing.
"""
from pathlib import Path
from functools import lru_cache
import json, math
from PIL import Image, ImageFont, ImageDraw, ImageColor

root = Path(__file__).resolve().parents[1]
data = json.loads((root / 'quietline/revocation-results.json').read_text())['results']
assert [r['mode'] for r in data] == ['start-only','delivery-guard']
assert all((r['retained'],r['revoked'],r['upstream'],r['joined'],r['retainedAccepted']) ==
           (64,64,2,126,64) for r in data)
assert [(r['wronglyReleased'], r['revokedDenied']) for r in data] == [(64,0),(0,64)]

paper, dark, green, gray = '#f4f3ed','#172824','#114739','#bdcdc5'
mint, coral, blue, muted = '#87f6bb','#ff8972','#93bffb','#49615a'
palette = Image.new('P',(1,1))
colors = []
for a,b in [(paper,dark),(paper,green),(paper,muted),(dark,gray),(dark,blue),(dark,mint),(dark,coral)]:
    for i in range(12):
        colors.extend(round(x+(y-x)*i/11) for x,y in zip(ImageColor.getrgb(a), ImageColor.getrgb(b)))
palette.putpalette(colors + [0]*(768-len(colors)))
S = 2
@lru_cache(None)
def font(s, bold):
    return ImageFont.truetype('LiberationSans-'+('Bold' if bold else 'Regular')+'.ttf',s*S)
def frame(t):
    im = Image.new('RGB',(800*S,530*S),paper)
    d = ImageDraw.Draw(im)
    def box(*coords):
        return tuple(round(x*S) for x in coords)
    def label(x,y,s,text,c=dark,anchor='mm',b=True):
        d.text(box(x,y),text,fill=c,anchor=anchor,font=font(s,b))
    for n in range(3):
        x=36-n*4; y=22+n*9
        d.polygon(box(x,y,x+29,y,x+26,y+6,x-3,y+6),green)
    label(74,34,23,'Proofstack   /   Quietline',green,'lm')
    label(770,34,19,'LOCAL SIMULATION',muted,'rm')
    stage = 0 if t<2.3 else 1 if t<4.6 else 2
    label(28,98,45,['128 requests. Two shared calls.','64 lose access before the reply.','Who still gets the data?'][stage],dark,'lm')
    d.rounded_rectangle(box(24,147,776,444),18*S,fill=dark)
    d.line(box(400,174,400,417),fill=muted,width=2*S)
    for k, r in enumerate(data):
        cx=212+k*376
        label(cx,186,27,['Check only at start','Recheck at delivery'][k],paper)
        for j in range(8):
            for i in range(16):
                x,y=cx+(i-7.5)*20,229+j*19
                delay=.054*i+.042*j
                lost = j >= 4
                radius=5.4
                fill=blue
                hollow=False
                if t<delay:
                    fill=muted
                elif t>=4.6+delay:
                    fill=coral if lost and k==0 else mint
                    hollow=lost and k==1
                elif t>=2.3+delay and lost:
                    fill=coral
                    hollow=True
                q=t-stage*2.3-delay
                if 0<=q<.48 and (stage!=1 or lost):
                    radius+=3*math.sin(math.pi*q/.48)
                bounds=box(x-radius,y-radius,x+radius,y+radius)
                if hollow:
                    d.ellipse(bounds,outline=fill,width=2*S)
                else:
                    d.ellipse(bounds,fill=fill)
        if t<2.3:
            label(cx,405,26,'Waiting for reply',blue)
        elif t<4.6:
            label(cx,405,26,'64 access rights revoked',coral)
        elif t<6.1:
            label(cx,405,26,'Returning data...',gray)
        else:
            label(cx,405,30,f"{r['wronglyReleased']} wrong deliveries",coral if not k else mint)
    label(400,484,24,[
        'Same requests, two ways to check access.',
        'Hollow circles have lost permission.',
        'Both still deliver all 64 authorized replies.'
    ][stage],green)
    d.rectangle(box(0,523,800*t/9,530),fill=green)
    return im.resize((800,530),Image.Resampling.LANCZOS).quantize(palette=palette,dither=Image.Dither.NONE)

if __name__=='__main__':
    frames=[frame(i/10) for i in range(90)]
    frames[0].save(root/'pressure.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=1)
