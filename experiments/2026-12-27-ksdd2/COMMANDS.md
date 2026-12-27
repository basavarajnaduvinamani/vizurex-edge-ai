# Running the frozen benchmark

Use the repository's `.venv-fewshot` environment; exact versions are in environment.json.
Set HF_HOME to the existing timm/Hugging Face cache and HF_HUB_OFFLINE=1.
Let DATA be the extracted official archive and CACHE an ignored directory with about 5 GB available.

    python -B experiments/2026-12-27-ksdd2/benchmark.py setup --data DATA --cache CACHE
    python -B experiments/2026-12-27-ksdd2/benchmark.py extract --data DATA --cache CACHE
    python -B experiments/2026-12-27-ksdd2/benchmark.py condition --data DATA --cache CACHE --k 16 --seed 0

Repeat condition for seeds 0,1,2, in the approved order: 16, full, 8, 64.
Each completed JSON records its exact command and execution commit. Existing completed conditions are skipped.
Feature extraction checkpoints every ten images; scoring checkpoints every ten images.
Full-reference coreset banks are cached after fitting. No raw dataset or feature arrays are committed.
The official archive's two byte-identical copy files are excluded as recorded in dataset_inventory.json.

Timing and memory scope:
- feature_extraction.json contains every actual encoder/CPU-copy duration, its separately measured peak CUDA allocation, and completed count.
- Per-condition peak_cuda_bytes covers bank fit and search after reset, with cached features; it is not simultaneous encoder-plus-bank resident memory.
- Component sum timing adds cached encoder cost to the warm search cost on the same 20 selected images. Decode and resize are excluded. It is not a fresh app/camera end-to-end latency measurement.
- sampler_smoke.json verifies identical selected features for the cached-norm and inherited sampler on one fixed 400-vector case. The optimization retains the inherited distance expression.

AUROC intervals bootstrap 1,000 stratified image samples. They do not account for possible acquisition-series correlation. One-sided exact binomial bounds and test denominators are recorded in each row.
