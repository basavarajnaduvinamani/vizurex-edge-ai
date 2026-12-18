# Resume facts: VisureX P3
2026-12-13

| fact | number | source file |
| --- | --- | --- |
| MuSc bottle image AUROC (%) | 100.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_bottle.log |
| MuSc bottle sampled peak total GPU MiB | 2045 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\gpu_mem.csv |
| bottle test images evaluated | 83 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\dataset_manifest.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_bottle.log |
| MuSc metal_nut image AUROC (%) | 97.60508308895406 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_metal_nut.log |
| MuSc metal_nut sampled peak total GPU MiB | 2489 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\gpu_mem.csv |
| metal_nut test images evaluated | 115 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\dataset_manifest.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_metal_nut.log |
| MuSc screw image AUROC (%) | 60.38122566099611 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_screw.log |
| MuSc screw sampled peak total GPU MiB | 2911 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\gpu_mem.csv |
| screw test images evaluated | 160 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\dataset_manifest.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_screw.log |
| Completed MuSc category evaluations | 3 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\runs.json |
| INP-Former bottle image AUROC (%), explicit conversion from printed fractions | 100.00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_printed_metrics.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log |
| INP-Former metal_nut image AUROC (%), explicit conversion from printed fractions | 100.00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_printed_metrics.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log |
| INP-Former screw image AUROC (%), explicit conversion from printed fractions | 87.54 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\summary.csv; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_printed_metrics.json; C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log |

APM: Evaluated MuSc hardware feasibility across the completed MVTec categories listed in the facts table.
Pre-doc: Reproduced official MuSc inference and documented per-category image AUROC with dataset sizes and transductive evaluation limits.
SDE: No additional quantified SDE resume claim established by this experiment.

Confidence intervals: not estimated; these are single-protocol smoke-test results. Minimum sample size for a comparative superiority claim was not established.

Do not say: production-ready; real-screw validation; faster or better than k-NN; statistically superior; novel method; the retracted historical claims. Do not describe an uncompleted INP-Former evaluation as a successful reproduction.

Interview questions and honest answers:
- What was measured? Official MuSc inference on the completed MVTec test categories, with printed metrics, process wall time and sampled GPU memory.
- Is this a fair comparison with k-NN? No. MuSc scores each test image against other test images, while the requested k-NN references use normal reference images. Preprocessing differs.
- What remains unverified? Real production lots, confidence intervals, deployment behavior, and any checkpoint test marked unsuccessful in the report.

Timing caveat: known overlapping P2 jobs are recorded in concurrency.json. Do not claim isolated latency or exclusive per-model GPU allocation from shared samples.
