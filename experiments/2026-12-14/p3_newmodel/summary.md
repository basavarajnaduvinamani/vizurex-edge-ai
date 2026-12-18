# P3 smoke test

## A. Timeline

Conservative earlier timing anchor UTC: 2026-12-13T23:26:01Z
Preflight recorded UTC: 2026-12-13T23:26:44.9337725Z
2026-12-13T23:30:11.7623301Z Initial Start-Process GPU logger exited with its tool shell; restarted persistent owned logger session (append).
Timing clarification: first-command exact timestamp unavailable; 2026-12-13T23:26:01Z is a conservative earlier deadline anchor, not a measured first-command timestamp. First explicit clock observation: 2026-12-13T23:26:16Z.
2026-12-13T23:34:52.569889+00:00 adeval installation ended: 0
2026-12-13T23:35:17.620849+00:00 Environment ready
2026-12-13T23:35:18.753974+00:00 Stage A C0 bottle start
2026-12-13T23:39:05.151332+00:00 Stage A C0 bottle end: ran
2026-12-13T23:39:05.158397+00:00 Stage A C0 metal_nut start
2026-12-13T23:43:00.267520+00:00 Stage A C0 metal_nut end: ran
2026-12-13T23:43:00.267520+00:00 Stage A C0 screw start
2026-12-13T23:47:54.193871+00:00 Stage A C0 screw end: ran
2026-12-13T23:47:54.195373+00:00 Stage A complete
2026-12-13T23:48:17.165798+00:00 Stage B start
2026-12-13T23:48:20.464402+00:00 Stage B not run (checkpoint output folder already exists)
2026-12-13T23:49:10.666709+00:00 Stage B start
2026-12-13T23:49:10.719891+00:00 Stage B resumed using this task-owned clone; selecting a fresh suffixed results directory
2026-12-13T23:50:13.507725+00:00 Stage B checkpoint run start
2026-12-13T23:50:18.548509+00:00 Stage B missing module install matplotlib

2026-12-13T23:54:01.842247+00:00 Stage B ran
2026-12-13T23:54:01.842247+00:00 Stage B end
2026-12-13T23:54:16.6968174Z Stopped owned nvidia-smi logger by recorded child PID
2026-12-13T23:54:17.971522+00:00 Finalization and report generation
2026-12-13T23:54:18.890178+00:00 End; verification passed; final report write
2026-12-13T23:55:43.714871+00:00 Finalization and report generation
2026-12-13T23:55:44.510953+00:00 End; verification passed; final report write


Timing record: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\timing.json
```json
{
  "conservative_deadline_anchor_utc": "2026-12-13T23:26:01+00:00",
  "first_explicit_clock_observation_utc": "2026-12-13T23:26:16+00:00",
  "exact_first_command_timestamp": "unavailable; anchor is conservatively earlier",
  "end_utc": "2026-12-13T23:55:44.510953+00:00",
  "total_minutes_from_conservative_anchor": 29.72518255,
  "measured_minutes_from_first_clock_observation": 29.47518255,
  "limit_minutes": 90,
  "time_box_hit": false
}
```

Recorded subprocess windows (including failed import and retry):

| step | start UTC | end UTC | wall s | exit | source |
| --- | --- | --- | --- | --- | --- |
| install_dependencies | 2026-12-13T23:31:34.657336+00:00 | 2026-12-13T23:34:16.261379+00:00 | 161.59299999999348 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\install_dependencies.log.status.json |
| install_adeval | 2026-12-13T23:34:47.393947+00:00 | 2026-12-13T23:34:52.567141+00:00 | 5.171999999991385 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\install_adeval.log.status.json |
| musc_C0_bottle | 2026-12-13T23:35:18.753974+00:00 | 2026-12-13T23:39:05.136346+00:00 | 226.375 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_bottle.log.status.json |
| musc_C0_metal_nut | 2026-12-13T23:39:05.159524+00:00 | 2026-12-13T23:43:00.254873+00:00 | 235.09299999999348 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_metal_nut.log.status.json |
| musc_C0_screw | 2026-12-13T23:43:00.267520+00:00 | 2026-12-13T23:47:54.174638+00:00 | 293.9059999999881 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_screw.log.status.json |
| inp_clone | 2026-12-13T23:48:17.165798+00:00 | 2026-12-13T23:48:20.425189+00:00 | 3.264999999984866 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_clone.log.status.json |
| inp_checkpoint_download | 2026-12-13T23:49:10.753563+00:00 | 2026-12-13T23:50:13.025717+00:00 | 62.26600000000326 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_checkpoint_download.log.status.json |
| inp_former | 2026-12-13T23:50:13.507725+00:00 | 2026-12-13T23:50:18.530863+00:00 | 5.032000000006519 | 1 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former.log.status.json |
| inp_missing_module | 2026-12-13T23:50:18.548509+00:00 | 2026-12-13T23:50:38.732090+00:00 | 20.17200000002049 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_missing_module.log.status.json |
| inp_former_retry | 2026-12-13T23:50:38.732090+00:00 | 2026-12-13T23:54:01.812543+00:00 | 203.09399999998277 | 0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log.status.json |

