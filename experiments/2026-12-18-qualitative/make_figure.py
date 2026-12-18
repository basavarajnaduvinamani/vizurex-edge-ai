"""Deterministic MVTec AD qualitative figure using the original k=8 rules."""
import csv, hashlib, json, math, os, sys, time
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR']=str(ROOT/'artifacts/2026-12-18-qualitative/matplotlib')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
sys.path.insert(0,str(ROOT/'src'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import numpy as np
from PIL import Image
from scipy import ndimage
import torch
from torchvision import transforms
from visurex_fewshot import data, detector

CATEGORIES=['screw','metal_nut','grid','capsule','transistor','carpet']
METHODS=['dinov2_vits14','patchcore_wrn50']
CACHE=ROOT/'artifacts/2026-12-18-aggregation/cache/full'

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def new_json(path,obj):
    with path.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2)

def draw(ax,rgb,kind,mask=None,heat=None,norm=None,score=None,tau=None):
    ax.imshow(rgb,interpolation='nearest');ax.set_xticks([]);ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)
    if kind=='ground_truth':
        edge=mask & ~ndimage.binary_erosion(mask)
        edge=ndimage.binary_dilation(edge,iterations=1)
        layer=np.zeros((*mask.shape,4),dtype=np.float32);layer[edge]=[1,.08,.6,1]
        ax.imshow(layer,interpolation='nearest')
    if heat is not None:
        ax.imshow(heat,cmap='inferno',norm=norm,alpha=.65,interpolation='nearest')
        verdict='Defect' if score>=tau else 'OK'
        ax.set_xlabel(f'score {score:.6f}   tau {tau:.6f}\n{verdict}',fontsize=8,labelpad=4)
    ax.set_xlim(-.5,223.5);ax.set_ylim(223.5,-.5)

