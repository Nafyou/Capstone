"""Render fictional crops, never actual tax returns or identifiers."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from io import BytesIO
import random
F='/usr/share/fonts/truetype/dejavu/DejaVuSans'
def render(year, value, *, wrong=False, missing=False, duplicate=False, two=False, conflict=False, form='6765', revision_only=False, q=90, tilt=0, scale=1):
    image=Image.new('RGB',(1480,640),'#faf9f3')
    pen=ImageDraw.Draw(image)
    def text(x,y,s,size=40,bold=False,clr='#171c24'):
        pen.text((x,y),s,font=ImageFont.truetype(F+('-Bold' if bold else '')+'.ttf',size),fill=clr)
    text(60,42,f'Form {form}',52,True)
    text(930,54,'SYNTHETIC EXTRACT',38,True,'#4a5966')
    pen.line((60,132,1420,132),fill='#758092',width=3)
    text(60,156,'Section B',40,True)
    text(520,156,f'Rev. {2020 if year==2022 else min(year,2024)}')
    if not revision_only: text(1020,156,f'Tax year {year}')
    idx=28 if year<2024 else 20
    if wrong: idx=48
    text(60,253,f'{idx-1}   Previous line',36)
    text(1088,253,'$0.00',36)
    def total(y,s):
        pen.rectangle((35,y-15,1445,y+69),fill='#edf0f4')
        text(60,y,f'{idx}   Total qualified research expenses',42)
        if s is not None: text(1088,y,s,42,True)
    total(349,None if missing else value)
    if duplicate or conflict: total(451,'$112,944.00' if conflict else value)
    else:
        text(60,451,f'{idx+1}   Prior three years',36)
        text(1088,451,'$540,000.00',36)
    if two: text(60,548,'Tax year 2024',38)
    if tilt: image=image.rotate(tilt,resample=Image.Resampling.BICUBIC,fillcolor='#faf9f3')
    if scale!=1: image=image.resize((int(image.width*scale),int(image.height*scale)), Image.Resampling.LANCZOS)
    stream=BytesIO()
    image.save(stream,format='JPEG',quality=q,subsampling=0)
    return stream.getvalue()
if __name__=='__main__':
    p=Path('examples');p.mkdir(exist_ok=True)
    for i,v in enumerate(['$120,000.00','$180,000.00','$240,000.00','$240,000.00']):
        (p/f'{2022+i}.jpg').write_bytes(render(2022+i,v,tilt=[-.5,.7,0,1][i],q=82))
    (p/'missing.jpg').write_bytes(render(2023,None,missing=True))
    (p/'conflict.jpg').write_bytes(render(2023,'$180,000.00',conflict=True))
