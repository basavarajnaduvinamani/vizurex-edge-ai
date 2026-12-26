# VisureX resume facts — screw probe

| Fact | Number | Source |
|---|---|---|
| Same-machine ViT-S/14 k=8 baseline reproduced the S2 results with identical reference filenames | Three seeds, 160 test images per seed | [Probe CSV](per_seed.csv), [S2 results](../../docs/sprint/S2_RESULTS/per_seed.csv) |
| Post-hoc operating points use the good test subset | 41 good and 119 defective images | [Probe report](PROBE_RESULTS.md), [Probe CSV](per_seed.csv) |

- APM: Defined how to compare defect recall and inspection latency at low false-alarm rates on one industrial benchmark category.
- Pre-doc: Reproduced a three-seed few-shot baseline and ran controlled resolution and rotation comparisons for screw inspection.
- SDE: Built a resumable benchmark that records the command, code revision, reference selection and device timing for each configuration.

Keep claims to the screw category and the stated hardware. Avoid claiming production accuracy, prospective false-alarm control, site-validation results, or a general ranking across part categories.

1. **How did you check parity?** Compared every ViT-S/14 k=8 rerun against the S2 reference filenames and image AUROC for the same seed.
2. **Why are the operating points post-hoc?** The good test images supplied the thresholds and the false-alarm measurements. An independent normal set would be needed to estimate prospective performance.
3. **What does the timing include?** The per-image path includes image decoding, preprocessing, feature extraction and nearest-neighbour search. The official implementation's timer ends before image-score aggregation, and its GPU run uses CPU FAISS.
