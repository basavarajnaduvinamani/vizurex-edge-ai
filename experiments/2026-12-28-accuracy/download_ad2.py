"""Official AD2 CPU/network acquisition; no model inference or private submission."""
import argparse, hashlib, json, shutil, tarfile, time
from pathlib import Path
from datetime import datetime, timezone
import requests

EXP=Path(__file__).resolve().parent

class HashedReader:
    def __init__(self,raw,tag):self.raw=raw;self.h=hashlib.sha256();self.n=0;self.tag=tag;self.started=time.monotonic();self.logged=0
    def read(self,n=-1):
        b=self.raw.read(n);self.h.update(b);self.n+=len(b)
        elapsed=time.monotonic()-self.started
        if self.n-self.logged>=64*1024**2:
            print('AD2 STREAM',self.tag,self.n,'bytes',round(elapsed,1),'seconds',flush=True);self.logged=self.n
        if elapsed>90 and self.n/elapsed<100*1024:raise RuntimeError('Download throughput below100KiB/s after90s; checkpoint blocked rather than silently hanging')
        return b

def download(root,cat,train_limit=0):
    receipt=EXP/'acquisition'/f'{cat}.json';receipt.parent.mkdir(exist_ok=True)
    if receipt.exists() and json.loads(receipt.read_text()).get('complete'):return
    url=f'https://mvtec-datasets.com/datasets/mvtec_ad2/{cat}.tar.gz'
    root.mkdir(parents=True,exist_ok=True);base=root.resolve()
    print('AD2 REQUEST',cat,url,flush=True)
    with requests.get(url,stream=True,timeout=(20,90)) as response:
        response.raise_for_status();print('AD2 RESPONSE',cat,response.status_code,response.headers.get('Content-Length'),flush=True)
        source=HashedReader(response.raw,cat);files=[];skipped=0
        with tarfile.open(fileobj=source,mode='r|gz') as archive:
            for m in archive:
                if not m.isfile():continue
                if not {'train','validation','test_public'} & set(Path(m.name).parts):skipped+=1;continue
                if train_limit and 'train' in Path(m.name).parts:
                    stem=Path(m.name).stem;prefix=stem.split('_',1)[0]
                    if not prefix.isdigit():raise RuntimeError('Unexpected training filename; cannot safely select first references: '+m.name)
                    if int(prefix)>=train_limit:skipped+=1;continue
                dest=(root/m.name).resolve()
                assert dest.is_relative_to(base),'Unsafe archive path'
                if shutil.disk_usage(root).free-m.size<3*1024**3:raise RuntimeError('Keep 3GiB free for accuracy-study caches; remaining AD2 acquisition blocked by disk')
                dest.parent.mkdir(parents=True,exist_ok=True)
                h=hashlib.sha256()
                with archive.extractfile(m) as src,dest.open('wb') as out:
                    for b in iter(lambda:src.read(1024*1024),b''):out.write(b);h.update(b)
                files.append(dict(path=str(dest.relative_to(base)).replace('\\','/'),bytes=m.size,sha256=h.hexdigest()))
                if len(files)%50==0:print('AD2',cat,len(files),'files',source.n,'archive bytes',flush=True)
        while source.read(1024*1024):pass
        expected=int(response.headers.get('Content-Length',source.n));assert source.n==expected
        receipt.write_text(json.dumps(dict(complete=True,category=cat,url=url,downloaded_utc=datetime.now(timezone.utc).isoformat(),archive_bytes=source.n,archive_sha256=source.h.hexdigest(),files=files,unneeded_members_skipped=skipped,train_limit=train_limit,scope='selected train references/validation/test_public only; full-shot needs remaining train normals when train_limit>0; no private submission prepared or sent',license='CC BY-NC-SA4.0; non-commercial'),indent=2)+'\n')
        print('AD2 COMPLETE',cat,len(files),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--categories',nargs='+',default=['vial','wallplugs']);p.add_argument('--train-limit',type=int,default=0);p.add_argument('--jobs',type=int,default=1);a=p.parse_args()
    def work(cat):
        try:download(a.root,cat,a.train_limit)
        except Exception as e:
            print('AD2 BLOCKED',cat,type(e).__name__,str(e),flush=True)
            d=EXP/'acquisition';d.mkdir(exist_ok=True);(d/f'{cat}-blocked.json').write_text(json.dumps(dict(category=cat,error=str(e),time=datetime.now(timezone.utc).isoformat()),indent=2)+'\n')
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:list(pool.map(work,a.categories))
