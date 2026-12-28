"""Official VisA archive download, whole-file checksum, safe extraction and inventory."""
import csv
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import tarfile
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[2];EXP=Path(__file__).resolve().parent
CACHE=ROOT/'artifacts/visa-download';CACHE.mkdir(parents=True,exist_ok=True)
URL='https://amazon-visual-anomaly.s3.us-west-2.amazonaws.com/VisA_20220922.tar'

def fetch(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'VisureX-research'}),timeout=60)
archive=CACHE/'VisA_20220922.tar';partial=archive.with_suffix('.tar.part')
expected=int(urllib.request.urlopen(urllib.request.Request(URL,method='HEAD'),timeout=30).headers['Content-Length'])
if not archive.exists():
    offset=partial.stat().st_size if partial.exists() else 0
    request=urllib.request.Request(URL,headers={'Range':f'bytes={offset}-'} if offset else {})
    response=urllib.request.urlopen(request,timeout=60)
    if offset and response.status!=206:offset=0
    with partial.open('ab' if offset else 'wb') as f:
        count=offset;checkpoint=count//(64*1024**2)
        while chunk:=response.read(1024**2):
            f.write(chunk);count+=len(chunk)
            if count//(64*1024**2)>checkpoint:
                f.flush();checkpoint=count//(64*1024**2);print('DOWNLOAD',count,expected,flush=True)
    assert partial.stat().st_size==expected
    partial.replace(archive)
assert archive.stat().st_size==expected
digest=hashlib.sha256()
with archive.open('rb') as f:
    while chunk:=f.read(4*1024**2):digest.update(chunk)
source_commit=json.loads(fetch('https://api.github.com/repos/amazon-science/spot-diff/commits/main').read())['sha']
for name in ('split_csv/1cls.csv','LICENSE-DATASET'):
    content=fetch(f'https://raw.githubusercontent.com/amazon-science/spot-diff/{source_commit}/{name}').read()
    (EXP/Path(name).name).write_bytes(content)
out=CACHE/'extracted';out.mkdir(exist_ok=True);inventory=[]
with tarfile.open(archive,'r:*') as tar:
    for member in tar:
        inventory.append(dict(name=member.name,bytes=member.size,type=member.type.decode('ascii','replace')))
        if not member.isfile():continue
        target=(out/member.name).resolve()
        if not target.is_relative_to(out.resolve()):raise ValueError('Unsafe archive path')
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.stat().st_size==member.size:continue
        source=tar.extractfile(member)
        with target.open('wb') as f:
            while chunk:=source.read(1024**2):f.write(chunk)
        if len(inventory)%100==0:print('EXTRACT',len(inventory),flush=True)
with (EXP/'archive_inventory.csv').open('w',newline='',encoding='utf8') as f:
    writer=csv.DictWriter(f,fieldnames=['name','bytes','type']);writer.writeheader();writer.writerows(inventory)
receipt=dict(url=URL,source='https://github.com/amazon-science/spot-diff',source_commit=source_commit,
    bytes=expected,sha256=digest.hexdigest(),archive_entries=len(inventory),extracted_root=str(out.relative_to(ROOT)),
    split_csv_sha256=hashlib.sha256((EXP/'1cls.csv').read_bytes()).hexdigest(),
    licence='CC BY4.0, official LICENSE-DATASET saved',completed_at=datetime.now(timezone.utc).isoformat())
(EXP/'download_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('VISA_DOWNLOAD_COMPLETE',json.dumps(receipt),flush=True)
