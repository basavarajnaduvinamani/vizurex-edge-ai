"""First-by-filename examples from each outcome of the saved KSDD2 full seed1 run."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image
from matplotlib import colormaps
import torch
from torchvision.transforms import functional as TF

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN

def dump(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')

def webp(image,path,side=None):
    cache=ROOT/'artifacts/ksdd2-display-png';cache.mkdir(parents=True,exist_ok=True)
    source=cache/(path.stem+'.png');image.save(source,'PNG')
    system_python=Path(sys.base_prefix)/'python.exe'
    command=[str(system_python),'-B',str(Path(__file__).with_name('encode_webp.py')),str(source),str(path)]
    if side is not None:command.append(str(side))
    text=subprocess.check_output(command,text=True,timeout=60)
    return json.loads(text)

def prepare(image):
    scale=448/max(image.size);w,h=[max(1,round(x*scale)) for x in image.size]
    small=image.resize((w,h),Image.Resampling.BILINEAR)
    canvas=Image.new('RGB',(448,448),(0,0,0));left,top=(448-w)//2,(448-h)//2
    canvas.paste(small,(left,top))
    inp=TF.normalize(TF.to_tensor(canvas),(.485,.456,.406),(.229,.224,.225)).unsqueeze(0)
    return inp,(left,top,w,h)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--eval',type=Path,required=True);parser.add_argument('--data',type=Path,required=True);parser.add_argument('--bank',type=Path,required=True)
    args=parser.parse_args();torch.set_num_threads(4);torch.manual_seed(1)
    print('KSDD_PACK_START',flush=True)
    split=json.loads((args.eval/'split.json').read_text());result=json.loads((args.eval/'rows/kfull_seed1.json').read_text())
    saved=np.load(args.eval/'scores/kfull_seed1.npz');scores=saved['scores'][417:];labels=saved['labels'];tau=result['threshold']
    groups={'caught':[],'missed':[],'false_alarm':[],'correct_pass':[]}
    for i,row in enumerate(split['test']):
        key=('caught' if scores[i]>tau else 'missed') if labels[i] else ('false_alarm' if scores[i]>tau else 'correct_pass')
        groups[key].append(i)
    chosen=[(group,i) for group,indices in groups.items() for i in sorted(indices,key=lambda j:split['test'][j]['file'])[:2]]
    assert len(chosen)==8
    out=ROOT/'app/visurex_app/static/demo/ksdd2';out.mkdir(exist_ok=True)
    dump(out/'selection.json',dict(rule='First two filenames within each saved outcome group, never by score',
         source='exp/2026-12-27-ksdd2:experiments/2026-12-27-ksdd2/scores/kfull_seed1.npz',
         selected=[dict(group=g,file=split['test'][i]['file'],score=float(scores[i])) for g,i in chosen]))
    model=DinoV2Backbone(image_size=448,device=torch.device('cuda'))
    detector=KShotPatchNN(DetectorConfig(metric='cosine',aggregation='mean_top'),seed=1,device='cuda')
    bank=np.load(args.bank);assert bank.shape==(170803,384)
    detector._device_bank=torch.as_tensor(bank,device='cuda');detector.memory_size=len(bank);detector.grid=(32,32)
    encoder=ROOT/'app/visurex_app/static/demo/mvtec_screw/model/encoder.onnx'
    sha=hashlib.sha256(encoder.read_bytes()).hexdigest()[:8] if encoder.exists() else 'NOT_FOUND'
    rows=[]
    for group,i in chosen:
        source=args.data/split['test'][i]['file']
        with Image.open(source) as original:image=original.convert('RGB')
        inp,(left,top,w,h)=prepare(image);features=model.embed(inp)[0]
        patch=detector.patch_scores(features);score=float(detector.image_scores(patch)[0])
        assert abs(score-float(scores[i]))<=1e-5,(source,score,scores[i])
        small=Image.fromarray(patch.reshape(32,32).astype('float32'),'F').resize((448,448),Image.Resampling.BILINEAR)
        raw=np.asarray(small)[top:top+h,left:left+w]
        mapped=np.asarray(Image.fromarray(raw,'F').resize(image.size,Image.Resampling.BILINEAR))
        active=mapped>tau;colors=(colormaps['inferno'](np.clip(mapped/max(tau,float(mapped.max())),0,1))[...,:3]*255).astype('float32')
        pixels=np.asarray(image).astype('float32');pixels[active]=.55*pixels[active]+.45*colors[active]
        overlay=Image.fromarray(np.clip(pixels,0,255).astype('uint8'))
        stem=group+'_'+source.stem
        original_spec=webp(image,out/(stem+'.webp'));overlay_spec=webp(overlay,out/(stem+'_overlay.webp'))
        row=dict(file=split['test'][i]['file'],dataset='KolektorSDD2',defect_type='defect' if labels[i] else 'good',
            outcome=group,image_score=float(scores[i]),recomputed_score=score,threshold=tau,flagged=bool(scores[i]>tau),
            encoder_sha8=sha,backbone='dinov2_vits14',img_size=448,k='full',reference_images=1668,coreset_fraction=.1,seed=1,
            date=datetime.now(timezone.utc).isoformat(),label='real production images (KolektorSDD2), non-commercial licence; not our partner\'s parts',
            original=stem+'.webp',overlay=stem+'_overlay.webp',original_spec=original_spec,overlay_spec=overlay_spec,
            preprocessing='long-side448 aspect preserving, centre-pad black to448 square',
            score_source='experiments/2026-12-27-ksdd2/rows/kfull_seed1.json',
            source_commit='be236a3',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        dump(out/(stem+'.json'),row);rows.append(row);print(stem,score,float(scores[i]),flush=True)
    dump(out/'calibration.json',dict(references=[r['file'] for r in split['pool']],calibration=[r['file'] for r in split['calibration']],
         threshold=tau,rank=406,alpha=.03,seed=1,split_seed=0,coreset_seed=1))
    (out/'README.md').write_text('KolektorSDD2 (Bozic et al.,2021), CC BY-NC-SA4.0. Source: https://www.vicos.si/resources/kolektorsdd2/ . '
         'Real production images, not our partner\'s parts. Eight examples deliberately cover outcomes; they are not an unbiased accuracy sample. '
         'Each group uses its first two official test filenames in the saved full-pool seed1 run. Scores and threshold are preserved. '
         'Heatmaps reconstruct the same frozen detector and are checked against saved scores. Encoder is DINOv2 ViT-S14 at448;10% coreset from1668 normal references. '
         'Image overlays are qualitative patch distances, not calibrated defect segmentation.\n',encoding='utf8')
    dump(out/'pack_validation.json',dict(images=8,all_scores_within_1e5=True,max_abs_diff=max(abs(r['recomputed_score']-r['image_score']) for r in rows),
        all_webps_under120KB=all(max(r['original_spec']['bytes'],r['overlay_spec']['bytes'])<=120000 for r in rows),
        command=subprocess.list2cmdline(sys.argv),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))

if __name__=='__main__':main()
