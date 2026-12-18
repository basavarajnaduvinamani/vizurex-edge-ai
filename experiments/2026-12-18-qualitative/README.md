# Qualitative inspection figure

Exact reproduction command from the development root:

```powershell
.\.venv-fewshot\Scripts\python.exe -B experiments/2026-12-18-qualitative/make_figure.py
```

Requires the original local MVTec AD dataset and the unchanged feature caches
from `artifacts/2026-12-18-aggregation/cache/full/`. No encoder rerun, weight
change or model training. This script refuses to overwrite existing outputs.

Setting: k=8, seed 0, 256 resize / 224 centre crop, original unmasked DINOv2
ViT-S/14 cosine/top-1% mean and PatchCore WRN-50-2 squared-L2/max. Saved reference
filenames, thresholds and per-image predictions are checked against the original
breadth run, not the aggregation counterfactual. Image scores are computed from
raw patch distances before any interpolation or smoothing.

For each requested category, count defective test images by defect type, sort
types by descending count then ascending type name to resolve ties, and choose
the lexicographically first filename in each of the first two types. Selection
never uses a prediction, score, mask appearance or verdict. Full selection and
original image/mask hashes are in selection.json.

Geometry: every panel shows the exact 224-pixel model crop, including the first
column labelled Original. This avoids falsely stretching a cropped model map
over unobserved full-frame pixels. Ground-truth outlines use the benchmark's
same transformed mask (>0.5). Maps use the inherited RescaleSegmentor: bilinear
upsampling to 224 with align_corners=False, then scipy Gaussian sigma=4. Each
method/category shares min/max across its two selected smoothed maps. The
inferno colour map and overlay opacity are identical across methods; numeric
scales differ between cosine and squared-L2 and are not probabilities. Scales
are stored in colour_scales.json and shown on the figure's colour bars.

Outputs: fig_qualitative.png (300 dpi, 3600 x 10650), panels/ (48 separate
300-dpi PNGs), panels.csv (full-precision original scores/thresholds/verdicts),
selection.json, colour_scales.json and verification.json. Failures remain visible;
these twelve deterministic images are not a representative accuracy sample.

## Dataset attribution and figure licence

Images and annotations: MVTec AD, Paul Bergmann, Michael Fauser, David Sattlegger
and Carsten Steger, *MVTec AD — A Comprehensive Real-World Dataset for
Unsupervised Anomaly Detection*, CVPR 2019.
Official dataset: https://www.mvtec.com/research-teaching/datasets/mvtec-ad

The figure and individual panels are adaptations of MVTec AD (cropping, mask
outlines and anomaly-map overlays), distributed under **CC BY-NC-SA 4.0**:
https://creativecommons.org/licenses/by-nc-sa/4.0/
This attribution/licence applies to these dataset-derived images; the repository
code licence is unchanged. No other raw dataset images are added.

Scoring follows established baselines: AnomalyDINO (Damm et al., WACV 2025)
and PatchCore (Roth et al., CVPR 2022); neither is a new method introduced here.
