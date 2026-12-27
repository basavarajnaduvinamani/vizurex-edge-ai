# T-ACC Phase A runner (AnomalyDINO re-implementation)

`run_phaseA.py` is a standalone re-implementation of AnomalyDINO (WACV 2025),
github.com/dammsi/AnomalyDINO, **commit `dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0`**. It needs torch, torchvision,
opencv, scikit-learn and scipy. timm is needed only for `--weights timm`. faiss is not needed.
The runner tunes on VisA only, using the tune half T of `splits/visa_split.json`.

## Settings matched (source file in the AnomalyDINO repo)
| Setting | AnomalyDINO | here |
|---|---|---|
| Backbone | `torch.hub facebookresearch/dinov2`, last block, final norm (`backbones.py`) | same (`--weights hub`) |
| Preprocessing | cv2 read to RGB, resize **smaller edge** to 448 (bicubic, antialias), ImageNet norm, crop bottom/right to a multiple of 14 | same |
| References (k-shot) | sorted `train/good`, slice `[seed*k:(seed+1)*k]`, not masked | same. The VisA 1cls names are the basenames from the CSV |
| Rotation ("agnostic") | refs rotated 0,45,...,315 (cv2 `warpAffine`, reflect-101), all categories | `--rot 45` (default). `--rot 30` gives 12 angles, `--rot 0` none |
| Masking | PCA first component > 10 on the last-block test features; flipped if the centre crop (20% border) has <= 35% kept; 3x3 dilate + close on the flattened mask (row-only quirk kept) | same. VisA: all categories. MVTec: capsule, hazelnut, pill, screw, toothbrush. AD2: none |
| Distance | faiss L2 on L2-normalised vectors / 2 = 1 - cosine, 1-NN | torch matmul, 1 - max cosine (tested equal) |
| Image score | mean of the top 1% of the FULL patch grid (masked patches = 0), max if < 100 patches | same |
| Smoothing | Gaussian sigma 4 **only on the upsampled pixel map** (`dists2map`), not on the image score | same |
| Multi-layer | `--layer`: mean of the L2-normalised block features, masking from the last block | `--layers mid+last` = blocks 5 and 11 (0-based) |
| Published (repo README, 448) | VisA 92.5 +- 0.1 (k8), 93.8 +- 0.1 (k16). At 672: 93.8 / 94.8. MVTec 98.0 / 98.3 | target for A1 |

## Deviations (deliberate)
- **Threshold (A4, as in PROTOCOL.md):** the 96th percentile (linear) of scores on held-out TRAIN normals. A normal is flagged if its score is strictly greater. The held-out normals are floor(20%) of the normals after the first 48 sorted ones, drawn with `default_rng(0)`. The first 48 are reserved for references (k <= 16 x seeds 0-2).
- **Full-shot:** uses all train normals except the calibration ones, with a greedy coreset (PatchCore-style, random projection to 128 dims, `--coreset 0.1`). AnomalyDINO full-shot uses no coreset.
- **Pixel AUROC** is computed after downscaling the map and the mask to a shorter side of 256 (`--pixel-side 0` = full resolution, as in AnomalyDINO). This is a memory and time saving. AUPRO is not computed here; it is for Phase B.
- **PCA masking** uses `random_state=0` per image. AnomalyDINO leaves the randomized PCA unseeded. This matches PROTOCOL.md.
- **`--fp16`** casts the model to half precision. AnomalyDINO runs in fp32. Use fp32 for the A1 reproduction.
- **`--weights timm`** loads the same lvd142m weights from the Hugging Face hub. The position-embedding interpolation differs slightly from hub. Use it only if torch.hub is blocked, and label the result.
- **AUROC on a 50% half** of the test set is noisier than the published full-test number. Expect about +-1 point per category.

## Probable causes of our earlier gap (VisA 89.6 vs 92.5)
1. The earlier VisA smoke (`experiments/2026-12-27-visa/benchmark.py`) **letterboxed each image into a 448x448 black square**. VisA images are about 1.5:1, so the shorter side fell to about 300 px. AnomalyDINO instead resizes the shorter side to 448. That gives about 2x the patches, and none of them are black padding.
2. Neither rotation-augmented references nor PCA masking was used there. AnomalyDINO masks every VisA category.
3. Gaussian smoothing does not change the image score in AnomalyDINO. Adding it will not close the gap.

## Commands for Codex (Windows PowerShell; `<REPO>` is the repo root, `<VISA>` the extracted VisA)
The default `--data-root` is `<REPO>\artifacts\visa-download\extracted` (raw archive layout, `candle\Data\Images\...`). The 1cls-converted layout also works.
```powershell
cd <REPO>
python -m pytest experiments\2026-12-28-accuracy\tests -q          # 10 tests, no GPU needed
$R = "experiments\2026-12-28-accuracy\run_phaseA.py"
# A1: exact AnomalyDINO-S reproduction (fp32), tune half
python $R --backbone dinov2_vits14 --res 448 --k 8 16 --seeds 0 1 2 --layers last --mask auto --rot 45 --subset tune
python $R --summarize
# A2: ViT-B fp16, multi-layer, rotation steps
python $R --backbone dinov2_vitb14 --res 448 --k 8 16 --seeds 0 1 2 --layers mid+last --rot 45 --fp16
python $R --backbone dinov2_vitb14 --res 448 --k 8 16 --seeds 0 1 2 --layers mid+last --rot 30 --fp16
# A2b: full-shot + 10% coreset on the best A1/A2 backbone (rotation off: 8x memory otherwise)
python $R --backbone <best> --res 448 --k full --seeds 0 --layers <best> --rot 0 --coreset 0.1 --fp16
# A3 (only if A2 leaves them < 0.95)
python $R --backbone <best> --res 672 --k 8 16 --categories macaroni2 pcb1 pcb2 pcb3 pcb4 capsules --fp16
# Freeze, commit CONFIG.json + PREDICTIONS.md, THEN once:  ... --subset report
```
Outputs go to `results\phaseA.csv`: one row per (config, category, seed, subset). A run skips rows that are already done, so it is safe to resume. Per-image scores go to `results\scores\<config>\*.npz`, and every finished config is logged in `results\configs_tried.jsonl`. Do not hand-edit the CSV.
Phase B uses `--dataset mvtec|mvtec_ad2 --data-root <root> --subset all` with the frozen flags. AD2 takes its thresholds from `validation\good`.

## Expected runtime on the GTX 1650 (estimates, not measured)
- ViT-S 448: about 40-60 ms per image fp32. Each category/seed runs about 64 reference passes, 90-180 calibration passes and 150-200 test passes, so A1 (12 categories x 2 k x 3 seeds) takes about 45-75 min.
- ViT-B fp16: about 2-2.5x that.
- Full-shot: about 600 reference passes per category plus a 1-4 min coreset, about 1-1.5 h in total.
- If you hit out-of-memory with ViT-B `--rot 30` at k=16, the 295k x 768 bank needs `--fp16`.

## Files
- `splits/visa_1cls.csv`: the official spot-diff 1cls CSV (sha256 `04768fb4...`), copied from `assets/2026-12-27`.
- `splits/visa_split.json`: the deterministic tune/report split (seed 20261228, stratified by label). The runner regenerates it and asserts it is unchanged.
