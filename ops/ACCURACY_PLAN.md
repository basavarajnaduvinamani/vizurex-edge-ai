# VisureX accuracy plan (Dec 28 2026, 3 expert agents merged)

## Main finding
Our pipeline scores below the published version of the same method. AnomalyDINO-S (DINOv2 ViT-S, 448 px, kNN, top-1% mean) reports MVTec 98.0 / VisA 92.6 at 8 shots and 98.3 / 93.8 at 16 shots (WACV 2025). We get 95.6 / 89.6. The gap of about 2.5-4 points comes from how we built it, not from the model choice.

## Ranked actions
1. **Match AnomalyDINO exactly** (4-8 h, training-free, same speed). Add a PCA foreground mask for objects (not textures), rotation-augmented references (30-45 degree steps), cosine nearest-neighbour distance and Gaussian smoothing (sigma 4). Expected: MVTec about 98, VisA about 93-94. The biggest gain should be on screw.
2. **ViT-B/14 at 448 px, plus multi-layer features** (6-10 h, training-free, fp16 fits in 4 GB). Expected: MVTec about 98.5-98.7, VisA about 95.
3. **Small defects:** 672 px or 2x2 tiles, only for screw, macaroni2 and PCB. Costs 2-4x latency.
4. **Re-set thresholds from normal images only** (95th to 97th percentile on normals the model has never seen), then report catch rate at no more than 5% false alarms.
5. **Only if screw or macaroni2 still miss:** train Dinomaly2 (published 8-shot: MVTec 98.7, VisA 97.4) on a cloud GPU and run it on the laptop. 2-4 days.

## Honesty protocol (test-design expert)
- MVTec test and the KSDD2 test normals have already been seen in sweeps. From now on they are development data, not proof.
- Tune everything on VisA, then freeze the config and its hash.
- Confirm on fresh data: **MVTec AD 2** (8 scenes, about 30 GB, free download). Its private test is scored by MVTec's server: a blind score.
- Proving 90% recall needs about 300 defects per claim (281 or more caught). The running KSDD2 bar (185/246) is a progress bar, not the product bar. Say so.
- Disclose: the 540-config sweep, the screw miss, and which data sets were already seen.

## Not independently checked yet
- Two newer arXiv numbers (2611.38044, 2607.23924).
- Screw gains from rotation (+5-15 points, recalled from memory, not checked against the papers).
- ViT-B latency on the GTX 1650.

## Proposed order
VisA (tune steps 1-2), then freeze, then pre-register, then run once on MVTec AD (development), KSDD2 and MVTec AD 2 (blind server).
