# Qualitative figure — 18 December 2026

| Fact | Number | Source |
|---|---|---|
| Deterministic illustrative test images | 12 across 6 MVTec AD categories | selection.json |
| Combined figure | 12 rows x 4 columns, 300 dpi | verification.json |
| Separate panels | 48 | verification.json; panels/ |
| Scores reproduced against original seed-0 runs | 24, maximum absolute difference 0 | verification.json; panels.csv |
| Configuration | k=8, seed 0, 224-pixel model crop | README.md; make_figure.py |

APM: Made inspection scores, thresholds and failure verdicts visible in a deterministic qualitative review across six benchmark categories.

Pre-doc: Produced a source-checked qualitative comparison of established DINOv2 and PatchCore baselines with shared map rendering and deterministic sample selection.

SDE: Reused cached features and checked all 24 scores against saved predictions while generating a 48-panel research figure.

Do not say: representative accuracy estimate; newly trained model; real screw/glasses validation; improved performance from visualization; heatmap intensity is defect probability.

Interview questions:
1. Were successful examples selected? No; selection uses only defect-type counts and filename order. False negatives remain visible.
2. Why show a crop? The models inspect only the centre crop; full-frame overlays would falsely attribute coverage to unobserved pixels.
3. Are the colours directly comparable across methods? No; each method/category shares its own numeric range across its two images, because cosine and squared-L2 scores have different units.
