# T-KSDD2 — data preparation in progress, full-pool split question

Official source: https://www.vicos.si/resources/kolektorsdd2/
Resolved download: https://data.vicos.si/datasets/KSDD/KolektorSDD2.zip
The download is running and will be hashed and inventoried from disk.

Please specify the calibration split for the full-pool condition before its execution. The task requires both "full train-good pool" as references and held-out train-good images that are not references for conformal calibration. Using every train-good image as a reference leaves no calibration images.

Should a fixed normal holdout be reserved first, with "full" meaning all remaining reference-pool images? If so, specify the holdout size and seed. The k=8/16/64 wording otherwise implies calibrating on every remaining train-good image, like the screw preregistration.

The official page lists 2,085 normal plus 246 defective training images, and 894 normal plus 110 defective test images. Thus 2,085 is the training-normal count rather than total training size. Actual downloaded counts will be reported.
