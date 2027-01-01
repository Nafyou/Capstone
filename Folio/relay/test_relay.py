"""No credentials, no sockets and no live SMS. All images are invented."""
import base64
import io
import re
import unittest
import secrets
import xml.etree.ElementTree as ET
from unittest.mock import patch
from PIL import Image, ImageDraw
from pypdf import PdfReader
from starlette.testclient import TestClient
from twilio.request_validator import RequestValidator
from relay import create, MAX_AGE, YEARS

ORIGIN = 'https://sandbox.example'
CLIENT = ('client',secrets.token_hex(32))
REVIEWER = ('reviewer',secrets.token_hex(32))
CONFIG = dict(FOLIO_CLIENT=CLIENT[1],FOLIO_REVIEWER=REVIEWER[1],FOLIO_ORIGIN=ORIGIN,
              TWILIO_AUTH_TOKEN=secrets.token_hex(16),TWILIO_ACCOUNT_SID='AC'+'a'*32,
              FOLIO_TO='+12025550101',FOLIO_FROM='+12025550199')
VALUES = dict(zip(YEARS,['120000','180000','240000','240000']))

def fixture(year,amount):
    buf = io.BytesIO()
    im = Image.new('RGB',(700,400),'#fcf8ee')
    pen = ImageDraw.Draw(im)
    for i,line in enumerate(['FOLIO     /     SYNTHETIC EXTRACT',year,'Qualified research expenses',f'USD {float(amount):,.2f}']):
        pen.text((32,32+85*i),line,fill='#183232',font_size=[21,50,27,48][i])
    im.save(buf,'PNG')
    return buf.getvalue()