Initial torch-install exact start/end timestamps were not captured; environment-ready time is recorded above.

## B. Environment

```json
{
  "venv": "C:\\visurex-ext\\venv-p3",
  "python": "3.11.9 (tags/v3.11.9:de54cf5, Apr  2 2024, 10:12:12) [MSC v.1938 64 bit (AMD64)]",
  "torch": "2.7.0+cu126",
  "torchvision": "0.22.0+cu126",
  "cuda": "12.6",
  "cuda_available": true,
  "gpu": "NVIDIA GeForce GTX 1650",
  "cuda_wheel_index": "https://download.pytorch.org/whl/cu126",
  "adeval_install_returncode": 0,
  "ready_utc": "2026-12-13T23:35:17.618278+00:00"
}
```

MuSc HEAD: b76b93da8bd3096a99964a96ae29d46f197a0651
 Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\musc_head.txt

INP-Former: {
  "eligibility_utc": "2026-12-13T23:49:10.666709+00:00",
  "remaining_s_at_eligibility": 4010.333291,
  "head": "650eb5125edab87a692067585836794aebbefb83",
  "output_path_deviation": "Upstream clone contains a stub output folder; fresh --save_dir C:\\visurex-ext\\INP-Former\\saved_results_v2 selected to obey no-overwrite rule.",
  "checkpoint_path": "C:\\visurex-ext\\INP-Former\\saved_results_v2\\INP-Former-Few-Shot-4_dataset=MVTec-AD_Encoder=dinov2reg_vit_base_14_Resize=448_Crop=392_INP_num=6\\model.pth",
  "checkpoint_size_bytes": 620500945,
  "checkpoint_sha256": "518d7a57587583251313edf81dfd44abd79ffd86c50f9bb8620af3716b862667",
  "log": "C:\\Users\\Viraj\\OneDrive\\Desktop\\vizurex-edge-ai\\development\\artifacts\\2026-12-14\\p3\\logs\\inp_former_retry.log",
  "run": {
    "command": [
      "C:\\visurex-ext\\venv-p3\\Scripts\\python.exe",
      "INP_Former_Few_Shot_3cat.py",
      "--dataset",
      "MVTec-AD",
      "--data_path",
      "C:\\Users\\Viraj\\OneDrive\\Desktop\\vizurex-edge-ai\\development\\data\\raw\\mvtec_ad",
      "--shot",
      "4",
      "--phase",
      "test",
      "--batch_size",
      "1",
      "--save_dir",
      "C:\\visurex-ext\\INP-Former\\saved_results_v2"
    ],
    "cwd": "C:\\visurex-ext\\INP-Former",
    "pid": 17760,
    "start_utc": "2026-12-13T23:50:38.732090+00:00",
    "cap_seconds": 1500,
    "capped": false,
    "end_utc": "2026-12-13T23:54:01.812543+00:00",
    "wall_s": 203.09399999998277,
    "returncode": 0
  },
  "status": "ran"
}

Deviations:
- ftfy: official 6.1.3; installed 6.3.1
- scikit-image: official 0.21.0; installed 0.26.0
- scikit-learn: official 1.3.2; installed 1.9.1
- tqdm: official 4.66.1; installed 4.70.1
- Python and torch/torchvision versions intentionally differ from the upstream environment; see environment.json and pip_freeze.txt.
- All installed versions, including transitive dependencies: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\pip_freeze.txt
- py -3.11 failed: No installed Python found! Used base Python path from existing pyvenv.cfg solely to create new isolated environment.

