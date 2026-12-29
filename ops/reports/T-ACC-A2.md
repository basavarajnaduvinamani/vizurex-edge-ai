# A2 incomplete: ViT-B FP16 fails the local latency constraint

The accuracy grid was stopped during reference extraction, before any A2 AUROC row. No partial accuracy, rotation comparison or winning B config is claimed. Both layer variants were then profiled on the same20 deterministic VisA T images,25warmups each,batch1.

|Features|GPU encoder p50ms [blockbootstrap95%CI]|p95ms [blockbootstrap95%CI]|Minimum observed ms|Source|
|---|---|---|---|---|
|mid+last|849.6609191894531 [849.097900390625, 941.0479736328125]|1033.3047302246093 [1032.9580383300781, 1033.465576171875]|687.4767456054688|results/gates/vitb_fp16_encoder.json|
|last|848.0696716308594 [847.4158935546875, 939.929443359375]|1031.8863037109375 [1031.128369140625, 1032.1126708984375]|685.6407470703125|results/gates/vitb_fp16_encoder_last.json|

These are GPU-input-ready encoder component timings, not E2E or a substitute for the100-image freeze measurement. Decode/resize/transfer/PCA/search are excluded. All20observed component times for both variants exceed150ms. Tail intervals with n20 are underpowered; no device-population claim. Within this measured device/configuration,BFP16 is latency-ineligible, irrespective of k/reference rotations. No cause such as FP16-vs-FP32 slowdown is asserted without a paired precision experiment.

Rotation30: NOT RUN; the required complete rotation45-minus0 macro comparison is unavailable. Full accuracy grid: INCOMPLETE,not a failed AUROC result. Preserve partial features. Continue A2b with the best completed A1 backbone,ViT-S448FP32,last; full-shot arm rotation0,10%greedy coreset,3seeds. Product latency still requires the final uncached100-image gate; no H/B scoring before freeze.

Commitc8d6d79.