class Case(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.web = TestClient(create(CONFIG,clock=lambda:self.now),base_url=ORIGIN)
        self.web.__enter__()
        self.addCleanup(self.web.__exit__,None,None,None)

    def sms(self, body, counter=1, bad=False, **kw):
        f = dict(Body=body,AccountSid=CONFIG['TWILIO_ACCOUNT_SID'],MessageSid=f'SM{counter:032x}',
                 From=CONFIG['FOLIO_FROM'],To=CONFIG['FOLIO_TO'],NumMedia='0')
        f.update(kw)
        sign = RequestValidator(CONFIG['TWILIO_AUTH_TOKEN']).compute_signature(ORIGIN+'/sms',f)
        if bad: f['Body']='FOLIO'
        return self.web.post('/sms',data=f,headers={'X-Twilio-Signature':sign})

    def rev(self):
        return re.search('data-rev="(.*?)"',self.web.get('/',auth=CLIENT).text)[1]

    def submit(self, amounts=VALUES, rev=None, role=REVIEWER):
        return self.web.post('/review',auth=role,json=amounts,
              headers={'Origin':ORIGIN,'If-Match':'"'+(rev or self.rev())+'"'})

    def upload(self,year,amount,role=CLIENT,origin=ORIGIN,data=None,rev=None):
        return self.web.post('/source/'+year,auth=role,content=data or fixture(year,amount),
            headers={'Origin':origin,'Content-Type':'image/png','If-Match':'"'+(rev or self.rev())+'"'})

    def four(self,values=VALUES):
        for y,v in values.items():
            self.assertEqual(self.upload(y,v).status_code,204)

    def test_start_and_replay(self):
        xml = self.sms('START')
        self.assertEqual(xml.status_code,200)
        msg=ET.fromstring(xml.content).findtext('Message')
        self.assertIn(ORIGIN+'/',msg)
        for secret in (CLIENT[1],REVIEWER[1],CONFIG['FOLIO_FROM'],CONFIG['FOLIO_TO'],self.rev()):
            self.assertNotIn(secret,msg)
        self.assertNotIn('<Message>',self.sms('START').text)
        self.assertEqual(self.web.get('/').status_code,401)

    def test_webhook_closed(self):
        self.assertEqual(self.sms('HELP',bad=True).status_code,403)
        self.assertEqual(self.sms('START',From='+12025550133').status_code,403)
        self.assertEqual(self.sms('START',To='+12025550133').status_code,403)
        self.assertEqual(self.sms('START',AccountSid='AC'+'b'*32).status_code,403)
        with TestClient(create(dict(FOLIO_CLIENT=CLIENT[1],FOLIO_REVIEWER=REVIEWER[1]))) as c:
            self.assertEqual(c.post('/sms').status_code,404)

    def test_stop_and_provider_reply(self):
        for i,keyword in enumerate(('STOP','HELP','FOLIO','START')):
            self.assertNotIn('<Message>',self.sms(keyword,i,**({'OptOutType':'START'} if keyword=='START' else {})).text)
        self.assertIn(ORIGIN,self.sms('FOLIO',7).text)
        self.assertNotIn('<Message>',self.sms('HELP',8,OptOutType='HELP').text)

    def test_never_retrieve_mms_or_echo(self):
        with patch('socket.socket.connect',side_effect=AssertionError):
            msg = self.sms('sample-private',NumMedia='1',MediaUrl0='https://media.example/pic').text
            self.assertIn("retrieve",msg)
            self.assertNotIn('media.example',msg)
            self.assertNotIn('sample-private',msg)
            self.assertNotIn('<Message>',self.sms('sample-private',2).text)

    def test_permissions(self):
        self.assertEqual(self.web.get('/desk/',auth=CLIENT).status_code,403)
        self.assertEqual(self.web.get('/photos',auth=CLIENT).status_code,403)
        self.assertEqual(self.web.get('/packet').status_code,401)
        self.assertEqual(self.upload('2025',10,REVIEWER).status_code,403)
        self.assertEqual(self.upload('2025',10,origin='https://wrong.example').status_code,403)
        self.assertEqual(self.submit(role=CLIENT).status_code,403)
        self.assertIn('bridge.js',self.web.get('/desk/',auth=REVIEWER).text)
        self.assertIn('FolioBridge',self.web.get('/desk/bridge.js',auth=REVIEWER).text)
        self.assertIn('client.js',self.web.get('/',auth=CLIENT).text)

    def test_missing_is_not_zero(self):
        self.assertEqual(self.submit().status_code,409)
        self.assertEqual(self.web.get('/packet',auth=CLIENT).status_code,404)
        self.four()
        for v in [None,False,'','-1','1e5','05','0.001',0]:
            self.assertEqual(self.submit({**VALUES,'2023':v}).status_code,422)
        self.assertEqual(self.web.get('/packet',auth=CLIENT).status_code,404)

    def test_bad_photo(self):
        self.assertEqual(self.upload('2022',0,data=b'not a photo').status_code,422)
        self.assertEqual(self.upload('2022',0,data=b'0'*6300000).status_code,413)

    def test_round_trip(self):
        self.four()
        rows=self.web.get('/photos',auth=REVIEWER).json()
        self.assertEqual([p['year'] for p in rows['photos']],[2022,2023,2024,2025])
        for p in rows['photos']:
            raw=base64.b64decode(p['dataUrl'].split(',')[1])
            self.assertEqual(raw,self.web.get('/source/'+str(p['year']),auth=CLIENT).content)
        self.assertEqual(self.submit(rev=rows['rev']).status_code,204)
        for role in (CLIENT, REVIEWER):
            packet=self.web.get('/packet',auth=role)
            self.assertEqual(packet.status_code,200)
            self.assertIn('no-store',packet.headers['cache-control'])
            pdf = PdfReader(io.BytesIO(packet.content))
            self.assertEqual(len(pdf.pages),5)
            self.assertIn('$21,000.00',pdf.pages[0].extract_text())
            self.assertTrue(all(len(p.images)==1 for p in list(pdf.pages)[1:]))
        self.assertEqual(self.submit(rev=rows['rev']).status_code,412)

    def test_version_race(self):
        self.four()
        rev = self.rev()
        self.assertEqual(self.submit(rev=rev).status_code,204)
        fresh = self.rev()
        self.assertEqual(self.upload('2023','0',rev=fresh).status_code,204)
        self.assertEqual(self.web.get('/packet',auth=CLIENT).status_code,404)
        self.assertEqual(self.submit(rev=fresh).status_code,412)
        self.assertEqual(self.submit({**VALUES,'2023':'0'}).status_code,204)
        pdf=PdfReader(io.BytesIO(self.web.get('/packet',auth=CLIENT).content))
        self.assertIn('$14,400.00',pdf.pages[0].extract_text())

    def test_expiry_and_erase(self):
        self.four()
        self.submit()
        self.now += MAX_AGE
        self.assertEqual(self.web.get('/packet',auth=CLIENT).status_code,404)
        self.assertEqual(self.web.get('/source/2025',auth=REVIEWER).status_code,404)
        self.four()
        r=self.web.post('/erase',auth=CLIENT,headers={'Origin':ORIGIN,'If-Match':'"'+self.rev()+'"'})
        self.assertEqual(r.status_code,204)
        self.assertEqual(self.web.get('/photos',auth=REVIEWER).status_code,409)

    def test_full_fixture(self):
        from example import example
        pdf=PdfReader(io.BytesIO(example()))
        self.assertEqual(len(pdf.pages),5)
        self.assertEqual(len(pdf.pages[0]['/Annots']),4)
        for page in pdf.pages:
            self.assertIn('SYNTHETIC',page.extract_text())
        self.assertIn('$21,000.00',pdf.pages[0].extract_text())

    def test_reviewer_dependencies(self):
        page = self.web.get('/desk/',auth=REVIEWER)
        self.assertNotIn('Photos stay on this device.',page.text)
        self.assertIn('wasm-unsafe-eval',page.headers['content-security-policy'])
        self.assertLess(page.text.index('bridge.js'),page.text.index('folio.js'))
        for filename in ['folio.css','folio.js','tax.js','check.js','ocr.js','vendor/tesseract.min.js',
                         'vendor/worker.min.js','vendor/tesseract-core-lstm.wasm.js','vendor/eng.traineddata']:
            self.assertEqual(self.web.get('/desk/'+filename,auth=REVIEWER).status_code,200)
        self.assertEqual(self.web.get('/desk/relay.py',auth=REVIEWER).status_code,404)
