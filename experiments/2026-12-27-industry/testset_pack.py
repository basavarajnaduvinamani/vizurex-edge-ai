"""Fixed complete screw gallery plus first20+20 KSDD2 display cases."""
import argparse
import csv
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image
from matplotlib import colormaps
import torch
from torchvision import transforms
from ksdd2_pack import prepare,webp

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN
TRANSFORM=transforms.Compose([transforms.Resize(512),transforms.CenterCrop(448),transforms.ToTensor(),
    transforms.Normalize((.485,.456,.406),(.229,.224,.225))])

def run(args,part,model):
    breakdown=ROOT/'experiments/2026-12-27-breakdown'
    source=breakdown/('screw_exploratory_scores.csv' if part=='screw' else 'ksdd2_scores.csv')
    rows=list(csv.DictReader(source.open()))
    if part=='screw':
        rows=[r for r in rows if int(r['seed'])==0];assert len(rows)==160
        data=args.workspace/'data/raw/mvtec_ad/screw/test'
        bank=np.fromfile(ROOT/'app/visurex_app/static/demo/mvtec_screw/model/bank.bin',dtype='<f4').reshape(-1,384)
        folder=ROOT/'app/visurex_app/static/demo/mvtec_screw/testset'
    else:
        rows=sorted([r for r in rows if int(r['label'])],key=lambda r:r['image'])[:20]+sorted([r for r in rows if not int(r['label'])],key=lambda r:r['image'])[:20]
        assert len(rows)==40;data=args.ksdd_data;bank=np.load(args.ksdd_bank)
        folder=ROOT/'app/visurex_app/static/demo/ksdd2/testset'
    folder.mkdir(parents=True,exist_ok=True)
    detector=KShotPatchNN(DetectorConfig(metric='cosine',aggregation='mean_top'),device='cuda')
    detector._device_bank=torch.as_tensor(bank,device='cuda');detector.grid=(32,32);detector.memory_size=len(bank)
    permutation=np.random.default_rng(0).permutation(len(rows));output=[]
    for number,index in enumerate(permutation,1):
        row=rows[int(index)];path=data/row['image'];identifier=f't{number:03d}';tau=float(row['threshold']);expected=float(row['score'])
        with Image.open(path) as original:image=original.convert('RGB')
        if part=='screw':inp=TRANSFORM(image).unsqueeze(0);region=None
        else:inp,region=prepare(image)
        features=model.embed(inp)[0];patch=detector.patch_scores(features)
        score=float(detector.image_scores(patch)[0]);assert abs(score-expected)<=1e-5,(part,path,score,expected)
        small=Image.fromarray(patch.reshape(32,32).astype('float32'),'F')
        if part=='screw':
            crop=round(min(image.size)*448/512);left=(image.width-crop)//2;top=(image.height-crop)//2
            mapped=np.zeros((image.height,image.width),dtype='float32')
            mapped[top:top+crop,left:left+crop]=np.asarray(small.resize((crop,crop),Image.Resampling.BILINEAR))
        else:
            left,top,w,h=region
            square=np.asarray(small.resize((448,448),Image.Resampling.BILINEAR))
            mapped=np.asarray(Image.fromarray(square[top:top+h,left:left+w],'F').resize(image.size,Image.Resampling.BILINEAR))
        active=mapped>tau
        colors=(colormaps['inferno'](np.clip(mapped/max(tau,float(mapped.max())),0,1))[...,:3]*255).astype('float32')
        pixels=np.asarray(image).astype('float32');pixels[active]=.55*pixels[active]+.45*colors[active]
        original_spec=webp(image,folder/(identifier+'.webp'),480)
        overlay_spec=webp(Image.fromarray(np.clip(pixels,0,255).astype('uint8')),folder/(identifier+'_overlay.webp'),480)
        output.append(dict(id=identifier,file=row['image'],label=int(row['label']),true_label='defective' if int(row['label']) else 'good',
            defect_type=row['defect_type'],score=expected,image_score=expected,threshold=tau,flagged=expected>tau,
            image=identifier+'.webp',overlay=identifier+'_overlay.webp',seed=0 if part=='screw' else 1,
            recomputed_heatmap_score=score,score_abs_diff=abs(score-expected),
            original_spec=original_spec,overlay_spec=overlay_spec,provenance=row['provenance']))
        if number%10==0:print('DISPLAY',part,number,len(rows),flush=True)
    record=dict(seed=0,items=output,dataset='MVTec AD screw' if part=='screw' else 'KolektorSDD2',
        selection='All160 screw test images' if part=='screw' else 'First20 defective and first20 good filenames',
        ordering='NumPy default_rng(0) permutation',display='long-side480,q80 WebP; source scores are from original-resolution inputs',
        caveat='Replay gallery, not new independent validation; live browser resampling can differ.',
        created_at=datetime.now(timezone.utc).isoformat(),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        command=subprocess.list2cmdline(sys.argv))
    (folder/'testset.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    (folder/'README.md').write_text('CC BY-NC-SA4.0. '+record['dataset']+'. Source labels and all misses retained. '
        +record['selection']+'. '+record['ordering']+'. Each heatmap score checked against the fixed source score within0.00001. '
        'Display images are lossy480px WebP; parity on those browser pixels is not established by source-score parity.\n',encoding='utf8')
    print('DISPLAY_COMPLETE',part,len(output),max(r['score_abs_diff'] for r in output),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,required=True);parser.add_argument('--ksdd-data',type=Path,required=True);parser.add_argument('--ksdd-bank',type=Path,required=True)
    args=parser.parse_args();torch.set_num_threads(4);torch.manual_seed(0)
    model=DinoV2Backbone(image_size=448,device=torch.device('cuda'))
    for part in ('screw','ksdd2'):run(args,part,model)
