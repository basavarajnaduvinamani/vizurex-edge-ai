# Source check and locked Phase A protocol

The requested performance gains are hypotheses, not measured results. No causal attribution of the old gap is established.

Sources checked 28 Dec 2026:
- Official AnomalyDINO: https://github.com/dammsi/AnomalyDINO commit dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0 (Apache-2.0).
- Official DINOv2: https://github.com/facebookresearch/dinov2 commit7764ea0f912e53c92e82eb78a2a1631e92725fc8.
- WACV paper: https://openaccess.thecvf.com/content/WACV2025/papers/Damm_AnomalyDINO_Boosting_Patch-Based_Few-Shot_Anomaly_Detection_with_DINOv2_WACV_2025_paper.pdf . Published VisA AnomalyDINO-S448 image AUROC92.6 at8 shots,93.8 at16 shots; targets only. Supplement Table10 reports image-score aggregation separately from smoothed maps: https://openaccess.thecvf.com/content/WACV2025/supplemental/Damm_AnomalyDINO_Boosting_Patch-Based_WACV_2025_supplemental.pdf .

Important source corrections:
- Official code resizes the SMALLER edge to448 bicubic, crops only right/bottom to a14 multiple; prior VisA code resized LONGER edge and black-padded448 square. These are different inputs.
- Official PCA is per-query-image, threshold10, central sign test and OpenCV dilation/closing on the flattened mask. The existing reference-fitted, zero-threshold PCA approximation is not the same.
- Official agnostic VisA masks all12 categories, rotates references by45-degree steps, does not mask reference patches by default. Texture exclusions concern MVTec, not a generic VisA object flag.
- Official score is mean of floor(1% of ALL patch positions), minimum1, with excluded positions set tozero. Our old ceil/foreground-count rule differs.
- Gaussian sigma4 is for upsampled anomaly maps. It does not enter the paper's default image-level top1% score; adding it to the image score would not reproduce that rule.

A1: official ViT-S/14 wrapper/weights, FP32,448 smalleredge,45degree8ref rotations,cosine1NN,no coreset,official query masking and floorTop1%. k8/16,seeds0/1/2. First sorted k references at slice seed*k:(seed+1)*k as authors; first48 training normals reserved for references. Calibration uses floor20% of remaining normals selected RNG0, disjoint from first48.96th percentile linear interpolation, strictgreater flags. Additional calibration is our extension, not a paper metric. Test is VisA official1cls only, explicitly tuning/development.

Cache all six conditions' per-image scores together after one feature extraction; bank nearest distances shared over six8-reference groups (exactunion minimum for16). GPU search parity against FAISS CPU on smoke data must pass before fullrun. First10queryimages serve as retained finite-value smoke; checkpoint each image. CUDA allocations/timings measured, no unsupported extrapolation. NumPy randomized PCA seeded0 perimage for reproducibility, disclosed rather than claiming the paper's unseeded RNG sequence is identical.

A2: ViT-B/14 FP16, blocks6+12 (indices5,11) normalized-average as official multilayer wrapper,448 smalleredge,rotationsteps45 and30, same k/seeds/calibration. Publish every attempted config and OOM. A3 only if A2 categoryAUROC<.95 for macaroni2,pcb1-4,capsules; compare672 or tiles as separately named variants. Final choice by VisA macro imageAUROC, tie smaller latency. Freeze config+SHA256 in a committed CONFIG.json BEFORE PhaseB. MVTec and KSDD2 test results are DEVELOPMENT. AD2 public data not yet downloaded/scored; private submission not authorized. No cloud training charges authorized; PhaseC blocked unless an available permitted cloud GPU is identified.

No test-set figures are claimed before complete results; no partner/pilot/glasses claims. No site changes in this task.

## Updated execution safeguards
The committed split20261228 keeps H out of this version selection, but H images were scored in the prior24-condition VisA smoke: H is not globally unseen confirmation. Actual resumed setup began28Dec06:40IST, not the proposed04:44 schedule. Two-process DataLoader startup stalled in Windows torch worker initialization; diagnostics saved and no cache/score rows were produced. Single-process DataLoader still batches forwards and progresses. A1 raw FP32 cache preserves the1e-5 gate; B raw FP16 blocks allow exact FLOAT recombination. Only about1.6GB RAM was free, so arrays use memory-mapped disk rather than assuming a multiGB RAM cache. Cached scoring timings are not uncached latency; the100-image original-path freeze measurement remains mandatory.

Setup GPU gate: all100 Candle T cached scores matched original (maxabs1.007860357116197e-6); independent official wrapper+FAISS check on10images maxabs9.211626919580773e-8. Gate bar1e-5. See results/gates/setup.json. Model rawbank element maxdiff9.231269359588623e-6 is not an image-score difference. Baseline10unit tests passed; two added cache regressions were delayed during concurrent imports and are not claimed passed.
A2 rotation0/45 and layerlast/mid+last share one extraction pass. Rotation30 reference extraction will be deferred until its global0.3pt gate passes: retaining every category rawcache would exceed available disk/RAM. This preserves the statistical gate and avoids wasted30-degree forwards if pruned. No score or threshold rule changed.

Follow-up: all12research tests passed in0.31s after normal preimport of torch/run_cached before pytest collection; no assertions changed. Earlier stalled collection traces retained under artifacts/t-acc-*.log. Official Vial/Wallplugs acquisitions complete; no inference on AD2 before freeze. Full8-category AD2 remains unavailable within the current local storage plan; two-category scope is explicitly partial.

A2 pre-declared rotation30 gate: compare the highest complete12-category3-seed macro AUROC among rotation45 variants against the highest among rotation0 variants (overlast/mid+last,k8/16). Run30-degree grid only if this difference>=.003; otherwise mark pruned. No H or other dataset participates.

A2b: strict35-minute wall-clock deadline enforced during extraction, bank assembly, selection and scoring. Coreset checkpoints save exact chosen indices and minimum-distance state every1000iterations and atdeadline; no truncated coreset is returned.13research tests passed including interrupted-vs-uninterrupted identical CPU selection. Incomplete arm cannot enter winner selection.
