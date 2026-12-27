"""Inventory official KSDD2 PNGs and annotations without loading pickled metadata."""
import argparse
import csv
from datetime import datetime,timezone
import hashlib
import json
import re
from pathlib import Path

from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument("--data",type=Path,required=True)
parser.add_argument("--archive",type=Path,required=True)
args=parser.parse_args()
rows=[]
counts={}
excluded=[]
for split in ("train","test"):
    for file in (args.data/split).glob("*.png"):
        if re.fullmatch(r"\d{5}(_GT)?",file.stem):
            continue
        original=file.with_name(file.name.replace(" (copy)",""))
        if not original.is_file() or file.read_bytes()!=original.read_bytes():
            raise ValueError(f"Unexplained noncanonical image: {file}")
        excluded.append(dict(file=f"{split}/{file.name}",duplicate_of=f"{split}/{original.name}",
                             sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
for split in ("train","test"):
    positives=0
    images=sorted(p for p in (args.data/split).glob("*.png") if re.fullmatch(r"\d{5}",p.stem))
    for file in images:
        mask=file.with_name(file.stem+"_GT.png")
        if not mask.is_file():raise FileNotFoundError(mask)
        with Image.open(file) as image:
            width,height=image.size
            image.verify()
        with Image.open(mask) as annotation:
            if annotation.size!=(width,height):raise ValueError(mask)
            defective=annotation.convert("L").getbbox() is not None
        positives+=int(defective)
        rows.append(dict(file=f"{split}/{file.name}",mask=f"{split}/{mask.name}",
                         defective=int(defective),width=width,height=height))
    counts[split]=dict(total=len(images),defective=positives,good=len(images)-positives)
digest=hashlib.sha256()
with args.archive.open("rb") as handle:
    for chunk in iter(lambda:handle.read(1024*1024),b""):
        digest.update(chunk)
out=Path(__file__).resolve().parent
with (out/"dataset_files.csv").open("w",newline="",encoding="utf8") as handle:
    writer=csv.DictWriter(handle,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
payload=dict(source="https://www.vicos.si/resources/kolektorsdd2/",
    download="https://data.vicos.si/datasets/KSDD/KolektorSDD2.zip",
    archive_bytes=args.archive.stat().st_size,sha256=digest.hexdigest(),
    counts=counts,total=len(rows),excluded_exact_duplicate_files=excluded,recorded_utc=datetime.now(timezone.utc).isoformat(),
    licence="CC BY-NC-SA 4.0",model_test_evaluation_started=False,
    task_count_discrepancy="The task's train=2085 is the number of good training images. The total training count includes 246 defective images.")
(out/"dataset_inventory.json").write_text(json.dumps(payload,indent=2)+"\n",encoding="utf8")
assert counts=={"train":{"total":2331,"defective":246,"good":2085},
               "test":{"total":1004,"defective":110,"good":894}},counts
assert len(rows)==3335
print(json.dumps(payload,indent=2))
