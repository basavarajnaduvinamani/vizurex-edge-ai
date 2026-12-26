# T-ASSETS — DONE

Asset branch assets/2026-12-27, generator bc1a46a, assets 32f6ee2. Merged into build/reviewer-v1 at 1dd82e6 and pushed.

Selected files are fixed by the task. One selected defect is flagged and three are missed. Both selected good files are unflagged. No score-based sample replacement.

| File | Type | Score | Threshold | Flagged |
|---|---|---:|---:|---|
| data/raw/mvtec_ad/screw/test/good/000.png | good | 0.14997798204421997 | 0.2156924307346344 | False |
| data/raw/mvtec_ad/screw/test/good/001.png | good | 0.15642274916172028 | 0.2156924307346344 | False |
| data/raw/mvtec_ad/screw/test/manipulated_front/000.png | manipulated_front | 0.17129845917224884 | 0.2156924307346344 | False |
| data/raw/mvtec_ad/screw/test/scratch_head/000.png | scratch_head | 0.21249175071716309 | 0.2156924307346344 | False |
| data/raw/mvtec_ad/screw/test/thread_side/000.png | thread_side | 0.17242811620235443 | 0.2156924307346344 | False |
| data/raw/mvtec_ad/screw/test/thread_top/000.png | thread_top | 0.2575720548629761 | 0.2156924307346344 | True |

The release-manifest encoder sha8 is included as requested, with a note distinguishing it from the timm PyTorch checkpoint actually used for scoring. This dataset task does not run the application acceptance suite.