def main():
    started=time.perf_counter();torch.set_num_threads(4)
    if (OUT/'fig_qualitative.png').exists() or (OUT/'panels.csv').exists():raise RuntimeError('Refusing to overwrite existing figure/results')
    panel_dir=OUT/'panels'
    panel_dir.mkdir(exist_ok=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'figure.facecolor':'white','savefig.facecolor':'white'})
    items=[];selection=[];scales=[];provenance={}
    crop=transforms.Compose([transforms.Resize(256),transforms.CenterCrop(224)])
    for category in CATEGORIES:
        splits=data.load_splits(str(ROOT/'data/raw/mvtec_ad'),category,256,224);dataset=splits['test']
        counts=Counter(row[1] for row in dataset.data_to_iterate if row[1]!='good')
        ranked=sorted(counts,key=lambda name:(-counts[name],name))[:2]
        assert len(ranked)==2
        chosen=[]
        for defect in ranked:
            candidates=[i for i,row in enumerate(dataset.data_to_iterate) if row[1]==defect]
            index=min(candidates,key=lambda i:Path(dataset.data_to_iterate[i][2]).name)
            entry=dataset.data_to_iterate[index];path=Path(entry[2]);gt=Path(entry[3])
            sample=dataset[index];rgb=np.asarray(crop(Image.open(path).convert('RGB')));mask=sample['mask'][0].numpy()>.5
            record=dict(category=category,filename=path.relative_to(ROOT/'data/raw/mvtec_ad'/category/'test').as_posix(),defect_type=defect,
                test_index=index,rgb=rgb,mask=mask,maps={},scores={},taus={})
            selected=dict(category=category,defect_type=defect,defect_type_count=counts[defect],
                test_index=index,filename=record['filename'],image=str(path.relative_to(ROOT)),mask=str(gt.relative_to(ROOT)),
                image_sha256=sha(path),mask_sha256=sha(gt),original_size=list(Image.open(path).size),display_size=[224,224],
                positive_gt_pixels_in_model_crop=int(mask.sum()))
            selection.append(selected);chosen.append(record)
        for method in METHODS:
            source=ROOT/'artifacts/sprint-2026-11-01/breadth'/category/'results.json'
            payload=json.loads(source.read_text());old=next(r for r in payload['runs'] if r['method']==method and str(r['k'])=='8' and r['seed']==0)
            cache=CACHE/category/method
            reference=json.loads((cache/'reference_union.json').read_text());testmeta=json.loads((cache/'test.json').read_text())
            assert testmeta['indices']==list(range(len(dataset)))
            pool=[Path(row[2]).name for row in splits['train'].data_to_iterate]
            selected_indices=data.select_shots(len(pool),'8',0).tolist()
            assert [pool[i] for i in selected_indices]==old['references']
            bank=np.load(cache/'reference_union.npy',mmap_mode='r');features=np.load(cache/'test.npy',mmap_mode='r')
            indices=[reference['indices'].index(i) for i in selected_indices]
            model=detector.KShotPatchNN(detector.DetectorConfig(**old['detector']),seed=0,num_workers=4)
            model.fit(np.asarray(bank[indices]),tuple(reference['grid']))
            predictions=source.parent/old['predictions_path'];calibration=source.parent/old['calibration_path']
            assert sha(predictions)==old['predictions_sha256'] and sha(calibration)==old['calibration_sha256']
            with predictions.open(newline='') as f:saved=list(csv.DictReader(f))
            for item in chosen:
                i=item['test_index'];assert saved[i]['image']==item['filename']
                patch=model.patch_scores(features[i:i+1]);score=float(model.image_scores(patch)[0]);tau=float(old['threshold'])
                assert score==float(saved[i]['score'])
                assert int(score>=tau)==int(saved[i]['predicted'])
                heat=model.anomaly_maps(patch,(224,224))[0]
                assert np.isfinite(heat).all()
                item['maps'][method]=heat;item['scores'][method]=score;item['taus'][method]=tau
            low=min(float(item['maps'][method].min()) for item in chosen)
            high=max(float(item['maps'][method].max()) for item in chosen)
            assert high>low
            for item in chosen:item.setdefault('norms',{})[method]=Normalize(low,high)
            scales.append(dict(category=category,method=method,vmin=low,vmax=high,scope='Both selected smoothed maps together; not per-image normalization'))
            for p in [source,predictions,calibration]:provenance[str(p.relative_to(ROOT))]=sha(p)
        items.extend(chosen)
        print('COMPLETE',category,[(i['filename'],i['scores']) for i in chosen],flush=True)
    figure,axes=plt.subplots(12,4,figsize=(12,35.5),dpi=300)
    figure.subplots_adjust(left=.075,right=.95,bottom=.035,top=.965,wspace=.08,hspace=.51)
    titles=['Original (224-pixel model crop)','Ground-truth outline','DINOv2 anomaly map','PatchCore anomaly map']
    for col,title in enumerate(titles):axes[0,col].set_title(title,fontsize=10,pad=10)
    rows=[]
    for row,item in enumerate(items):
        category=item['category'];file=item['filename'];rgb=item['rgb'];mask=item['mask']
        axes[row,0].set_ylabel(category+'\n'+file,fontsize=8,labelpad=7)
        for col,kind in enumerate(['original','ground_truth',*METHODS]):
            heat=item['maps'].get(kind);norm=item['norms'].get(kind)
            kwargs={} if heat is None else dict(heat=heat,norm=norm,score=item['scores'][kind],tau=item['taus'][kind])
            draw(axes[row,col],rgb,kind,mask=mask,**kwargs)
            if heat is not None:
                bar=figure.colorbar(ScalarMappable(norm=norm,cmap='inferno'),ax=axes[row,col],fraction=.035,pad=.015)
                bar.ax.tick_params(labelsize=6);bar.set_ticks([norm.vmin,norm.vmax]);bar.ax.set_yticklabels([f'{norm.vmin:.3g}',f'{norm.vmax:.3g}'])
            panel,ax=plt.subplots(figsize=(3,3.45),dpi=300)
            panel.subplots_adjust(left=.03,right=.90,bottom=.17,top=.92)
            draw(ax,rgb,kind,mask=mask,**kwargs)
            ax.set_title(f'{category} / {file}\n{titles[col]}',fontsize=8)
            if heat is not None:panel.colorbar(ScalarMappable(norm=norm,cmap='inferno'),ax=ax,fraction=.045,pad=.02).ax.tick_params(labelsize=6)
            panel.savefig(panel_dir/f"{row+1:02d}_{category}_{Path(file).parent.name}_{Path(file).stem}_{kind}.png",dpi=300)
            plt.close(panel)
        rows.append(dict(category=category,filename=file,defect_type=item['defect_type'],
            dinov2_score=item['scores'][METHODS[0]],dinov2_tau=item['taus'][METHODS[0]],
            patchcore_score=item['scores'][METHODS[1]],patchcore_tau=item['taus'][METHODS[1]],
            dinov2_verdict='Defect' if item['scores'][METHODS[0]]>=item['taus'][METHODS[0]] else 'OK',
            patchcore_verdict='Defect' if item['scores'][METHODS[1]]>=item['taus'][METHODS[1]] else 'OK'))
    figure.suptitle('Qualitative inspection results at k = 8, seed 0',fontsize=14,y=.987)
    figure.text(.075,.014,'MVTec AD / Bergmann et al. (CC BY-NC-SA 4.0). Model crops: resize 256, centre crop 224.\n'
        'Bilinear map upsampling; Gaussian sigma = 4. Each method/category shares one scale across its two selected maps.\n'
        'Selection: two largest defect types; filename-order first image; alphabetical tie-break. Predictions are not selection criteria.\n'
        'DINOv2: cosine, top-1% mean (AnomalyDINO-style). PatchCore: squared L2, max. Tau: saved normal-calibration p99.',fontsize=8)
    figure.savefig(OUT/'fig_qualitative.png',dpi=300);plt.close(figure)
    with (OUT/'panels.csv').open('x',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    new_json(OUT/'selection.json',selection);new_json(OUT/'colour_scales.json',scales)
    assert all(sha(ROOT/p)==h for p,h in provenance.items())
    pngs=list(panel_dir.glob('*.png'));assert len(pngs)==48
    with Image.open(OUT/'fig_qualitative.png') as image:
        assert image.size==(3600,10650) and all(abs(v-300)<.1 for v in image.info['dpi'])
        image.verify()
    for path in pngs:
        with Image.open(path) as image:image.verify()
    new_json(OUT/'verification.json',dict(passed=True,rows=12,columns=4,separate_panels=48,score_checks=24,max_score_difference=0,
        original_sources_unchanged=True,source_hashes=provenance,figure_dimensions=[3600,10650],dpi=300,
        display_scope='All panels are exact 224-pixel model crops, not stretched full-frame originals',seconds=time.perf_counter()-started))
    # Small contact-sheet preview for visual review; not part of the dissertation outputs.
    preview=ROOT/'artifacts/2026-12-18-qualitative/review.png';preview.parent.mkdir(parents=True,exist_ok=True)
    with Image.open(OUT/'fig_qualitative.png') as image:
        image.resize((1200,3550),Image.Resampling.LANCZOS).save(preview)
    print((OUT/'panels.csv').read_text(),flush=True)

if __name__=='__main__':main()
