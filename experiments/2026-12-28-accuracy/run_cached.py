"""Category-scoped, restartable feature cache for the unchanged Phase-A scoring path.

FP32 storage for A1; raw FP16 block outputs for FP16 models. Memory-mapped
cache avoids assuming that several GB of free CPU RAM exist on this laptop.
"""
import argparse, copy, gc, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
from collections import defaultdict
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
import run_phaseA as R

OriginalBackbone=R.Backbone
OriginalRun=R.run
original_mask=R.background_mask
CACHE_ROOT=Path(os.environ.get('VISUREX_ACCURACY_CACHE',str(R.ROOT/'artifacts/accuracy-cache'))).resolve()

def image_key(rgb):return hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest()

class Decode(Dataset):
    def __init__(self,tasks,res):
        self.tasks=tasks
        self.transform=transforms.Compose([transforms.ToPILImage(),transforms.Resize(res,interpolation=transforms.InterpolationMode.BICUBIC,antialias=True),transforms.ToTensor(),transforms.Normalize((.485,.456,.406),(.229,.224,.225))])
    def __len__(self):return len(self.tasks)
    def __getitem__(self,i):
        path,angle=self.tasks[i];rgb=R.read_rgb(path)
        if angle:rgb=R.rotate_image(rgb,angle)
        key=image_key(rgb);x=self.transform(rgb);h,w=x.shape[1:];x=x[:,:h-h%14,:w-w%14]
        return key,x,(x.shape[1]//14,x.shape[2]//14)

def collate(items):return items

def save_json(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8');tmp.replace(p)

class CachedBackbone:
    is_cached=True
    def __init__(self,base,directory,layers):
        if layers not in ('last','mid+last'):raise ValueError('Cached path supports only last or mid+last')
        self.base=base;self.directory=directory;self.layers=layers
        self.torch,self.device,self.fp16=base.torch,base.device,base.fp16
    def __call__(self,rgb):
        p=self.directory/(image_key(rgb)+'.npy')
        if not p.exists():raise RuntimeError('Feature cache miss; refusing hidden forward '+str(p))
        raw=np.load(p,mmap_mode='r');last=torch.from_numpy(np.array(raw[-1],copy=True)).float()
        if self.layers=='last':f=last
        else:
            assert len(raw)==2
            mid=torch.from_numpy(np.array(raw[0],copy=True)).float().to(self.device)
            # Match the original GPU combination before any bank/query FP16 cast.
            f=torch.stack([torch.nn.functional.normalize(mid,dim=-1),torch.nn.functional.normalize(last.to(self.device),dim=-1)]).mean(0)
        # Tensor shape metadata is adjacent, avoiding image preparation in the scoring loop.
        grid=tuple(json.loads(p.with_suffix('.json').read_text())['grid'])
        return f.to(self.device),last,grid

def prefill(base,tasks,directory,batch_size,workers,dual):
    directory.mkdir(parents=True,exist_ok=True)
    loader=DataLoader(Decode(tasks,base.res),batch_size=batch_size,num_workers=workers,collate_fn=collate,
                      prefetch_factor=1 if workers else None,persistent_workers=False)
    blocks=[len(base.model.blocks)//2-1,len(base.model.blocks)-1] if dual else [len(base.model.blocks)-1]
    oom=[];count=0;started=time.perf_counter()
    def batch(items):
        if not items:return
        x=torch.stack([i[1] for i in items]).to(base.device)
        if base.fp16:x=x.half()
        try:
            with torch.inference_mode():outs=base.model.get_intermediate_layers(x,n=blocks)
            for j,(key,_,grid) in enumerate(items):
                raw=np.stack([o[j].detach().cpu().numpy() for o in outs])
                assert np.isfinite(raw).all()
                p=directory/(key+'.npy');np.save(p,raw)
                save_json(p.with_suffix('.json'),dict(grid=grid,dtype=str(raw.dtype),blocks=blocks))
        except torch.cuda.OutOfMemoryError:
            del x;torch.cuda.empty_cache();oom.append(len(items))
            if len(items)==1:raise
            middle=len(items)//2;batch(items[:middle]);batch(items[middle:])
    for items in loader:
        if os.environ.get('VISUREX_PHASE_DEADLINE_EPOCH') and time.time()>float(os.environ['VISUREX_PHASE_DEADLINE_EPOCH']):raise TimeoutError('Strict phase deadline during feature extraction')
        groups=defaultdict(list)
        for it in items:
            if not (directory/(it[0]+'.npy')).exists():groups[tuple(it[1].shape)].append(it)
        for same_shape in groups.values():
            if shutil.disk_usage(directory).free<1536*1024**2:raise RuntimeError('Feature cache blocked: reserve1.5GiB disk')
            batch(same_shape)
        count+=len(items)
        if count%max(1,batch_size*5)==0:print('CACHE',count,len(tasks),flush=True)
    meta=dict(tasks=len(tasks),unique_files=len(list(directory.glob('*.npy'))),seconds=time.perf_counter()-started,
              requested_batch_size=batch_size,oom_batch_sizes=oom,blocks=blocks,
              peak_cuda_bytes=torch.cuda.max_memory_allocated() if str(base.device).startswith('cuda') else None,
              storage='raw model output dtype; FP32 A1,FP16 A2; memory-mapped per-image cache',workers=workers)
    target=directory/'CACHE.json'
    if target.exists():target=directory/f'CACHE_REUSE_{time.time_ns()}.json'
    save_json(target,meta);return meta

def memo_mask(features,grid,*args,**kwargs):
    key=(hashlib.sha256(np.ascontiguousarray(features).tobytes()).digest(),tuple(grid))
    if key not in memo_mask.cache:memo_mask.cache[key]=original_mask(features,grid,*args,**kwargs)
    return memo_mask.cache[key]
memo_mask.cache={}

def run(a,batch_size,workers,keep_cache=False,layer_options=None,rot_options=None):
    if a.dataset!='visa' or a.subset!='tune':raise ValueError('Cached tuning path accepts VisA T only; report H is locked until freeze')
    split=json.loads(Path(a.split_file).read_text(encoding='utf-8'));assert split==R.make_visa_split(R.EXP/'splits/visa_1cls.csv')
    from threadpoolctl import threadpool_limits
    threadpool_limits(a.threads)
    R.cv2.setNumThreads(a.threads)
    torch.set_num_threads(a.threads);torch.manual_seed(0)
    base=OriginalBackbone(a.backbone,a.res,'mid+last',a.weights,a.fp16,'cuda')
    cats=a.categories or R.VISA_CATEGORIES
    for cat in cats:
        variants=[]
        for layer in layer_options or [a.layers]:
            for rot in rot_options or [a.rot]:
                v=copy.copy(a);v.layers=layer;v.rot=rot;v.categories=[cat];variants.append(v)
        finished=R.done_keys(Path(a.out))
        if all((R.config_id(v,k),cat,str(seed),a.subset) in finished for v in variants for k in a.k for seed in a.seeds):
            print('CATEGORY ALREADY COMPLETE',cat,flush=True);continue
        train,_,test=R.load_visa(a.data_root,cat,split,'tune');_,cal=R.reference_and_calibration(train,8,0)
        angles=tuple(sorted({angle for v in variants for angle in R.rotation_angles(v.rot)}))
        refs=train[:48] if 'full' not in a.k else R.reference_and_calibration(train,'full',0)[0]
        tasks=[(it.path,ang) for it in refs for ang in angles]+[(it.path,0) for it in cal+test]
        signature=hashlib.sha256(json.dumps(dict(backbone=a.backbone,res=a.res,fp16=a.fp16,angles=angles,dual=a.backbone.endswith('vitb14')),sort_keys=True).encode()).hexdigest()[:12]
        directory=CACHE_ROOT/cat/signature
        meta=prefill(base,tasks,directory,batch_size,workers,a.backbone.endswith('vitb14'))
        save_json(Path(a.out).parent/'cache_execution'/f'{cat}-{signature}.json',meta)
        R.background_mask=memo_mask
        try:
            for one in variants:
                cached=CachedBackbone(base,directory,one.layers)
                R.Backbone=lambda *args,**kwargs:cached
                OriginalRun(one)
        finally:R.Backbone=OriginalBackbone;R.background_mask=original_mask
        # Remove only our regenerable arrays after all named category rows are saved.
        if not keep_cache:
            assert directory.resolve().is_relative_to(CACHE_ROOT)
            for p in directory.glob('*.npy'):p.unlink()
            save_json(directory/'CACHE_REMOVAL.json',dict(reason='All named condition rows saved; keep scores and metadata, arrays regenerable',time=time.time()))
        memo_mask.cache.clear();gc.collect();torch.cuda.empty_cache()

def main():
    # Reuse the authoritative runner parser and computation; only replace run dispatch.
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--batch-size',type=int,default=16);p.add_argument('--workers',type=int,default=0);p.add_argument('--keep-cache',action='store_true');p.add_argument('--layer-options',nargs='+');p.add_argument('--rot-options',nargs='+',type=int)
    cache_args,remaining=p.parse_known_args()
    R.run=lambda a:run(a,cache_args.batch_size,cache_args.workers,cache_args.keep_cache,cache_args.layer_options,cache_args.rot_options)
    R.main(remaining)

if __name__=='__main__':main()
