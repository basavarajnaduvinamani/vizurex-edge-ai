"""Dev-only model search. Never open an MVTec screw test image."""
import argparse
import gc
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from sklearn.metrics import roc_auc_score
import torch
from torchvision import transforms

ROOT=Path(__file__).resolve().parents[2]
EXP=Path(__file__).resolve().parent
CACHE=ROOT/"artifacts/2026-12-27-push/dev"
sys.path.insert(0,str(ROOT/"src"))
from visurex_fewshot.backbones import DinoV2Backbone, PatchCoreBackbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN,ForegroundMask
from patchcore.sampler import ApproximateGreedyCoresetSampler


class CachedNormSampler(ApproximateGreedyCoresetSampler):
    """Cache only the immutable bank norm; retain the inherited arithmetic."""
    def _compute_batchwise_differences(self,a,b):
        key=(a.data_ptr(),tuple(a.shape),a.device)
        if getattr(self,"_key",None)!=key:
            self._key=key
            self._norm=a.unsqueeze(1).bmm(a.unsqueeze(2)).reshape(-1,1)
        bn=b.unsqueeze(1).bmm(b.unsqueeze(2)).reshape(1,-1)
        return (-2*a.mm(b.T)+self._norm+bn).clamp(0,None).sqrt()


class StreamingForegroundMask(ForegroundMask):
    """Same first reference PCA direction, without allocating the full SVD U."""
    def __init__(self,reference,grid):
        flat=reference.reshape(-1,reference.shape[-1])
        self.mean=np.zeros(flat.shape[1],dtype=np.float64)
        for start in range(0,len(flat),4096):
            self.mean+=flat[start:start+4096].astype(np.float64).sum(axis=0)
        self.mean/=len(flat)
        covariance=np.zeros((flat.shape[1],flat.shape[1]),dtype=np.float64)
        for start in range(0,len(flat),4096):
            centered=flat[start:start+4096].astype(np.float64)-self.mean
            covariance+=centered.T@centered
        _,vectors=np.linalg.eigh(covariance)
        self.direction=vectors[:,-1]
        h,w=grid
        centre=np.zeros((h,w),dtype=bool)
        centre[h//4:h-h//4,w//4:w-w//4]=True
        middle=outer=0.
        for image in reference:
            projected=self._project(image)
            middle+=projected[centre.ravel()].sum()
            outer+=projected[~centre.ravel()].sum()
        if middle/centre.sum()<outer/(~centre).sum():
            self.direction=-self.direction


def sampler_smoke():
    source=np.random.default_rng(42).normal(size=(400,384)).astype("float32")
    sampled=[]
    for cls in (ApproximateGreedyCoresetSampler,CachedNormSampler):
        np.random.seed(7)
        torch.manual_seed(7)
        with torch.inference_mode():
            sampled.append(cls(.1,torch.device("cuda")).run(source))
    assert np.array_equal(*sampled)
    write_json(EXP/"dev_sampler_smoke.json",dict(n=400,retained=40,seed=7,identical=True))


def write_json(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value,indent=2)+"\n",encoding="utf8")
    for attempt in range(10):
        try:
            temporary.replace(path)
            break
        except PermissionError:
            if attempt==9: raise
            time.sleep(.1*(attempt+1))


def safe_path(path):
    path=Path(path).resolve()
    forbidden=ROOT/"data/raw/mvtec_ad/screw/test"
    if path==forbidden or forbidden in path.parents:
        raise ValueError("Part 2 cannot read screw test images")
    return path


