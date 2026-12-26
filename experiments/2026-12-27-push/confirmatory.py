"""Fixed train-good calibrated screw evaluation with checkpointed predictions."""
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from scipy.stats import beta
from sklearn.metrics import roc_auc_score
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from visurex_fewshot import data
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN
sys.path.insert(0,str(ROOT/"artifacts/anomalydino-probe"))
from src.utils import augment_image
from PIL import Image

OUT=Path(__file__).resolve().parent
CACHE=ROOT/"artifacts/2026-12-27-push"
CACHE.mkdir(exist_ok=True,parents=True)
DEVICE=torch.device("cuda")
torch.set_num_threads(4)
torch.manual_seed(0)
sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
command=subprocess.list2cmdline(sys.argv)
train=sorted((ROOT/"data/raw/mvtec_ad/screw/train/good").glob("*.png"))
test=sorted((ROOT/"data/raw/mvtec_ad/screw/test").glob("*/*.png"))
assert len(train)==320
labels=np.array([p.parent.name!="good" for p in test])
assert len(test)==160 and labels.sum()==119
digest=hashlib.sha256()
for p in train+test:
    digest.update(p.relative_to(ROOT/"data/raw/mvtec_ad").as_posix().encode())
    digest.update(hashlib.sha256(p.read_bytes()).digest())
dataset_hash=digest.hexdigest()
rows=[]
for size,rotation,ks in [(448,True,(8,16)),(224,False,(8,))]:
    transform=data.load_splits(str(ROOT/"data/raw/mvtec_ad"),"screw",512 if size==448 else 256,size)["train"].transform_img
    model=DinoV2Backbone(image_size=size,device=DEVICE)
    def features(paths,rotated=False):
        all_features=[]
        for p in paths:
            with Image.open(p) as source:
                image=source.convert("RGB")
            views=[Image.fromarray(x) for x in augment_image(np.asarray(image))] if rotated else [image]
            all_features.append(np.concatenate([model.embed(transform(v).unsqueeze(0))[0] for v in views]))
        return all_features
    ordinary_path=CACHE/f"confirm-train-{size}.npy"
    test_path=CACHE/f"confirm-test-{size}.npy"
    if not ordinary_path.exists():
        np.save(ordinary_path,np.concatenate(features(train)))
    if not test_path.exists():
        np.save(test_path,np.concatenate(features(test)))
    normal=np.load(ordinary_path,mmap_mode="r")
    test_features=np.load(test_path,mmap_mode="r")
    rotated_cache={}
    for k in ks:
        for seed in range(3):
            checkpoint=CACHE/f"confirm-{size}-{k}-{seed}.json"
            if checkpoint.exists():
                rows.append(json.loads(checkpoint.read_text()))
                continue
            indices=data.select_shots(len(train),k,seed)
            refs=[train[i] for i in indices]
            for i in indices:
                if i not in rotated_cache:
                    rotated_cache[i]=features([train[i]],rotation)[0] if rotation else normal[i:i+1]
            detector=KShotPatchNN(DetectorConfig(metric="cosine",aggregation="mean_top",top_fraction=.01),device=DEVICE)
            detector.fit(np.concatenate([rotated_cache[i] for i in indices]),model.grid)
            remaining=[i for i in range(len(train)) if i not in indices]
            calibration=np.array([detector.predict(normal[i:i+1])[0].item() for i in remaining])
            scores=np.array([detector.predict(test_features[i:i+1])[0].item() for i in range(len(test))])
            rng=np.random.default_rng(20261227)
            aucs=[]
            for _ in range(1000):
                good=rng.choice(scores[~labels],41)
                bad=rng.choice(scores[labels],119)
                aucs.append(roc_auc_score(np.r_[np.zeros(41),np.ones(119)],np.r_[good,bad]))
            row=dict(size=size,rotation=rotation,k=k,seed=seed,auroc=roc_auc_score(labels,scores),
                     auc_ci=np.quantile(aucs,[.025,.975]).tolist(),execution_commit=sha,
                     command=command,dataset_sha256=dataset_hash,references=[p.name for p in refs])
            for alpha,key in ((.03,"3"),(.01,"1")):
                rank=math.ceil((len(calibration)+1)*(1-alpha))
                tau=float(np.sort(calibration)[rank-1])
                caught=int((scores[labels]>tau).sum())
                fa=int((scores[~labels]>tau).sum())
                recall=caught/119
                lower=float(beta.ppf(.05,caught,120-caught)) if caught else 0.
                upper=float(beta.ppf(.95,fa+1,41-fa)) if fa<41 else 1.
                row[key]=dict(rank=rank,tau=tau,caught=caught,recall=recall,recall_lb95=lower,
                              false_alarms=fa,false_alarm_rate=fa/41,fa_ub95=upper,
                              passed=recall>=.9 and lower>=.8 and fa<=2)
            np.savez_compressed(CACHE/f"confirm-{size}-{k}-{seed}-scores.npz",
                                calibration=calibration,test=scores,labels=labels)
            checkpoint.write_text(json.dumps(row,indent=2)+"\n")
            rows.append(row)
            print("CHECKPOINT",size,k,seed,row["3"],flush=True)
    del model
    torch.cuda.empty_cache()

