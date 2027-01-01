"""Create the downloadable sample by rehearsing the HTTP handoff in memory."""
from pathlib import Path
from starlette.testclient import TestClient
from test_relay import CLIENT, REVIEWER, CONFIG, ORIGIN, VALUES
from relay import create, BASE
import re

def example():
    with TestClient(create(CONFIG),base_url=ORIGIN) as web:
        for year in VALUES:
            page=web.get('/',auth=CLIENT).raise_for_status().text
            rev=re.search('data-rev="(.*?)"',page)[1]
            web.post('/source/'+year,auth=CLIENT,
                     content=(BASE.parent/'vision'/'examples'/(year+'.jpg')).read_bytes(),
                     headers={'Origin':ORIGIN,'Content-Type':'image/jpeg',
                              'If-Match':'"'+rev+'"'}).raise_for_status()
        photos=web.get('/photos',auth=REVIEWER).raise_for_status().json()
        web.post('/review',auth=REVIEWER,json=VALUES,
                 headers={'Origin':ORIGIN,'If-Match':'"'+photos['rev']+'"'}).raise_for_status()
        return web.get('/packet',auth=CLIENT).raise_for_status().content

if __name__ == '__main__':
    Path('Folio-sample.pdf').write_bytes(example())
