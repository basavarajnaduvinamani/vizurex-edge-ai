"""Export the fixed exploratory screw encoder/bank and check saved-source parity."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
import onnx
import onnxruntime as ort
from PIL import Image
import timm
import torch
from torchvision import transforms

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'app/visurex_app/static/demo/mvtec_screw/model'
PACK=OUT.parent
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'src'))
from visurex_fewshot.backbones import DinoV2Backbone

def save(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def entry(path):
    result=dict(file=path.name,sha256=digest(path),bytes=path.stat().st_size)
    if path.stat().st_size>95_000_000:
        parts=[]
        with path.open('rb') as source:
            i=0
            while chunk:=source.read(50_000_000):
                part=path.with_name(path.name+f'.part{i}')
                part.write_bytes(chunk)
                parts.append(dict(file=part.name,sha256=digest(part),bytes=len(chunk)))
                i+=1
        result['parts']=parts
        # The full generated file remains local for verification, not staged.
    return result

TRANSFORM=transforms.Compose([transforms.Resize(512),transforms.CenterCrop(448),
    transforms.ToTensor(),transforms.Normalize((.485,.456,.406),(.229,.224,.225))])

def tensor(path):
    with Image.open(path) as image:return TRANSFORM(image.convert('RGB')).unsqueeze(0)

class Encoder(torch.nn.Module):
    def __init__(self,backbone):
        super().__init__();self.model=backbone.model;self.prefix=self.model.num_prefix_tokens
    def forward(self,images):
        return self.model.forward_features(images)[:,self.prefix:]

def score(tokens,bank):
    tokens=np.asarray(tokens,dtype=np.float32).reshape(-1,384)
    tokens=tokens/np.maximum(np.linalg.norm(tokens,axis=1,keepdims=True),1e-12)
    q=torch.from_numpy(tokens)
    best=torch.full((len(q),),float('inf'))
    with torch.inference_mode():
        qn=q.square().sum(1,keepdim=True)
        for begin in range(0,len(bank),2048):
            b=torch.from_numpy(np.asarray(bank[begin:begin+2048]))
            distances=qn+b.square().sum(1)-2*(q@b.T)
            best=torch.minimum(best,distances.min(1).values)
        patch=best.clamp_min(0)/2
        return float(torch.topk(patch,max(1,math.ceil(.01*len(patch)))).values.mean())

def main():
    torch.set_num_threads(4);torch.manual_seed(0)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    cal=json.loads((PACK/'calibration.json').read_text())
    refs=json.loads((PACK/'refs/refs.json').read_text())['references']
    assert [Path(r['source']).name for r in refs]==cal['references'] and len(refs)==16
    # Preserve the exact bank produced by the original GPU feature recipe.
    backbone=DinoV2Backbone(image_size=448,device=torch.device('cuda'))
    features=[]
    for name in cal['references']:
        features.append(backbone.embed(tensor(ROOT/'data/raw/mvtec_ad/screw/train/good'/name))[0])
        print('REFERENCE',name,flush=True)
    bank=np.concatenate(features).reshape(-1,384).astype('float32')
    bank=bank/np.maximum(np.linalg.norm(bank,axis=1,keepdims=True),1e-12)
    assert bank.shape==(16384,384)
    bank.astype('<f4').tofile(OUT/'bank.bin')
    wrapper=Encoder(backbone).cpu().eval()
    # Legacy exporter emits a self-contained opset17 graph, fixed batch1.
    encoder=OUT/'encoder.onnx'
    if not encoder.exists():
        with torch.inference_mode():
            torch.onnx.export(wrapper,torch.zeros(1,3,448,448),str(encoder),
                input_names=['images'],output_names=['patch_tokens'],opset_version=17,
                dynamo=False,external_data=False,do_constant_folding=True)
    print('ONNX_VALIDATE_START',flush=True)
    onnx.checker.check_model(str(encoder))
    print('ONNX_VALIDATE_DONE',flush=True)
    options=ort.SessionOptions();options.intra_op_num_threads=4;options.inter_op_num_threads=1
    print('ORT_SESSION_START',flush=True)
    session=ort.InferenceSession(str(encoder),sess_options=options,providers=['CPUExecutionProvider'])
    print('ORT_SESSION_DONE',flush=True)
    rows=[]
    for path in sorted(PACK.glob('*.json')):
        if path.name=='calibration.json':continue
        record=json.loads(path.read_text())
        if 'image_score' not in record:continue
        original=ROOT/record['file']
        print('PARITY_START',path.stem,flush=True)
        value=score(session.run(None,{'images':tensor(original).numpy()})[0],bank)
        served=PACK/(path.stem+'.webp')
        served_value=score(session.run(None,{'images':tensor(served).numpy()})[0],bank)
        row=dict(sample=path.stem,source=record['file'],recorded_score=record['image_score'],
                 onnx_score=value,abs_diff=abs(value-record['image_score']),
                 passed=abs(value-record['image_score'])<=.001,
                 served_webp_score=served_value,served_webp_abs_diff=abs(served_value-record['image_score']))
        rows.append(row);print(json.dumps(row),flush=True)
    assert len(rows)==6
    save(OUT/'bank.json',dict(encoder=entry(encoder),bank=entry(OUT/'bank.bin'),shape=list(bank.shape),
        patch_grid=[32,32],input='images',output='patch_tokens',input_shape=[1,3,448,448],
        metric='cosine',aggregation=dict(rule='mean_top_frac',frac=.01,rounding='ceil'),
        top_patches=11,threshold=cal['threshold'],threshold_display=round(cal['threshold'],4),
        preprocess=dict(resize=512,crop=448,mean=[.485,.456,.406],std=[.229,.224,.225],
                        interpolation='bilinear',antialias=True),
        references=cal['references'],seed=0,k=16,calibration_n=len(cal['calibration']),
        calibration_rank=cal['rank'],opset=17,precision='float32',normalized_bank=True,
        model='vit_small_patch14_dinov2.lvd142m',execution_commit=commit,
        legacy_recorded_pack_stamp='11058928 (historical browser-release identifier; not this encoder checksum)',
        source_command=subprocess.list2cmdline(sys.argv),created_at=datetime.now(timezone.utc).isoformat()))
    save(OUT/'parity.json',dict(rows=rows,all_pass=all(r['passed'] for r in rows),tolerance=.001,
        scope='ONNX Runtime CPU on original PNG files versus recorded GPU Python scores; not browser parity',
        served_diagnostic='Lossy WebP diagnostic uses Pillow/torchvision resize; browser Canvas can also differ.',
        versions=dict(torch=torch.__version__,timm=timm.__version__,onnx=onnx.__version__,onnxruntime=ort.__version__),
        execution_commit=commit,command=subprocess.list2cmdline(sys.argv)))
    (OUT/'README.md').write_text('Fixed exploratory DINOv2 ViT-S/14 448px,16 normal references,seed0. '
        'Cosine1NN,mean top ceil(1% of1024)=11 patches. Threshold is copied unchanged from normal-only calibration. '
        'Encoder SHA256 and bank layout are in bank.json. '
        'Parity is CPU ONNX on source PNGs, not browser/Canvas or factory validation. '
        'Lossy served-image diagnostics remain visible in parity.json. '
        'DINOv2 pretrained weights: Meta/DINOv2 via timm (Apache-2.0); method follows AnomalyDINO (Damm et al.,WACV2025). '
        'MVTec AD image-derived demo bank is research/non-commercial material; parent dataset licence CC BY-NC-SA4.0. '
        'No partner data or glasses results are included.\n',encoding='utf8')
    print('PARITY',all(r['passed'] for r in rows),flush=True)

if __name__=='__main__':main()
