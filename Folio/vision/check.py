from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess
from fixtures import render

def scan(file,status,*extra):
    r=subprocess.run(['./scan.sh',str(file),*extra],capture_output=True,check=False)
    a=json.loads(r.stdout)
    print(Path(file).name,a,flush=True)
    assert a['status']==status and r.returncode==(2 if status=='hold' else 0)
    if status=='hold':assert 'qre_cents' not in a
    return a
for year,q in zip(range(2022,2026),[12000000,18000000,24000000,24000000]):
    data=scan(f'examples/{year}.jpg','review')
    assert (data['year'],data['line'],data['qre_cents'],data['confirmed'])==(year,28 if year<2024 else 20,q,False)
    x,y,w,h=data['box']
    assert 1070<x<1120 and 320<y<390 and 230<w<360 and 20<h<80
for file in ['missing','conflict']: scan('examples/'+file+'.jpg','hold')
with TemporaryDirectory() as tmp:
    for label,kw in [('bad-line',dict(wrong=True)),('two-years',dict(two=True)),('revision-only',dict(revision_only=True)),('different-form',dict(form='6766')),('duplicate',dict(duplicate=True))]:
        f=Path(tmp)/(label+'.jpg'); f.write_bytes(render(2023,'$180,000.00',**kw));scan(f,'hold')
    zero=Path(tmp)/'zero.jpg';zero.write_bytes(render(2023,'$0.00'))
    assert scan(zero,'review')['qre_cents']==0
scan('examples/2023.jpg','hold','--confirm','2023','0')
assert scan('examples/2023.jpg','confirmed','--confirm','2023','18000000')['confirmed']

# Perturb one observation to exercise consistency gates independently of OCR quality.
import os
data=subprocess.check_output(['tesseract','examples/2023.jpg','stdout','--psm','6','tsv'],
                            env={**os.environ,'OMP_THREAD_LIMIT':'1'})
def mutate(field,value,why):
    rows=data.decode().splitlines()
    pos=next(i for i,row in enumerate(rows) if row.endswith('$180,000.00'))
    row=rows[pos].split('\t');row[field]=value
    rows[pos]='\t'.join(row)
    r=subprocess.run(['./evidence'],input=data+b'---\n'+'\n'.join(rows).encode(),capture_output=True)
    assert r.returncode==2 and json.loads(r.stdout)=={'status':'hold','reason':why}
    print(why,'held')
mutate(11,'$180,008.00','disagreement')
mutate(6,'930','box-disagreement')
mutate(10,'40','confidence')