with (OUT/"confirmatory.csv").open("w",newline="",encoding="utf-8") as f:
    names=["size","rotation","k","seed","auroc","auc_ci","execution_commit","command","dataset_sha256",
           "references","rank","tau","caught","recall","recall_lb95","false_alarms","false_alarm_rate","fa_ub95","passed","stretch_tau","stretch_recall"]
    writer=csv.DictWriter(f,fieldnames=names)
    writer.writeheader()
    for r in rows:
        flat={key:json.dumps(r[key]) if isinstance(r[key],list) else r[key] for key in names if key in r}
        flat.update(r["3"])
        flat.update(stretch_tau=r["1"]["tau"],stretch_recall=r["1"]["recall"])
        writer.writerow(flat)
primary=[r for r in rows if r["size"]==448 and r["k"]==8]
passed=sum(r["3"]["passed"] for r in primary)>=2
lines=["# Fixed train-good calibrated screw evaluation","",
"Registration bf4c170e710c612a015c5bbd699783e401987e2d was committed before the probe result commit 9fcfcff. "
"Caveat: the same public test set was used by the exploratory probe and earlier S2 runs. "
"The task owner requested pre-registered reporting with this caveat. Results are conditional on this benchmark.",
"",f"Primary criterion: {'PASS' if passed else 'MISS'} ({sum(r['3']['passed'] for r in primary)}/3 seeds pass; at least 2 required).",
"","| Size | Rotation | k | Seed | AUROC | Caught /119 | Recall LB95 | FA /41 | FA UB95 | Rule |",
"|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    p=r["3"]
    lines.append(f'| {r["size"]} | {r["rotation"]} | {r["k"]} | {r["seed"]} | {r["auroc"]:.6f} | {p["caught"]} | {p["recall_lb95"]:.6f} | {p["false_alarms"]} | {p["fa_ub95"]:.6f} | {"PASS" if p["passed"] else "MISS"} |')
lines += ["","Thresholds use all 320 minus k train-good images, with disjoint references drawn by the existing seeded sampler. "
"Conformal ranks use ceil((n+1)(1-alpha)), with strict greater-than decisions. "
"The CSV includes bootstrap AUROC intervals (1000 stratified draws, seed 20261227), exact one-sided "
"Clopper-Pearson bounds, dataset hash, commands, execution commits, and descriptive 1% alpha recall. "
"No prospective <=5% false-alarm claim can be established from only 41 good test images.",
"",f"Command: python -B {command}",f"Execution commit: {sha}",
"Official eight-angle augmentation from AnomalyDINO dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0. "
"The 448 inputs resize to 512 then centre crop. The comparator uses resize 256 then crop 224. "
"These follow the existing probe transforms."]
(OUT/"CONFIRMATORY.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
