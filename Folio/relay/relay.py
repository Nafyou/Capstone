"""Single-process Folio rehearsal. Synthetic evidence only. No provider calls."""
import asyncio
from contextlib import asynccontextmanager, suppress
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
from time import monotonic
from urllib.parse import parse_qsl

from PIL import Image, ImageOps
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Route
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

BASE = Path(__file__).resolve().parent
DESK = BASE.parent / 'dist'
YEARS = ('2022', '2023', '2024', '2025')
LOCAL = 'http://127.0.0.1:8000'
MAX_BYTES = 6 * 1024 * 1024
MAX_AGE = 15 * 60
HEADERS = {
    'Cache-Control': 'no-store, private',
    'Pragma': 'no-cache',
    'Referrer-Policy': 'no-referrer',
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Cross-Origin-Resource-Policy': 'same-origin',
    'Content-Security-Policy': "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self'; "
        "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; img-src 'self' blob: data:; "
        "font-src 'self' data:; base-uri 'none'; form-action 'none'",
}


def clean(raw, mime):
    """Drop JPEG metadata, trailing bytes and original filenames. No external OCR."""
    try:
        with Image.open(io.BytesIO(raw), formats=['JPEG', 'PNG']) as im:
            if im.width * im.height > 13_000_000 or getattr(im,"n_frames",1) != 1:
                raise ValueError
            if 'image/' + im.format.lower() != mime:
                raise ValueError
            im.draft('RGB', (2200, 2200))
            thumb = ImageOps.exif_transpose(im).convert('RGBA')
            thumb.thumbnail((2200, 2200))
            page = Image.new('RGB', thumb.size, 'white')
            page.paste(thumb, mask=thumb.getchannel('A'))
            buf = io.BytesIO()
            page.save(buf, 'JPEG', quality=92)
            return buf.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422) from None


