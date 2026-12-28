"""Create deterministic bottle demonstration assets from normal-only calibration."""
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from matplotlib import colormaps
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from visurex_fewshot import data
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN

OUT=ROOT/"app/visurex_app/static/demo/mvtec_bottle"
OUT.mkdir(parents=True,exist_ok=True)
torch.set_num_threads(4)
torch.manual_seed(0)
splits=data.load_splits(str(ROOT/"data/raw/mvtec_ad"),"bottle",512,448)
train=sorted((ROOT/"data/raw/mvtec_ad/bottle/train/good").glob("*.png"))
indices=data.select_shots(len(train),16,0)
references=[train[i] for i in indices]
calibration=[p for p in train if p not in references]
assert len(train)==209 and len(calibration)==193
model=DinoV2Backbone(image_size=448,device=torch.device("cuda"))
transform=splits["test"].transform_img

def embed(path):
    with Image.open(path) as image:
        tensor=transform(image.convert("RGB")).unsqueeze(0)
    return model.embed(tensor)[0]

detector=KShotPatchNN(DetectorConfig(metric="cosine",aggregation="mean_top",
                                  top_fraction=.01),device=torch.device("cuda"))
detector.fit(np.concatenate([embed(p) for p in references]),model.grid)
scores=np.array([detector.predict(embed(p))[0].item() for p in calibration])
rank=math.ceil((len(scores)+1)*.97)
tau=float(np.sort(scores)[rank-1])
test=ROOT/"data/raw/mvtec_ad/bottle/test"
chosen=[test/"good/000.png",test/"good/001.png"]
chosen += [test/name/"000.png" for name in
           ("broken_large","broken_small","contamination")]
assert all(p.is_file() for p in chosen)
release=json.loads((ROOT/"docs/platform/release_manifest.json").read_text())
sha=next(p["sha256"][:8] for p in release["files"] if p["path"]=="dinov2-vits14.onnx")
records=[]
for path in chosen:
    features=embed(path)
    distances=detector.patch_scores(features)
    score=float(detector.image_scores(distances,features)[0])
    # Put the map over precisely the image region that was centre-cropped for scoring.
    with Image.open(path) as image:
        image=image.convert("RGB")
        side=min(image.size)
        crop=int(round(side*448/512))
        left=(image.width-crop)//2
        top=(image.height-crop)//2
        small=Image.fromarray(distances.reshape(model.grid).astype(np.float32),"F")
        mapped=np.asarray(small.resize((crop,crop),Image.Resampling.BILINEAR))
        canvas=np.zeros((image.height,image.width),dtype=np.float32)
        canvas[top:top+crop,left:left+crop]=mapped
        active=canvas>tau
        normal=np.clip(canvas/max(tau,float(canvas.max()),1e-12),0,1)
        colors=(colormaps["inferno"](normal)[...,:3]*255).astype(np.float32)
        pixels=np.asarray(image).astype(np.float32)
        pixels[active]=.55*pixels[active]+.45*colors[active]
        overlay=Image.fromarray(np.uint8(np.clip(pixels,0,255)))
        scale=1200/max(image.size)
        size=(round(image.width*scale),round(image.height*scale))
        image=image.resize(size,Image.Resampling.LANCZOS)
        overlay=overlay.resize(size,Image.Resampling.LANCZOS)
        stem=path.parent.name+"_"+path.stem
        image.save(OUT/(stem+".jpg"),quality=85)
        overlay.save(OUT/(stem+"_overlay.png"))
    row=dict(file=path.relative_to(ROOT).as_posix(),defect_type=path.parent.name,
             image_score=score,threshold=tau,flagged=bool(score>tau),encoder_sha8=sha,
             backbone="dinov2_vits14",img_size=448,k=16,seed=0,
             date=datetime.now().astimezone().isoformat(),label="exploratory model",
             encoder_sha8_note="Release-manifest browser export identifier; scoring uses timm PyTorch weights.",
             original=stem+".jpg",overlay=stem+"_overlay.png")
    (OUT/(stem+".json")).write_text(json.dumps(row,indent=2)+"\n",encoding="utf-8")
    records.append(row)
    print(stem,score,tau,row["flagged"],flush=True)
(OUT/"README.md").write_text(
    "# Screw demonstration assets\n\nMVTec AD (Bergmann et al., CVPR 2019), CC BY-NC-SA 4.0, "
    "non-commercial demonstration. Exploratory model, thresholds from train-good calibration.\n\n"
    "References are selected from all 209 train-good files with seed 0; remaining 193 images calibrate "
    "the strict greater-than decision at the conformal 3% rank. The first two good files and specified "
    "000 defective files are selected without score filtering. Overlays align the centre-crop region "
    "to the original image and colour only patches above the calibrated image threshold. "
    "Unscored borders have no overlay. The encoder_sha8 field identifies the existing release export, "
    "not the timm PyTorch weights used to score these images.\n",encoding="utf-8")
(OUT/"calibration.json").write_text(json.dumps(dict(
    references=[p.name for p in references],calibration=[p.name for p in calibration],
    rank=rank,threshold=tau,alpha=.03,seed=0),indent=2)+"\n",encoding="utf-8")
