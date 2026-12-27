"""Export the saved reference list and existing demo images, without model inference."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'app/visurex_app/static/demo/mvtec_screw'
cal = json.loads((OUT / 'calibration.json').read_text())
refs = OUT / 'refs'
refs.mkdir(exist_ok=True)
records = []

def export(source, target, size):
    with Image.open(source) as image:
        image = image.convert('RGB')
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        image.save(target, 'WEBP', quality=80)
        return {'file': target.relative_to(OUT).as_posix(), 'bytes': target.stat().st_size,
                'width': image.width, 'height': image.height}

for i, name in enumerate(cal['references']):
    row = export(ROOT / 'data/raw/mvtec_ad/screw/train/good' / name,
                 refs / f'ref_{i:02}.webp', 480)
    assert row['bytes'] < 80000, row
    row['source'] = 'screw/train/good/' + name
    records.append(row)
(refs / 'refs.json').write_text(json.dumps({'seed': 0, 'k': 16, 'references': records}, indent=2) + '\n')
for source in sorted(OUT.glob('*')):
    if source.suffix in ('.jpg', '.png'):
        records.append(export(source, source.with_suffix('.webp'), 960))
print(json.dumps(records, indent=2))
