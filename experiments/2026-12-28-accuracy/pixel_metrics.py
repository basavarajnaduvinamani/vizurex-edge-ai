"""CPU localization metrics from saved frozen patch maps; never calls a model.

Evaluation is explicitly at256px shorter edge (the prepared runner's setting),
not native-resolution leaderboard reproduction. Counts lost tiny masks.
"""
import argparse, csv, hashlib, json, sys, time
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import label
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits
import run_phaseA as R

def metrics(predictions,masks,max_fpr=.3):
    if not predictions or len(predictions)!=len(masks):raise ValueError('Missing paired maps')
    scores=np.concatenate([np.asarray(x,np.float32).ravel() for x in predictions])
    y=np.concatenate([np.asarray(x,bool).ravel() for x in masks])
    weights=[];regions=0
    for mask in masks:
        components,n=label(mask,structure=np.ones((3,3),np.uint8));regions+=n
        counts=np.bincount(components.ravel());w=np.zeros(mask.shape,np.float64)
        if n:w[components>0]=1/counts[components[components>0]]
        weights.append(w.ravel())
    if not y.any() or y.all() or not regions:
        return dict(pixel_auroc=None,pixel_aupro=None,n_pixels=len(y),n_regions=regions,reason='Both pixel labels and positive regions required')
    order=np.argsort(scores,kind='stable')[::-1];ordered=scores[order]
    boundaries=np.r_[ordered[1:]!=ordered[:-1],True]
    fpr=np.cumsum((~y)[order],dtype=np.float64)[boundaries]/int((~y).sum())
    pro=np.cumsum(np.concatenate(weights)[order],dtype=np.float64)[boundaries]/regions
    fpr=np.r_[0.,fpr];pro=np.r_[0.,pro]
    keep=fpr<max_fpr
    x=np.r_[fpr[keep],max_fpr];v=np.r_[pro[keep],np.interp(max_fpr,fpr,pro)]
    return dict(pixel_auroc=float(roc_auc_score(y,scores)),pixel_aupro=float(np.trapezoid(v,x)/max_fpr),
                n_pixels=len(y),n_positive_pixels=int(y.sum()),n_regions=regions,fpr_limit=max_fpr)

def ground_truth(root,key,dataset,label_value):
    path=root/key
    rgb=R.read_rgb(path);h,w=rgb.shape[:2]
    if not label_value:return np.zeros((h,w),bool),(h,w)
    parts=Path(key).parts
    if dataset=='mvtec':m=root/parts[0]/'ground_truth'/parts[-2]/(Path(key).stem+'_mask.png')
    elif dataset=='mvtec_ad2':m=root/parts[0]/'test_public/ground_truth/bad'/(Path(key).stem+'_mask.png')
    elif dataset=='ksdd2':m=path.with_name(path.stem+'_GT.png')
    else:raise ValueError('Pixel analysis only specified for MVTec,AD2,KSDD2')
    if not m.is_file():raise FileNotFoundError(m)
    return R.read_mask(m,(h,w)),(h,w)

def run(directory,root):
    target=directory/'pixels.json'
    if target.exists():raise RuntimeError('Preserve existing pixel result')
    result=json.loads((directory/'result.json').read_text());assert result['complete']
    manifest=json.loads((directory/'manifest.json').read_text());dataset=manifest['dataset']
    side=manifest['pixels']['shorter_side'];fpr_limit=manifest['pixels']['fpr_limit']
    files=sorted((directory/'test').glob('*.npz'));assert len(files)==result['n_unique_images']
    seeds=[r['seed'] for r in result['rows']];masks=[];patches=[];shapes=[];lost=[]
    cv2.setNumThreads(2);threadpool_limits(2)
    for p in files:
        with np.load(p) as z:
            key=str(z['key']);value=int(z['label']);maps=z['maps'].copy()
        assert maps.shape[0]==len(seeds) and np.isfinite(maps).all()
        gt,shape=ground_truth(root,key,dataset,value)
        h,w=shape;scale=side/min(shape) if side else 1
        size=(max(1,round(w*scale)),max(1,round(h*scale)))
        small=cv2.resize(gt.astype(np.uint8),size,interpolation=cv2.INTER_NEAREST).astype(bool)
        if gt.any() and not small.any():lost.append(key)
        masks.append(small);patches.append(maps);shapes.append(shape)
    rows=[]
    for j,seed in enumerate(seeds):
        predictions=[]
        for maps,shape,mask in zip(patches,shapes,masks):
            full=R.dists2map(maps[j],shape)
            predictions.append(cv2.resize(full,(mask.shape[1],mask.shape[0]),interpolation=cv2.INTER_LINEAR))
        row=metrics(predictions,masks,fpr_limit);row['seed']=seed;rows.append(row)
        print('PIXELS',manifest['category'],seed,row['pixel_auroc'],row['pixel_aupro'],flush=True)
    output=dict(dataset=dataset,category=manifest['category'],freeze_sha256=manifest['freeze_sha256'],
        n_images=len(files),rows=rows,shorter_side=side,gaussian_sigma=4,connectivity=8,
        lost_positive_image_masks_at_evaluation_resolution=lost,
        scope='CPU analysis from saved frozen patch maps,not new inference; bilinear native upsample+sigma4 then256px-shorter-edge evaluation,GTnearest resize. Not native-resolution leaderboard scores.',
        confidence_interval=None,uncertainty='Pixel CIs NOT MEASURED; pixels spatially dependent. Do not infer CI from pixel count.',
        limits='Tiny masks that vanish under resize are listed; localization diagnostic only. No per-image map normalization.',
        command=' '.join(sys.argv),finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
        source_result_sha256=hashlib.sha256((directory/'result.json').read_bytes()).hexdigest())
    tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n');tmp.replace(target)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--data-root',type=Path,required=True);a=p.parse_args();run(a.directory,a.data_root)
