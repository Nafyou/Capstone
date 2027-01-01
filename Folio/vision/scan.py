"""Only local, trusted synthetic crops. Read once, hand over bytes not filenames."""
import json, os, subprocess, sys
from pathlib import Path

def hold(why):
    print(json.dumps({'status':'hold','reason':why}))
    raise SystemExit(2)

if len(sys.argv) not in (2,5) or (len(sys.argv)==5 and sys.argv[2]!='--confirm'):
    raise SystemExit('scan.sh SYNTHETIC.jpg [--confirm YEAR QRE_CENTS]')
try:
    with open(sys.argv[1], 'rb') as f: crop=f.read(3_000_001)
    if len(crop)>3_000_000 or not crop.startswith(b'\xff\xd8\xff'): hold('input')
    def ocr(mode):
        return subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm',mode,'tsv'],
            input=crop,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=True,
            env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.rstrip()+b'\n'
    data=ocr('6')+b'---\n'+ocr('11')
    result=subprocess.run([Path(__file__).resolve().parent/'evidence'],input=data,capture_output=True,timeout=5)
    row=json.loads(result.stdout)
except (OSError,ValueError,subprocess.SubprocessError):
    hold('scanner-unavailable')
if row.get('status')=='review' and len(sys.argv)==5:
    if sys.argv[3:]!=[str(row['year']),str(row['qre_cents'])]: hold('review-mismatch')
    row.update(status='confirmed',confirmed=True)
print(json.dumps(row))
raise SystemExit(result.returncode)
