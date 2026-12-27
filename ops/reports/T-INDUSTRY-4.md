# T-INDUSTRY-4 - DONE

Assets c84a971.480 reconstructed old exploratory448,k16 rows (3seeds),480 original published224,k8 rows (3seeds),1004 original KSDD2 full-seed1 rows. Per-type recall has30rows with per-seed exact95% binomial intervals.

Important provenance distinction: the original exploratory probe saved aggregates, not all per-image scores. The exact old recipe was reconstructed from the existing ordinary448 feature caches after committing PREREG_RECONSTRUCTION.md (77d6d59). All six seed0 source scores and its normal-calibration threshold match the previous demo exactly, max difference0. No dev-selected model was scored on test.
S2 and KSDD values are copied unchanged from their saved predictions. This is a display reconstruction on an already-inspected public test set, not new independent confirmatory evidence. Thresholds are those of their original conditions; this is not a common-threshold fairness comparison.
Sources: experiments/2026-12-27-breakdown/provenance.json,PREREG_RECONSTRUCTION.md,three per-imageCSV files,screw_per_type_recall.csv and reconstructed NPZs.