def setup():
    manifest=EXP/"dev_split.json"
    if manifest.exists():
        return json.loads(manifest.read_text())
    train=sorted((ROOT/"data/raw/mvtec_ad/screw/train/good").glob("*.png"))
    assert len(train)==320
    rng=np.random.default_rng(0)
    held=set(rng.choice(len(train),size=64,replace=False))
    pool=[str(p.relative_to(ROOT)) for i,p in enumerate(train) if i not in held]
    good=[p for i,p in enumerate(train) if i in held]
    images=[]
    for base,path in enumerate(good):
        images.append(dict(path=str(path.relative_to(ROOT)),label=0,cluster=base,kind="good"))
    for base,path in enumerate(good):
        with Image.open(safe_path(path)) as source:
            image=source.convert("RGB")
        array=np.asarray(image)
        luminance=array.mean(axis=2)
        # Dark foreground locations provide a reproducible heuristic for where
        # thread scratches are placed. These are synthetic labels, not annotations.
        ys,xs=np.where(luminance<=np.quantile(luminance,.12))
        point=int(rng.integers(len(xs)))
        x,y=int(xs[point]),int(ys[point])
        for kind in ("cutpaste","scratch"):
            changed=image.copy()
            if kind=="cutpaste":
                side=int(rng.integers(16,49))
                sx=int(rng.integers(max(1,image.width-side)))
                sy=int(rng.integers(max(1,image.height-side)))
                patch=image.crop((sx,sy,sx+side,sy+side))
                changed.paste(patch,(min(x,image.width-side),min(y,image.height-side)))
            else:
                draw=ImageDraw.Draw(changed)
                dx,dy=int(rng.integers(10,35)),int(rng.integers(-30,31))
                draw.line((x,y,x+dx,y+dy),fill=(245,245,245),width=2)
            output=CACHE/"synthetic"/f"{base:03d}_{kind}.png"
            output.parent.mkdir(parents=True,exist_ok=True)
            changed.save(output)
            images.append(dict(path=str(output.relative_to(ROOT)),label=1,cluster=base,kind=kind))
    cross=[]
    for category in ("metal_nut","grid"):
        for path in sorted((ROOT/"data/raw/mvtec_ad"/category/"test").glob("*/*.png")):
            if path.parent.name!="good":
                cross.append(dict(path=str(path.relative_to(ROOT)),category=category))
    result=dict(seed=0,pool=pool,images=images,cross_category_defects=cross,
                caveat="Synthetic scratch placement uses a dark-foreground heuristic; no thread annotation is available.")
    assert len(pool)==256 and len(images)==192
    assert not set(pool)&{r["path"] for r in images}
    write_json(manifest,result)
    return result


def backbone(config,device):
    if config["family"]=="patchcore":
        return PatchCoreBackbone(image_size=config["size"],device=torch.device(device))
    model=DinoV2Backbone(image_size=448,device=torch.device(device))
    if config.get("multi"):
        activation={}
        model.model.blocks[7].register_forward_hook(lambda module,inputs,output:activation.update(eighth=output))
        original=model.embed
        def embed(images):
            last,grid=original(images)
            early=model.model.norm(activation["eighth"])[:,model.model.num_prefix_tokens:]
            return np.concatenate((early.detach().cpu().numpy(),last),axis=-1).astype(np.float32),grid
        model.embed=embed
    return model


def transform_for(size):
    return transforms.Compose([transforms.Resize(round(size*256/224)),transforms.CenterCrop(size),
        transforms.ToTensor(),transforms.Normalize((.485,.456,.406),(.229,.224,.225))])


