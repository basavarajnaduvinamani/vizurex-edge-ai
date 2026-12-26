# Screw demonstration assets

MVTec AD (Bergmann et al., CVPR 2019), CC BY-NC-SA 4.0, non-commercial demonstration. Exploratory model, thresholds from train-good calibration.

References are selected from all 320 train-good files with seed 0; remaining 304 images calibrate the strict greater-than decision at the conformal 3% rank. The first two good files and specified 000 defective files are selected without score filtering. Overlays align the centre-crop region to the original image and colour only patches above the calibrated image threshold. Unscored borders have no overlay. The encoder_sha8 field identifies the existing release export, not the timm PyTorch weights used to score these images.
