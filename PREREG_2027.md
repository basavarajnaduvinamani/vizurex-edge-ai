# VisureX pre-registration: next two tests (written 28 Dec 2026, before any image is scored)

This file fixes, in advance, how the next two tests will be run and reported. It is committed to the repository before any image of either test is scored. Nothing below may change after the first image is scored; any change gets a new dated file and is reported as a deviation.

## Model under test (both tests)
- Model v2, frozen configuration `e3df2d1` (config sha256 `59106411e0db…`), unchanged: DINOv2 ViT-S/14, 448 px, k = 16 good references, rotation augmentation in 45° steps, automatic PCA foreground mask, cosine 1-NN, top-1% mean image score, FP32.
- Threshold rule unchanged: 96th percentile of held-out good training images, strict `>`.
- One run per test. No refit, no tuning, no seed fallback, no rerun.

## Test 1: MVTec AD 2 (public benchmark, blind to us)
- Scenes: the six scenes already downloaded (can, fruit_jelly, rice, sheet_metal, vial, wallplugs), plus fabric and walnuts if they become available before scoring. A scene that cannot be loaded is reported as "not scored", not dropped silently.
- References: the first 16 good training images of each scene in sorted file-name order (regular lighting only). Calibration: the next good training images, as in the frozen rule.
- Test images: the public test split with regular lighting. If the blind private split is used through the official server, it is submitted once.
- Reported, whatever the result: image AUROC per scene and macro, 95% stratified bootstrap CI (2,000 draws); catch and false-alarm counts at the frozen threshold with Clopper-Pearson bounds. Label: CONFIRM.
- No pass bar is set for this test: it measures how far the frozen model transfers to a harder, unseen benchmark.

## Test 2: January 2027 partner-part pilot (real parts)
- Parts: the first set of partner parts chosen with the plant's quality team. Each check (one property on one part, for example "thread damage on screw X") is qualified separately.
- Capture: the four-view bench (side 0°, 120°, 240° and head), V-jig, fixed lighting and camera, locked exposure.
- Data split by physical piece, never by photo: references and calibration come from good pieces that never appear in the test set.
- Ground truth: the plant's quality staff label each test piece (good, or defective with defect type) before VisureX scores it.
- Pass bar per check (the trust ladder's Assisting gate): at least 29 of 29 defective pieces caught AND 0 of 59 good pieces flagged, on physically different pieces, covering every agreed defect type. This shows catch rate ≥ 90% and false-alarm rate ≤ 5% with 95% confidence. One miss is allowed only with 46 defective pieces, one false alarm only with 93 good pieces.
- Stop rule: a check that fails stays in Shadowing; it may be re-tested only on new pieces, under a new dated file.
- Safety-critical checks never enter Assisting, whatever the result.
- Reported, whatever the result: per check, caught/defective and flagged/good with exact bounds, and the inspector's own calls on the same pieces.

## Owner
Basavaraj A Naduvinamani. Guide: Prof. Raghunathan Rengaswamy, WCTE, IIT Madras.
