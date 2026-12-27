# KolektorSDD2 benchmark protocol

Fixed before model evaluation. Follow T-KSDD2 and T-KSDD2-CLARIFY in the mailbox.

- Use canonical numeric image IDs from dataset_files.csv. Exclude the two byte-identical copy files listed in dataset_inventory.json.
- Training normals number 2,085. Reserve 417 uniformly without replacement with NumPy default_rng(0) for calibration. The remaining 1,668 images form the reference pool. Save the exact lists before inference.
- Reference budgets are 8, 16, 64, and the entire reference pool. For each budget use seeds 0, 1, 2. The full-pool runs retain 10% of patch embeddings with the inherited approximate greedy coreset sampler. Exact norm caching may accelerate that same sampler after a smoke check establishes identical selected indices.
- Defective training images are excluded from references, calibration and model selection.
- Use pretrained DINOv2 ViT-S/14 last-layer patch tokens, FP32, one nearest neighbour, cosine patch distance and mean of the largest ceil(1% of patches) distances.
- Resize each image's long side to 448 with aspect ratio preserved, then centre-pad to 448 square with black pixels. Apply the existing ImageNet normalization. Use no rotations, crops, masking or augmentation.
- Set the threshold to the ceil((417+1)*(1-0.03))-th smallest calibration score. A strict score > threshold flags an image.
- Score the official test split for every completed condition. Cache each image's feature extraction once and reuse those features across conditions.
- Publish image AUROC and a 1,000-draw stratified percentile bootstrap interval, using NumPy seed 20261227. Publish detected defects /110 and false alarms /894, with one-sided 95% Clopper-Pearson bounds. These intervals treat test images as independent observations.
- Report the median measured feature-extraction-plus-search cost for a fixed sample of 20 test images (10 good and 10 defective). Label component timing explicitly. Report peak PyTorch CUDA allocation, and record any CPU fallback.
- Run a small normal-image smoke check before the complete extraction and preserve checkpoints and incomplete conditions. Do not substitute partial conditions for completed results.
- Prioritise k=16 and full-pool, then k=8 and k=64. Publish every seed and push after each completed condition.
- Label every result "real production images (KolektorSDD2), non-commercial licence; not our partner's parts".