def extract(config, rows, group, device="cuda",tile=False):
    size=config["size"]
    signature=f'{config["family"]}-{size}-multi{config.get("multi",False)}-{group}-tile{tile}'+("-cpu" if device=="cpu" else "")
    path=CACHE/"features"/(signature+".npy")
    meta=path.with_suffix(".json")
    if path.exists() and meta.exists():
        return np.load(path,mmap_mode="r"),json.loads(meta.read_text())
    model=backbone(config,device)
    transform=transform_for(size)
    last_grid=None
    def embed(row):
        nonlocal last_grid
        with Image.open(safe_path(ROOT/row["path"])) as source:
            image=source.convert("RGB")
        if tile:
            pixels=np.asarray(image)
            h,w=pixels.shape[:2]
            pixels=np.pad(pixels,((max(0,(896-h)//2),max(0,896-h-(896-h)//2)),
                                  (max(0,(896-w)//2),max(0,896-w-(896-w)//2)),(0,0)),mode="edge")
            h,w=pixels.shape[:2]
            image=Image.fromarray(pixels).crop(((w-896)//2,(h-896)//2,(w+896)//2,(h+896)//2))
            views=[image.crop((x,y,x+448,y+448)) for y in (0,448) for x in (0,448)]
            pipeline=transforms.Compose([transforms.ToTensor(),transforms.Normalize((.485,.456,.406),(.229,.224,.225))])
        else:
            views=[image]
            pipeline=transform
        embedded=[]
        for view in views:
            tokens,last_grid=model.embed(pipeline(view).unsqueeze(0))
            embedded.append(tokens)
        return np.concatenate(embedded)
    for _ in range(3):
        embed(rows[0])
    path.parent.mkdir(parents=True,exist_ok=True)
    times=[]
    array=None
    for i,row in enumerate(rows):
        start=time.perf_counter()
        tokens=embed(row)
        times.append(1000*(time.perf_counter()-start))
        if array is None:
            array=np.lib.format.open_memmap(path,mode="w+",dtype="float32",shape=(len(rows),*tokens.shape))
        array[i]=tokens
        if i%10==0:
            array.flush()
            print("EXTRACT",signature,i,len(rows),flush=True)
    array.flush()
    metadata=dict(grid=last_grid,ms=times,device=device,peak_mb=torch.cuda.max_memory_allocated()/1024**2)
    write_json(meta,metadata)
    del array,model
    torch.cuda.empty_cache()
    return np.load(path,mmap_mode="r"),metadata


def metrics(scores,labels):
    good=np.sort(scores[labels==0])
    tau=float(good[-math.floor(.05*len(good))-1])
    return dict(auroc=float(roc_auc_score(labels,scores)),
                pauc=float(roc_auc_score(labels,scores,max_fpr=.05)),
                recall=float(np.mean(scores[labels==1]>tau)),tau=tau,
                fa=float(np.mean(scores[labels==0]>tau)))


def fit_detector(config,seed,pool,grid,device):
    indices=np.arange(len(pool)) if config['k']=='all' else np.sort(
        np.random.default_rng(seed).choice(len(pool),config['k'],replace=False))
    reference=np.concatenate([pool[i] for i in indices])
    settings=DetectorConfig(metric='l2' if config['family']=='patchcore' else 'cosine',
        aggregation='max' if config['family']=='patchcore' else 'mean_top',
        coreset_fraction=.1 if config.get('coreset') else None,
        masking=bool(config.get('mask')))
    detector=KShotPatchNN(settings,seed=seed,device=torch.device(device),num_workers=4)
    identity={k:v for k,v in config.items() if k not in ('name','mask','tile')}
    key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:12]
    cached=CACHE/'banks'/f'{key}-{seed}.npy'
    if not cached.exists():
        # Early rows used a display-name-based cache key. Reuse that same bank
        # when only the query mask/tiling changes, without a duplicate refit.
        for base in CONFIGS:
            if {k:v for k,v in base.items() if k!='name'}==identity:
                legacy=hashlib.sha256(json.dumps(base,sort_keys=True).encode()).hexdigest()[:12]
                legacy_path=CACHE/'banks'/f'{legacy}-{seed}.npy'
                if legacy_path.exists(): cached=legacy_path;break
    print('FIT',config['name'],seed,reference.shape,device,flush=True)
    if cached.exists() and device=='cuda':
        bank=np.load(cached)
        detector.grid=tuple(grid)
        detector.memory_size=len(bank)
        detector._device_bank=torch.as_tensor(bank,device=device)
        detector.mask=StreamingForegroundMask(reference,tuple(grid)) if settings.masking else None
        return detector
    import patchcore.sampler
    import visurex_fewshot.detector as detector_module
    original=patchcore.sampler.ApproximateGreedyCoresetSampler
    original_mask=detector_module.ForegroundMask
    patchcore.sampler.ApproximateGreedyCoresetSampler=CachedNormSampler
    detector_module.ForegroundMask=StreamingForegroundMask
    try:
        with torch.inference_mode():
            detector.fit(reference,tuple(grid))
    finally:
        patchcore.sampler.ApproximateGreedyCoresetSampler=original
        detector_module.ForegroundMask=original_mask
    # Retain expensive fitted coresets for the measured ensemble replay.
    if config.get('coreset') and detector._device_bank is not None:
        cached.parent.mkdir(exist_ok=True)
        np.save(cached,detector._device_bank.cpu().numpy())
    return detector


def score_features(detector,features):
    return max(float(detector.predict(tokens[None])[0][0]) for tokens in features)


def work(config,seed,device="cuda"):
    if config.get('tile'):
        # A full tiled FP32 cache exceeds the remaining disk. Embed once per
        # image, score all fixed seeds, checkpoint the scores instead.
        from dev_tiles import stream_all_seeds
        return stream_all_seeds(config,device)
    execution_commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    manifest=setup()
    output=EXP/"dev_rows"/f'{config["name"]}-{seed}.json'
    if output.exists():return
    torch.set_num_threads(4)
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.cuda.reset_peak_memory_stats()
    pool,pm=extract(config,[dict(path=p) for p in manifest["pool"]],"pool",device=device)
    query,qm=extract(config,manifest["images"],"dev",device=device,tile=config.get("tile",False))
    cross,cm=extract(config,manifest["cross_category_defects"],"cross",device=device,tile=config.get("tile",False))
    fallback=device=="cpu"
    detector=fit_detector(config,seed,pool,pm['grid'],device)
    def score(features):
        return score_features(detector,features)
    detector.predict(query[0,:1])
    scores=[]
    timings=[]
    labels=np.array([r["label"] for r in manifest["images"]])
    timing_ids=set([*range(10),*range(64,74)])
    for i,tokens in enumerate(query):
        start=time.perf_counter()
        scores.append(score(tokens))
        if i in timing_ids:
            timings.append(qm["ms"][i]+1000*(time.perf_counter()-start))
        if i%10==0: print("SCORE",config["name"],seed,i,len(query),flush=True)
    scores=np.asarray(scores)
    row=dict(config=config,seed=seed,**metrics(scores,labels),
             gpu_ms_median=float(np.median(timings)) if not fallback else None,
             hybrid_cpu_search_ms_median=float(np.median(timings)) if fallback else None,
             timing_n=len(timings),peak_gpu_mb=max(pm["peak_mb"],qm["peak_mb"],torch.cuda.max_memory_allocated()/1024**2),
             cpu_search_fallback=fallback,n_good=64,n_synthetic_defects=128,
             command=subprocess.list2cmdline(sys.argv),
             execution_commit=execution_commit)
    sanity={}
    for i,tokens in enumerate(cross):
        category=manifest["cross_category_defects"][i]["category"]
        sanity.setdefault(category,[]).append(score(tokens))
    row["ood_sanity"]={cat:dict(n=len(values),above_dev_threshold=int(np.sum(np.array(values)>row["tau"])))
                       for cat,values in sanity.items()}
    row["ood_caveat"]="Cross-category defects compared against screw references; this is an OOD sanity check, not transfer accuracy."
    prediction=EXP/"dev_scores"/f'{config["name"]}-{seed}.npz'
    prediction.parent.mkdir(exist_ok=True)
    np.savez_compressed(prediction,scores=scores,labels=labels,clusters=np.array([r["cluster"] for r in manifest["images"]]))
    write_json(output,row)
    print("COMPLETE",config["name"],seed,row["pauc"],flush=True)


CONFIGS=[
 dict(name="c1_dino448_k16",family="dino",size=448,k=16),
 dict(name="c2_patchcore320",family="patchcore",size=320,k="all",coreset=True),
 dict(name="c2_patchcore512",family="patchcore",size=512,k="all",coreset=True),
 dict(name="c3_dino448_full",family="dino",size=448,k="all"),
 dict(name="c4_multi448_k16",family="dino",size=448,k=16,multi=True),
 dict(name="c4_multi448_full",family="dino",size=448,k="all",multi=True),
]


def run(config,seed,deadline):
    if (EXP/"dev_rows"/f'{config["name"]}-{seed}.json').exists():
        return True
    config_file=CACHE/"configs"/(config["name"]+".json")
    write_json(config_file,config)
    log=CACHE/"logs"/f'{config["name"]}-{seed}.log'
    log.parent.mkdir(exist_ok=True)
    remaining=deadline-time.monotonic()
    if remaining<30:return False
    command=[sys.executable,"-B",str(Path(__file__).resolve()),"--worker",str(config_file),"--seed",str(seed)]
    try:
        with log.open("a") as stream:
            stream.write('\nRESUME '+datetime.now(timezone.utc).isoformat()+'\n')
            stream.flush()
            process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            stopped=False
            while process.poll() is None:
                time.sleep(5)
                if time.monotonic()>=deadline or time.time()-log.stat().st_mtime>900:
                    process.terminate()
                    process.wait()
                    stopped=True
                    break
        status=dict(returncode=process.returncode,command=command,
                    stopped_by_watchdog=stopped)
    except OSError as error:
        status=dict(error=str(error),command=command)
    write_json(log.with_suffix(".status.json"),status)
    return (EXP/"dev_rows"/f'{config["name"]}-{seed}.json').exists()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--worker",type=Path)
    parser.add_argument("--seed",type=int)
    parser.add_argument("--sampler-smoke",action="store_true")
    args=parser.parse_args()
    if args.sampler_smoke:
        sampler_smoke()
        return
    if args.worker:
        config=json.loads(args.worker.read_text())
        cpu_fallback=False
        try:
            work(config,args.seed)
        except torch.cuda.OutOfMemoryError:
            cpu_fallback=True
        if cpu_fallback:
            gc.collect()
            torch.cuda.empty_cache()
            print("GPU memory exceeded; rerunning the entire configuration on CPU",flush=True)
            work(config,args.seed,device="cpu")
        return
    setup()
    # The owner-directed KSDD2 pause must not consume this process's active
    # work budget. A generous active cap plus stall watchdog replaces the old
    # ten-minute worker cap, which could interrupt a valid full coreset fit.
    deadline=time.monotonic()+6*3600
    for config in CONFIGS:
        for seed in (0,1,2):
            run(config,seed,deadline)
            if time.monotonic()>=deadline:
                print("Active process budget exhausted; checkpoints preserved",flush=True)
                return
    rows=[json.loads(p.read_text()) for p in (EXP/"dev_rows").glob("*.json")]
    complete=[c for c in CONFIGS if len([r for r in rows if r["config"]["name"]==c["name"]])==3]
    if len(complete)!=len(CONFIGS):
        print("INCOMPLETE base candidates; no selected best or ensemble",flush=True)
        return
    def ranking(c):
        selected=[r for r in rows if r["config"]["name"]==c["name"]]
        return (float(np.mean([r["pauc"] for r in selected])),
                -float(np.mean([r["gpu_ms_median"] or float("inf") for r in selected])))
    best=max(complete,key=ranking)
    write_json(EXP/"dev_base_selection.json",dict(best=best,criterion="mean standardized pAUC to 5% FPR; lower GPU median breaks ties"))
    for name,addition in (("c5_mask",dict(mask=True)),("c6_tiles",dict(tile=True))):
        for seed in (0,1,2):
            run(dict(best,name=name,**addition),seed,deadline)


if __name__=="__main__":
    main()
