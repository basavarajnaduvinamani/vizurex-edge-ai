"""Fetch only the dataset source linked by the authors' official MPDD README."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
CACHE=ROOT/'artifacts/mpdd-download';CACHE.mkdir(parents=True,exist_ok=True)
SOURCE='https://github.com/stepanje/MPDD/blob/main/README.md'
LINK='https://vutbr-my.sharepoint.com/:f:/g/personal/xjezek16_vutbr_cz/EhHS_ufVigxDo3MC6Lweau0BVMuoCmhMZj6ddamiQ7-FnA?e=oHKCxI'
records=[]
for suffix in ('&download=1',''):
    record=dict(source=SOURCE,entrypoint=LINK+suffix,attempted_at=datetime.now(timezone.utc).isoformat())
    try:
        response=urllib.request.urlopen(urllib.request.Request(LINK+suffix,headers={'User-Agent':'Mozilla/5.0'}),timeout=30)
        record.update(http_status=response.status,content_type=response.headers.get('Content-Type',''))
        first=response.read(512)
        if first[:2]==b'PK' or 'zip' in record['content_type'].lower():
            path=CACHE/'official-mpdd.zip';total=0;sha=hashlib.sha256()
            with path.open('wb') as f:
                chunk=first
                while chunk:
                    f.write(chunk);sha.update(chunk);total+=len(chunk)
                    if total//(10*1024**2)!=(total-len(chunk))//(10*1024**2):print('DOWNLOAD_BYTES',total,flush=True)
                    chunk=response.read(1024**2)
            record.update(downloaded=True,bytes=total,sha256=sha.hexdigest(),local_archive=str(path.relative_to(ROOT)))
            records.append(record);break
        body=first+response.read(2*1024**2)
        # Keep service HTML local only; never publish potential signed links.
        (CACHE/('response-download.html' if suffix else 'response-entry.html')).write_bytes(body)
        title=re.search(r'<title[^>]*>(.*?)</title>',body.decode('utf8','replace'),re.I|re.S)
        record.update(downloaded=False,reason='Official endpoint returned a document, not a dataset archive',title=title.group(1).strip() if title else 'NOT FOUND')
    except Exception as error:
        record.update(downloaded=False,error_type=type(error).__name__,error=str(error))
        if isinstance(error,urllib.error.HTTPError):record['http_status']=error.code
    records.append(record)
    print(json.dumps(record),flush=True)
(OUT/'download_receipt.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
print('OFFICIAL_DOWNLOAD',any(r.get('downloaded') for r in records),flush=True)
