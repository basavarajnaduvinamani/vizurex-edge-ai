# T-INDUSTRY-6 - DONE

Assets b650f1c. All160 screw test images:41good,119defective; fixed NumPy seed0 shuffled ordering and opaque t001..t160 ids. Also40 KSDD2 images:first20defective and20good filenames, shuffled seed0.
Original and overlay WebPs are long-side480,q80. Screw320WebPs total1712126bytes; KSDD80WebPs total906764bytes. Every heatmap score matches its fixed source score exactly (maximum difference0 across200images).
Manifests: app/visurex_app/static/demo/mvtec_screw/testset/testset.json and static/demo/ksdd2/testset/testset.json. Per-image provenance distinguishes reconstructed old448 screw scores from saved KSDD2 scores.
No outcome selection by confidence and no dev-winner test. Fixed galleries are replay evidence, not independent new validation. Browser resampling/compressed-input parity remains separately unverified.
