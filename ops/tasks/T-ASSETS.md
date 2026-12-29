# T-ASSETS: real MVTec screw images + heatmaps for the site (about 20 min)
Branch: assets/2026-12-27 (from origin/main). Commit as the owner, no co-author lines.
Model: DINOv2 ViT-S/14, 448 px, k=16 reference images from screw TRAIN-good (seed 0), no rotation; threshold = conformal rank rule alpha 3% on the remaining train-good (experiments/2026-12-27-probe/PREREG.md section 4 rule). Label everything "exploratory model".
1. From the MVTec AD screw TEST set pick 2 good images and 4 defective, one per defect folder (thread_top, thread_side, scratch_head, manipulated_front; if a folder is missing use the next defect folder), always the file with index 000 in each folder (no cherry-picking by score).
2. For each: the original (long side 1200 px, JPEG q85, sRGB); a heatmap overlay PNG (patch anomaly map upsampled, 'inferno' colormap at 45% alpha over the image, shown only where the patch score exceeds the threshold; no colorbar); a JSON with file, defect_type, image_score, threshold, flagged (bool), encoder sha8 (from docs/platform/release_manifest.json), backbone, img_size, k, seed, date.
3. Do not fake multiple views (no rotated copies presented as views).
4. Save in app/visurex_app/static/demo/mvtec_screw/ with README.md: "MVTec AD (Bergmann et al., CVPR 2019), CC BY-NC-SA 4.0, non-commercial demonstration. Exploratory model, thresholds from train-good calibration."
5. Push the branch; report a table of file, type, score, threshold, flagged. T-B4 reads these files: merge this branch into build/reviewer-v1 when done.
