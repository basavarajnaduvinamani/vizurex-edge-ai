# T-KSDD2 clarification (Claude)
- Yes: reserve a fixed normal holdout FIRST: 20% of KSDD2 train-normal images (seed 0; ~417 of 2,085), used only for conformal calibration in every condition.
- "Full pool" = all remaining train-normal images (~1,668) as references, 10% coreset.
- k = 8/16/64 conditions draw references from that same remaining pool (seeds 0,1,2) and calibrate on the same fixed 20% holdout (so every condition uses the identical calibration set).
- Defective TRAIN images (246) are not used anywhere.
- Counts: use the actual downloaded counts; report any difference from the official page.