Upstream clone contains a stub output folder; fresh --save_dir C:\visurex-ext\INP-Former\saved_results_v2 selected to obey no-overwrite rule.
TORCH_HOME and later pip cache are redirected under C:\visurex-ext. TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 is enforced for capped subprocesses. The initial torch pip command used the existing default pip cache before subsequent commands were redirected; no existing environment was modified.

- INP-Former matplotlib: official 3.2.1; installed 3.11.2. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former numpy: official 1.19.0; installed 1.26.4. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former opencv_python_headless: official 4.6.0.66; installed not installed. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former pandas: official 1.3.5; installed 3.0.6. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former Pillow: official 9.0.1; installed 13.0.0. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former scikit_image: official 0.19.3; installed 0.26.0. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former scikit_learn: official 0.22.2.post1; installed 1.9.1. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former scipy: official 1.4.1; installed 1.17.1. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former tabulate: official 0.9.0; installed 0.10.0. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former torch: official 2.0.0+cu118; installed 2.7.0+cu126. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former torchvision: official 0.15.1+cu118; installed 0.22.0+cu126. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt
- INP-Former tqdm: official 4.64.1; installed 4.70.1. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_requirements.txt

Code edits: MuSc: no third-party edits. INP-Former copy only: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_former_3cat.diff

## C. Results

| method | backbone | img size | batch | category | image AUROC (%) | image F1 (%) | image AP (%) | pixel AUROC (%) | AUPRO (%) | ms/image as printed | peak GPU MB | wall s | log path | status | config |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MuSc | dinov2_vitb14 | 336 | 4 | bottle | 100.0 | 100.0 | 99.99999999999997 | 99.26487659705107 | 96.79973876669723 | 1282.3492676378733 | 2045 | 226.375 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_bottle.log | ran | C0 |
| MuSc | dinov2_vitb14 | 336 | 4 | metal_nut | 97.60508308895406 | 98.93617021276596 | 99.36135953807496 | 87.8096619843545 | 91.80477378954497 | 1440.1606207308562 | 2489 | 235.09299999999348 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_metal_nut.log | ran | C0 |
| MuSc | dinov2_vitb14 | 336 | 4 | screw | 60.38122566099611 | 85.92057761732852 | 79.17145056687842 | 97.18706899898586 | 88.10463077781203 | 1473.344936966896 | 2911 | 293.9059999999881 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\musc_C0_screw.log | ran | C0 |
| INP-Former | dinov2reg_vit_base_14 | 448 / crop 392 | 1 | bottle | 100.00 | 100.00 | 100.00 | 98.93 | 96.66 | not run (not printed) | 1539 | 203.09399999998277 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log | ran | checkpoint |
| INP-Former | dinov2reg_vit_base_14 | 448 / crop 392 | 1 | metal_nut | 100.00 | 100.00 | 100.00 | 96.54 | 94.42 | not run (not printed) | 1539 | 203.09399999998277 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log | ran | checkpoint |
| INP-Former | dinov2reg_vit_base_14 | 448 / crop 392 | 1 | screw | 87.54 | 87.35 | 96.02 | 99.04 | 95.49 | not run (not printed) | 1539 | 203.09399999998277 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p3\logs\inp_former_retry.log | ran | checkpoint |

Metrics copied from logs as printed; xlsx cells separately extracted and checked against logs in C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\xlsx_crosscheck.json. GPU memory is sampled total GPU memory during each process window, not exclusive model allocation. Printed MuSc timing excludes backbone initialization and metric computation; process wall time includes them. Each MuSc category is a single run; confidence intervals were not estimated. Minimum sample size for a superiority claim was not established; this smoke test makes no such claim. No winner is declared.

Available dataset counts (not a claim that every method evaluated them): C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\dataset_manifest.json
```json
{
  "data_path": "C:\\Users\\Viraj\\OneDrive\\Desktop\\vizurex-edge-ai\\development\\data\\raw\\mvtec_ad",
  "categories": {
    "bottle": {
      "test_n": 83,
      "test_good_n": 20,
      "train_exists": true,
      "ground_truth_exists": true
    },
    "metal_nut": {
      "test_n": 115,
      "test_good_n": 22,
      "train_exists": true,
      "ground_truth_exists": true
    },
    "screw": {
      "test_n": 160,
      "test_good_n": 41,
      "train_exists": true,
      "ground_truth_exists": true
    }
  }
}
```