def workpaper(qre, sources):
    """Inputs in cents; round line 24 once to the nearest cent."""
    prior = sum(qre[y] for y in YEARS[:3])
    regular = all(qre[y] != 0 for y in YEARS[:3])
    current = qre['2025']
    cents = (max(6 * current - prior, 0) * 14 + 300) // 600 if regular else (current * 6 + 50) // 100
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(612, 792))
    c.setTitle('Folio | Synthetic review packet')
    ink, jade, gray, paper = '#103B36','#007263','#536963','#F2F5F1'
    def label(y, text, size=11, color=ink, x=44, font='Helvetica', right=False):
        c.setFillColor(color)
        c.setFont(font, size)
        (c.drawRightString if right else c.drawString)(x, y, text)
    def bar(y):
        c.setStrokeColor('#CBD5CE')
        c.line(44,y,568,y)
    def header(i):
        c.setFillColor(paper)
        c.rect(0,0,612,792,stroke=0,fill=1)
        label(733, 'Folio', 25, font='Times-Bold')
        label(738, 'SYNTHETIC    /    NOT FOR FILING', 9, gray, 568, 'Helvetica-Bold',True)
        bar(714)
        bar(62)
        label(39, '2025    /    U.S. FORM 6765    +    SECTION B', 9, gray)
        label(39, f'0{i}   /   05', 9, gray, 568, right=True)
    def money(v):
        return f'${v/100:,.2f}'
    header(1)
    label(661, 'Research expenses', 36, font='Times-Roman')
    label(634, 'Alternative simplified credit     /     Worksheet for expert review', 12, gray)
    c.setFillColor(ink)
    c.roundRect(44,519,524,91,9,stroke=0,fill=1)
    label(571, money(cents), 28, '#FFFFFF', 61, 'Helvetica-Bold')
    label(541, 'Line 24 only. Not a refund or final credit.', 11, '#C9E8D5', 61)
    label(571, '14%' if regular else '6%', 23, '#C9E8D5', 550, 'Times-Roman',True)
    for x,t in [(44,'YEAR'),(139,'QUALIFIED EXPENSES'),(325,'SOURCE'),(419,'JPEG SHA-256 PREFIX')]:
        label(487,t,9,gray,x,'Helvetica-Bold')
    for i,year in enumerate(YEARS):
        y=455-31*i
        bar(y+20)
        label(y,year,12)
        label(y,money(qre[year]),12,ink,139,'Helvetica-Bold')
        label(y,f'Page {i+2}',11,ink,325)
        label(y,hashlib.sha256(sources[year]).hexdigest()[:20],10,gray,419,'Courier')
        c.linkRect('', 'p'+year,(322,y-5,383,y+13), relative=0, thickness=0)
    bar(350)
    label(315,'Calculation',22,font='Times-Roman')
    rows = [
        ('20','Current expenses from Section F, line 48', money(current)),
        ('21','Prior three years combined',money(prior)),
        ('22','Half of the three-year average',money((prior+3)//6) if regular else 'Skip'),
        ('23','Line 20 less line 22, floored at zero',money((max(6*current-prior,0)+3)//6) if regular else 'Skip'),
        ('24','14% of line 23' if regular else '6% of line 20: a prior year has zero expenses',money(cents))]
    for i,(line,rule,total) in enumerate(rows):
        y=286-24*i
        label(y,line,11,gray)
        label(y,rule,11,ink,84)
        label(y,total,12,jade if i==4 else ink,568,'Helvetica-Bold',True)
    bar(168)
    label(142,'IRC §41(c)(4)    /    Assumptions',11,jade,font='Helvetica-Bold')
    label(122,'One independent business, four full calendar years, no acquisitions or disposals and a valid election.',10)
    label(106,'A specialist must establish eligible expenses. Later adjustments and filing are outside this worksheet.',10)
    label(90,'Amounts shown in USD. The calculation retains fractional cents until the final display.',10)
    c.showPage()
    for i,year in enumerate(YEARS):
        header(i+2)
        c.bookmarkPage('p'+year)
        c.addOutlineEntry(year+'   /   Synthetic source','p'+year)
        label(658, year, 37, font='Times-Roman')
        label(658, money(qre[year]), 21, jade,568,'Helvetica-Bold',True)
        label(629, 'Source image     /     Qualified research expenses', 12,gray)
        c.drawImage(ImageReader(io.BytesIO(sources[year])), 44, 149, width=524, height=455,
                    preserveAspectRatio=True)
        label(116,'Normalized JPEG    /    SHA-256',10,gray)
        label(95,hashlib.sha256(sources[year]).hexdigest(),10,ink,font='Courier')
        c.showPage()
    c.save()
    return buf.getvalue()


async def bounded(req, size):
    body = bytearray()
    async for chunk in req.stream():
        if len(body)+len(chunk) > size:
            raise HTTPException(413)
        body.extend(chunk)
    return bytes(body)


def create(settings=None, clock=monotonic):
    cfg = dict(os.environ if settings is None else settings)
    origin = cfg.get('FOLIO_ORIGIN', LOCAL)
    if origin != LOCAL and not re.fullmatch(r'https://[a-zA-Z0-9.-]+', origin):
        raise ValueError('Set an HTTPS origin without a path or use the loopback default.')
    auth = {}
    for role in ('client', 'reviewer'):
        pw = cfg.get('FOLIO_' + role.upper(), '')
        if not re.fullmatch('[a-zA-Z0-9_-]{32,128}', pw) or pw == auth.get('client'):
            raise ValueError('Use two distinct random role passwords, 32+ characters.')
        auth[role] = pw
    token = cfg.get('TWILIO_AUTH_TOKEN', '')
    sid = cfg.get('TWILIO_ACCOUNT_SID', '')
    recipient = cfg.get('FOLIO_TO', '')
    sender = cfg.get('FOLIO_FROM', '')
    if token and (origin == LOCAL or not re.fullmatch(r'AC[0-9a-fA-F]{32}', sid)
                  or not all(re.fullmatch(r'\+[1-9]\d{7,14}', p) for p in (recipient, sender))
                  or sender == recipient):
        raise ValueError('Configure the HTTPS origin, account and two test numbers together.')
    seen = set()
    blocked = False
    state = {}
    def reset():
        state.update(rev=secrets.token_hex(16), pages={}, pdf=None, until=float('inf'))
    reset()

    def expire():
        if clock() >= state['until']:
            reset()

    def check(req, role=None):
        if req.url.netloc != origin.split('//')[1]:
            raise HTTPException(403)
        if req.method == 'POST' and req.headers.get('origin') != origin:
            raise HTTPException(403)
        supplied = req.headers.get('authorization', '').encode()
        actual = None
        for name, pw in auth.items():
            expected = b'Basic '+base64.b64encode(f'{name}:{pw}'.encode())
            if secrets.compare_digest(supplied, expected):
                actual = name
        if not actual:
            raise HTTPException(401, headers={'WWW-Authenticate':'Basic realm="Folio demo"'})
        if role and actual != role:
            raise HTTPException(403)
        expire()
        return actual

    def version(req):
        expire()
        if req.headers.get('if-match') != '"'+state['rev']+'"':
            raise HTTPException(412)

    async def sms(req):
        nonlocal blocked
        if not token:
            raise HTTPException(404)
        if req.url.query or req.headers.get('content-type', '').split(';')[0] != 'application/x-www-form-urlencoded':
            raise HTTPException(400)
        try:
            pairs = parse_qsl((await bounded(req,32768)).decode(), keep_blank_values=True,
                              strict_parsing=True, max_num_fields=150, errors='strict')
        except ValueError:
            raise HTTPException(400) from None
        fields = dict(pairs)
        if len(pairs) != len(fields):
            raise HTTPException(400)
        signature = req.headers.get('x-twilio-signature', '')
        if not signature.isascii() or not RequestValidator(token).validate(origin+'/sms',fields,signature):
            raise HTTPException(403)
        mid = fields.get('MessageSid','')
        if fields.get('AccountSid') != sid or fields.get('To') != recipient or fields.get('From') != sender:
            raise HTTPException(403)
        if not re.fullmatch(r'(SM|MM)[0-9a-fA-F]{32}',mid):
            raise HTTPException(400)
        out = MessagingResponse()
        if mid not in seen:
            if len(seen) >= 10000:
                raise HTTPException(503)
            seen.add(mid)
            opt = fields.get('OptOutType','').upper()
            command = opt or fields.get('Body','').strip().upper()
            media = fields.get('NumMedia') != '0' or any(k.startswith('MediaUrl') for k in fields)
            if command in {'STOP','STOPALL','END','CANCEL','QUIT','UNSUBSCRIBE','REVOKE','OPTOUT'}:
                blocked = True
            elif command in {'START','UNSTOP'} and not media:
                blocked = False
            # The provider already replies for Advanced Opt-Out events.
            if not opt and not blocked:
                if media:
                    out.message("Folio demo: We didn't retrieve the image. Your carrier may keep a copy. Never text tax records. Text START for the sign-in link.")
                elif command in {'START','FOLIO'}:
                    out.message('Folio demo: Sign in to add a sample photo or get your workpaper. Never text tax records. '+origin+'/')
                elif command == 'HELP':
                    out.message('Folio demo: Text START for the sign-in link or STOP to opt out. Use sample files only.')
        return Response(str(out), media_type='application/xml')

    async def home(req):
        role = check(req)
        page = (BASE/'portal.html').read_text().replace('@role',role).replace('@rev',state['rev'])
        if role == 'client':
            tiles = ''.join(f'<label>{year}<input aria-label="Add photo {year}" type="file" accept="image/jpeg,image/png" data-year="{year}">'
                            + (f'<img alt="{year}" src="/source/{year}">' if year in state['pages'] else '<b>＋</b>') + '</label>' for year in YEARS)
            view = '<p>Add sample photo · JPG or PNG</p><section>'+tiles+'</section>'
            view += '<button id="erase">Clear all</button>'
        else:
            view = ('<a href="/desk/">Review four years →</a>' if len(state['pages']) == 4
                    else f"<p>{len(state['pages'])} / 4</p>")
        if state['pdf']:
            view += '<a href="/packet">Download workpaper ↓</a>'
        script = '<script src="/desk/client.js"></script>' if role=='client' else ''
        return HTMLResponse(page.replace('@content',view).replace('@script',script))

    async def source(req):
        year = req.path_params['year']
        if year not in YEARS:
            raise HTTPException(404)
        if req.method == 'POST':
            check(req,'client')
            version(req)
            mime = req.headers.get('content-type','')
            if mime not in ('image/jpeg','image/png'):
                raise HTTPException(415)
            image = clean(await bounded(req, MAX_BYTES),mime)
            version(req)
            if not state['pages']:
                state['until']=clock()+MAX_AGE
            state['pages'][year] = image
            state.update(pdf=None, rev=secrets.token_hex(16))
            return Response(status_code=204)
        check(req)
        if year not in state['pages']:
            raise HTTPException(404)
        return Response(state['pages'][year],media_type='image/jpeg')

    async def erase(req):
        check(req,'client')
        version(req)
        reset()
        return Response(status_code=204)

    async def listing(req):
        check(req,'reviewer')
        if len(state['pages']) != 4:
            raise HTTPException(409)
        return JSONResponse(dict(rev=state['rev'],photos=[
            dict(year=int(y),dataUrl='data:image/jpeg;base64,'+base64.b64encode(state['pages'][y]).decode())
            for y in YEARS]))

    async def submit(req):
        check(req,'reviewer')
        version(req)
        if req.headers.get('content-type') != 'application/json':
            raise HTTPException(415)
        try:
            fields = json.loads(await bounded(req,1024),object_pairs_hook=lambda pairs: pairs)
            if len(fields) != 4 or type(fields) is not list or any(type(p) is not tuple for p in fields):
                raise ValueError
            amounts = dict(fields)
            if set(amounts) != set(YEARS) or any(not isinstance(v,str) or not re.fullmatch(r'(?:0|[1-9]\d{0,8})(?:\.\d{1,2})?',v,flags=re.ASCII) for v in amounts.values()):
                raise ValueError
            amounts = {y: int(v.partition('.')[0])*100+int(v.partition('.')[2].ljust(2,'0')) for y,v in amounts.items()}
        except (TypeError,ValueError):
            raise HTTPException(422) from None
        version(req)
        if len(state['pages']) != 4:
            raise HTTPException(409)
        pdf = workpaper(amounts,state['pages'])
        version(req)
        state.update(pdf=pdf, rev=secrets.token_hex(16))
        return Response(status_code=204)

    async def packet(req):
        check(req)
        if state['pdf'] is None:
            raise HTTPException(404)
        return Response(state['pdf'],media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="Folio-2025-sample.pdf"'})

    async def asset(req):
        name = req.path_params.get('name','')
        if name == 'client.js':
            check(req,'client')
            return Response((BASE/name).read_bytes(), media_type='application/javascript')
        check(req,'reviewer')
        if not name:
            html = (DESK/'index.html').read_text().replace("connect-src 'none'","connect-src 'self'")
            html = html.replace('Photos stay on this device.', 'The demo relay holds sample photos temporarily.')
            return HTMLResponse(html.replace('<head>', '<head><script src="bridge.js"></script>'))
        if name not in ('folio.js','tax.js','folio.css','bridge.js','ocr.js','check.js',
                         'vendor/tesseract.min.js','vendor/worker.min.js',
                         'vendor/tesseract-core-lstm.wasm.js','vendor/eng.traineddata'):
            raise HTTPException(404)
        return Response(((BASE if name == 'bridge.js' else DESK)/name).read_bytes(),
                        media_type={'.css':'text/css','.traineddata':'application/octet-stream'}.get(Path(name).suffix,'application/javascript'))

    @asynccontextmanager
    async def lifespan(_):
        async def sweep():
            while True:
                await asyncio.sleep(10)
                expire()
        task = asyncio.create_task(sweep())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            reset()
    app = Starlette(lifespan=lifespan, routes=[
        Route('/',home), Route('/sms',sms,methods=['POST']),
        Route('/source/{year}',source,methods=['GET','POST']),Route('/erase',erase,methods=['POST']),
        Route('/photos',listing), Route('/review',submit,methods=['POST']), Route('/packet',packet),
        Route('/desk/',asset), Route('/desk/{name:path}',asset)
    ])
    from starlette.middleware.base import BaseHTTPMiddleware
    async def privacy(req: Request, use):
        response = await use(req)
        response.headers.update(HEADERS)
        return response
    app.add_middleware(BaseHTTPMiddleware,dispatch=privacy)
    return app
