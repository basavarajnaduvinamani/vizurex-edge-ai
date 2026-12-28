# Lean T-ACC completion: blocked at unchanged latency gate

The dry run matched the requested skip-A3/no-AD2 scope. The one real chain completed all three100-image candidate latency gates; each failed. NoCONFIG.json or freeze was created, and noH/B inference was run. The original failure files remain unchanged.

|Source|n|p50ms[95%CI]|p95ms[95%CI]|Pass150ms|
|---|---|---|---|---|
|experiments/2026-12-28-accuracy/results/gates/latency100_dinov2_vits14_448_k16_last_r45_fp16False.json|100|137.0234499918297 [130.80770001397468, 169.84805000538472]|207.98260499432217 [189.78004000382498, 209.480599995004]|False|
|experiments/2026-12-28-accuracy/results/gates/latency100_dinov2_vits14_448_k16_last_r45_fp16False_policya9d28f81.json|100|181.10005000198726 [141.09742124237528, 481.0368550231942]|692.1276250082883 [491.3208816228871, 700.8438000048045]|False|
|experiments/2026-12-28-accuracy/results/gates/latency100_dinov2_vits14_448_k8_last_r45_fp16False.json|100|114.36580000736285 [111.92580001079477, 141.42410624262993]|162.60446999949636 [148.89458499092143, 163.47790000145324]|False|

Intervals are1000 length5-block bootstrap resamples on this laptop,not device-population evidence. Timings cover warm single-bank Python decode/resize/encoder/PCA/search,not camera/network/browser or glasses.

New-model PhaseB and conditional cloudPhaseC remain blocked. Do not relax150ms,rerun a failed candidate for a better time,or report a frozen model. Preview integration may use the saved completed T results with these limits.

Preview handoff: build/reviewer-v1 remains21405a4 at12:20IST; integration of these saved findings is not yet present. No new preview was deployed. T-PROD remainsHOLD.

Strongest result: completed tuning and uncached latency records are pushed with negative results intact.
Weakest gap: no candidate met the unchanged latency gate,so no frozen H/B evaluation.
Next: Claude integrates the verified findings and signals the build commit;deploy that preview only.