The requested peak GPU MB column contains nvidia-smi MiB values verbatim; no unit conversion was applied. INP-Former wall time and GPU peak, when available, cover its shared checkpoint-test invocation, not individual categories. INP-Former prints metrics on the 0-1 scale (see official utils.py); percentages above are explicitly Decimal(printed value) * 100. Raw printed values and conversion provenance: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_printed_metrics.json. Model defaults and command provenance: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\inp_protocol.json.

## D. Reference rows

| method | img size | category | k | seed | image AUROC (0-1) | source |
| --- | --- | --- | --- | --- | --- | --- |
| dinov2_vits14 | 224 | bottle | 8 | 0 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | bottle | 8 | 1 | 0.996031746031746 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | bottle | 8 | 2 | 0.9992063492063492 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | metal_nut | 8 | 0 | 0.9975562072336266 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | metal_nut | 8 | 1 | 0.993646138807429 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | metal_nut | 8 | 2 | 0.9980449657869013 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | screw | 8 | 0 | 0.8317278130764502 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | screw | 8 | 1 | 0.8335724533715925 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |
| dinov2_vits14 | 224 | screw | 8 | 2 | 0.8237343717974994 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\docs\sprint\S2_RESULTS\per_seed.csv |

| method | resize/crop | category | seed | image AUROC (0-1) | source |
| --- | --- | --- | --- | --- | --- |
| dinov2_vits14 | 512/448 | bottle | 0 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | bottle | 1 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | bottle | 2 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | metal_nut | 0 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | metal_nut | 1 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | metal_nut | 2 | 1.0 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | screw | 0 | 0.857757737241238 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | screw | 1 | 0.8915761426521829 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |
| dinov2_vits14 | 512/448 | screw | 2 | 0.8585775773724124 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p2_res448\comparison.csv |

## E. Method status

MuSc: ran
INP-Former: ran

## F. Caveats

MuSc is zero-shot and uses no reference images; it scores each test image against the other test images of the same category, so scores depend on batch composition (MVTec test sets are mostly defective; a real lot is mostly good). INP-Former used the authors' released 4-shot checkpoint (shots chosen by the authors, trained multi-class on all 15 categories), not our k=8 references. Preprocessing differs from our pipeline. Not a like-for-like comparison with our DINOv2 k=8 rows. MVTec only, not the real screws.

Applicability of the requested caveat: See Stage B status.

Existing tracked files were not edited. Final Git status: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\git_status_end.txt

Additional caveat: separate P2 jobs overlapped the following MuSc runs. Their printed timings, process wall times and total-GPU memory samples are contaminated by concurrent work and must not be interpreted as isolated model benchmarks. No P2 overlap was found for other recorded run windows; that does not establish isolation from all possible work. Source: C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\experiments\2026-12-14\p3_newmodel\concurrency.json

| method | category | overlapping P2 window | P2 start UTC | P2 end UTC | source |
| --- | --- | --- | --- | --- | --- |
| MuSc | metal_nut | r224_bottle.status.json | 2026-12-13T23:41:30.594327+00:00 | 2026-12-13T23:42:30.689806+00:00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p2\logs\r224_bottle.status.json |
| MuSc | metal_nut | r224_metal_nut.status.json | 2026-12-13T23:40:25.326521+00:00 | 2026-12-13T23:41:30.434692+00:00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p2\logs\r224_metal_nut.status.json |
| MuSc | bottle | r448_bottle.status.json | 2026-12-13T23:37:22.351361+00:00 | 2026-12-13T23:40:25.151996+00:00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p2\logs\r448_bottle.status.json |
| MuSc | metal_nut | r448_bottle.status.json | 2026-12-13T23:37:22.351361+00:00 | 2026-12-13T23:40:25.151996+00:00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p2\logs\r448_bottle.status.json |
| MuSc | bottle | r448_metal_nut.status.json | 2026-12-13T23:33:53.102383+00:00 | 2026-12-13T23:37:22.191352+00:00 | C:\Users\Viraj\OneDrive\Desktop\vizurex-edge-ai\development\artifacts\2026-12-14\p2\logs\r448_metal_nut.status.json |

Official sources verified: [MuSc](https://github.com/xrli-U/MuSc), [INP-Former](https://github.com/luow23/INP-Former). Saved upstream README and requirements files are in this report directory.
