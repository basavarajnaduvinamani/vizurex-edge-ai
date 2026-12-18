# P2 resolution and masking comparison



## Reproduction check

| seed | existing | new | abs_diff | source_paths |
| --- | --- | --- | --- | --- |
| 0 | 0.8317278130764502 | 0.8317278130764502 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv; artifacts\2026-12-14\p2\r224\screw\results.json |
| 1 | 0.8335724533715925 | 0.8335724533715925 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv; artifacts\2026-12-14\p2\r224\screw\results.json |
| 2 | 0.8237343717974994 | 0.8237343717974994 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv; artifacts\2026-12-14\p2\r224\screw\results.json |



## Table 1 per seed

| category | method | resize/crop | origin | seed | image_auroc | defect_recall | false_alarm_rate | pixel_auroc | pixel_aupro | memory_bank_patches | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bottle | dinov2_vits14 | 256/224 | existing | 0 | 1.0 | 1.0 | 0.0 | 0.9874054220425477 | 0.9366968752965007 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| bottle | dinov2_vits14 | 256/224 | existing | 1 | 0.996031746031746 | 0.9841269841269841 | 0.05 | 0.9867142208835004 | 0.946684928945144 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| bottle | dinov2_vits14 | 256/224 | existing | 2 | 0.9992063492063492 | 0.9841269841269841 | 0.0 | 0.9869232736648944 | 0.9470511840746282 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| metal_nut | dinov2_vits14 | 256/224 | existing | 0 | 0.9975562072336266 | 0.9247311827956989 | 0.0 | 0.9516327647425668 | 0.9038031419839354 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| metal_nut | dinov2_vits14 | 256/224 | existing | 1 | 0.993646138807429 | 0.9247311827956989 | 0.045454545454545456 | 0.9548388130044517 | 0.9092114357847266 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| metal_nut | dinov2_vits14 | 256/224 | existing | 2 | 0.9980449657869013 | 0.989247311827957 | 0.045454545454545456 | 0.9553763084469792 | 0.9120237824242476 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| screw | dinov2_vits14 | 256/224 | existing | 0 | 0.8317278130764502 | 0.11764705882352941 | 0.0 | 0.8683177811551066 | 0.6303346468845243 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| screw | dinov2_vits14 | 256/224 | existing | 1 | 0.8335724533715925 | 0.15966386554621848 | 0.024390243902439025 | 0.8644400469480877 | 0.6444421986433653 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| screw | dinov2_vits14 | 256/224 | existing | 2 | 0.8237343717974994 | 0.20168067226890757 | 0.024390243902439025 | 0.8795430128776153 | 0.6514573729120525 | not found | docs\sprint\S2_RESULTS\per_seed.csv |
| bottle | dinov2_vits14_masked | 256/224 | existing | 0 | 0.9984126984126984 | 1.0 | 0.1 | 0.9874054220425477 | 0.9366968752965007 | 2048 | docs\results\FEWSHOT_2026-10-30\masked\results.json |
| bottle | dinov2_vits14_masked | 256/224 | existing | 1 | 0.9904761904761905 | 1.0 | 0.1 | 0.9867142208835004 | 0.946684928945144 | 2048 | docs\results\FEWSHOT_2026-10-30\masked\results.json |
| bottle | dinov2_vits14_masked | 256/224 | existing | 2 | 1.0 | 0.9841269841269841 | 0.0 | 0.9869232736648944 | 0.9470511840746282 | 2048 | docs\results\FEWSHOT_2026-10-30\masked\results.json |
| bottle | dinov2_vits14 | 256/224 | new | 0 | 1.0 | 1.0 | 0.0 | 0.9874054220425477 | 0.9366968752965007 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14 | 256/224 | new | 1 | 0.996031746031746 | 0.9841269841269841 | 0.05 | 0.9867142208835004 | 0.946684928945144 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14 | 256/224 | new | 2 | 0.9992063492063492 | 0.9841269841269841 | 0.0 | 0.9869232736648944 | 0.9470511840746282 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14_masked | 256/224 | new | 0 | 0.9984126984126984 | 1.0 | 0.1 | 0.9874054220425477 | 0.9366968752965007 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14_masked | 256/224 | new | 1 | 0.9904761904761905 | 1.0 | 0.1 | 0.9867142208835004 | 0.946684928945144 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14_masked | 256/224 | new | 2 | 1.0 | 0.9841269841269841 | 0.0 | 0.9869232736648944 | 0.9470511840746282 | 2048 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| metal_nut | dinov2_vits14 | 256/224 | new | 0 | 0.9975562072336266 | 0.9247311827956989 | 0.0 | 0.9516327647425668 | 0.9038031419839354 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14 | 256/224 | new | 1 | 0.993646138807429 | 0.9247311827956989 | 0.045454545454545456 | 0.9548388130044517 | 0.9092114357847266 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14 | 256/224 | new | 2 | 0.9980449657869013 | 0.989247311827957 | 0.045454545454545456 | 0.9553763084469792 | 0.9120237824242476 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 256/224 | new | 0 | 0.979960899315738 | 0.7526881720430108 | 0.0 | 0.9516327647425668 | 0.9038031419839354 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 256/224 | new | 1 | 0.970674486803519 | 0.7849462365591398 | 0.0 | 0.9548388130044517 | 0.9092114357847266 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 256/224 | new | 2 | 0.9711632453567937 | 0.9032258064516129 | 0.045454545454545456 | 0.9553763084469792 | 0.9120237824242476 | 2048 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| screw | dinov2_vits14 | 256/224 | new | 0 | 0.8317278130764502 | 0.11764705882352941 | 0.0 | 0.8683177811551066 | 0.6303346468845243 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14 | 256/224 | new | 1 | 0.8335724533715925 | 0.15966386554621848 | 0.024390243902439025 | 0.8644400469480877 | 0.6444421986433653 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14 | 256/224 | new | 2 | 0.8237343717974994 | 0.20168067226890757 | 0.024390243902439025 | 0.8795430128776153 | 0.6514573729120525 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14_masked | 256/224 | new | 0 | 0.7919655667144906 | 0.2773109243697479 | 0.024390243902439025 | 0.8683177811551066 | 0.6303346468845243 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14_masked | 256/224 | new | 1 | 0.818815331010453 | 0.16806722689075632 | 0.024390243902439025 | 0.8644400469480877 | 0.6444421986433653 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14_masked | 256/224 | new | 2 | 0.8036482885837262 | 0.18487394957983194 | 0.024390243902439025 | 0.8795430128776153 | 0.6514573729120525 | 2048 | artifacts\2026-12-14\p2\r224\screw\results.json |
| bottle | dinov2_vits14 | 512/448 | new | 0 | 1.0 | 1.0 | 0.05 | 0.9880638157629699 | 0.9595745991200496 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14 | 512/448 | new | 1 | 1.0 | 1.0 | 0.1 | 0.9884058635260625 | 0.9610490554499956 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14 | 512/448 | new | 2 | 1.0 | 1.0 | 0.0 | 0.9879294947910865 | 0.961695927621366 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14_masked | 512/448 | new | 0 | 0.9968253968253968 | 0.9682539682539683 | 0.05 | 0.9880638157629699 | 0.9595745991200496 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14_masked | 512/448 | new | 1 | 1.0 | 1.0 | 0.1 | 0.9884058635260625 | 0.9610490554499956 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14_masked | 512/448 | new | 2 | 0.996031746031746 | 0.9047619047619048 | 0.0 | 0.9879294947910865 | 0.961695927621366 | 8192 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| metal_nut | dinov2_vits14 | 512/448 | new | 0 | 1.0 | 1.0 | 0.0 | 0.9659215460555524 | 0.9370497268913713 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14 | 512/448 | new | 1 | 1.0 | 1.0 | 0.0 | 0.9710799047949809 | 0.9420418687486717 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14 | 512/448 | new | 2 | 1.0 | 1.0 | 0.0 | 0.9710416538064488 | 0.9426039430994936 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 512/448 | new | 0 | 0.9789833822091887 | 0.9247311827956989 | 0.0 | 0.9659215460555524 | 0.9370497268913713 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 512/448 | new | 1 | 0.9814271749755621 | 0.9354838709677419 | 0.0 | 0.9710799047949809 | 0.9420418687486717 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 512/448 | new | 2 | 0.9824046920821115 | 0.956989247311828 | 0.0 | 0.9710416538064488 | 0.9426039430994936 | 8192 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| screw | dinov2_vits14 | 512/448 | new | 0 | 0.857757737241238 | 0.18487394957983194 | 0.0 | 0.9433386503850795 | 0.8185672222771397 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14 | 512/448 | new | 1 | 0.8915761426521829 | 0.24369747899159663 | 0.0 | 0.9629295987295267 | 0.8563198924376644 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14 | 512/448 | new | 2 | 0.8585775773724124 | 0.19327731092436976 | 0.0 | 0.962242387630693 | 0.8657275634316751 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14_masked | 512/448 | new | 0 | 0.8606271777003484 | 0.5546218487394958 | 0.04878048780487805 | 0.9433386503850795 | 0.8185672222771397 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14_masked | 512/448 | new | 1 | 0.8766140602582496 | 0.5042016806722689 | 0.024390243902439025 | 0.9629295987295267 | 0.8563198924376644 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14_masked | 512/448 | new | 2 | 0.8645214183234269 | 0.3865546218487395 | 0.024390243902439025 | 0.962242387630693 | 0.8657275634316751 | 8192 | artifacts\2026-12-14\p2\r448\screw\results.json |



## Table 2 means

| category | method | resize/crop | origin | mean_image_auroc | mean_defect_recall | mean_false_alarm_rate | mean_pixel_aupro | delta_vs_existing | source_paths |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| screw | dinov2_vits14 | 256/224 | existing | 0.829678212748514 | 0.15966386554621848 | 0.016260162601626018 | 0.6420780728133141 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv |
| metal_nut | dinov2_vits14 | 256/224 | existing | 0.996415770609319 | 0.9462365591397849 | 0.030303030303030304 | 0.9083461200643033 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv |
| bottle | dinov2_vits14 | 256/224 | existing | 0.9984126984126984 | 0.9894179894179894 | 0.016666666666666666 | 0.943477662772091 | 0.0 | docs\sprint\S2_RESULTS\per_seed.csv |
| bottle | dinov2_vits14_masked | 256/224 | existing | 0.9962962962962963 | 0.9947089947089947 | 0.06666666666666667 | 0.943477662772091 | -0.002116402116402072 | docs\results\FEWSHOT_2026-10-30\masked\results.json |
| screw | dinov2_vits14 | 256/224 | new | 0.829678212748514 | 0.15966386554621848 | 0.016260162601626018 | 0.6420780728133141 | 0.0 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14 | 512/448 | new | 0.8693038190886111 | 0.20728291316526612 | 0.0 | 0.8468715593821597 | 0.03962560634009704 | artifacts\2026-12-14\p2\r448\screw\results.json |
| screw | dinov2_vits14_masked | 256/224 | new | 0.8048097287695566 | 0.21008403361344538 | 0.024390243902439025 | 0.6420780728133141 | -0.024868483978957467 | artifacts\2026-12-14\p2\r224\screw\results.json |
| screw | dinov2_vits14_masked | 512/448 | new | 0.867254218760675 | 0.48179271708683474 | 0.032520325203252036 | 0.8468715593821597 | 0.037576006012160934 | artifacts\2026-12-14\p2\r448\screw\results.json |
| metal_nut | dinov2_vits14 | 256/224 | new | 0.996415770609319 | 0.9462365591397849 | 0.030303030303030304 | 0.9083461200643033 | 0.0 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14 | 512/448 | new | 1.0 | 1.0 | 0.0 | 0.9405651795798455 | 0.0035842293906810374 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 256/224 | new | 0.9739328771586836 | 0.8136200716845878 | 0.015151515151515152 | 0.9083461200643033 | -0.022482893450635366 | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| metal_nut | dinov2_vits14_masked | 512/448 | new | 0.9809384164222874 | 0.9390681003584229 | 0.0 | 0.9405651795798455 | -0.015477354187031556 | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| bottle | dinov2_vits14 | 256/224 | new | 0.9984126984126984 | 0.9894179894179894 | 0.016666666666666666 | 0.943477662772091 | 0.0 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14 | 512/448 | new | 1.0 | 1.0 | 0.05 | 0.9607731940638038 | 0.0015873015873015817 | artifacts\2026-12-14\p2\r448\bottle\results.json |
| bottle | dinov2_vits14_masked | 256/224 | new | 0.9962962962962963 | 0.9947089947089947 | 0.06666666666666667 | 0.943477662772091 | -0.002116402116402072 | artifacts\2026-12-14\p2\r224\bottle\results.json |
| bottle | dinov2_vits14_masked | 512/448 | new | 0.9976190476190476 | 0.9576719576719577 | 0.05 | 0.9607731940638038 | -0.0007936507936507908 | artifacts\2026-12-14\p2\r448\bottle\results.json |



## Table 3 cost

| category | resize/crop | embed_ms_median | embed_ms_p95 | images_embedded | embed_seconds_total | category_wall_seconds | run_capped_wall_seconds | timing_status | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bottle | 256/224 | 83.15309998579323 | 110.97446500498336 | 292 | 30.669674800010398 | 50.99636830002419 | 60.09399999998277 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r224\bottle\results.json |
| metal_nut | 256/224 | 80.61720000114292 | 98.83391999464948 | 335 | 32.240251899987925 | 56.07720659999177 | 65.10899999999674 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r224\metal_nut\results.json |
| screw | 256/224 | 78.90285000030417 | 104.73119000089353 | 480 | 47.26786419999553 | 85.53545210001175 | 105.4210000000021 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r224\screw\results.json |
| bottle | 512/448 | 337.1835000143619 | 400.5663699907018 | 292 | 107.41263719997369 | 172.48735159999342 | 182.79699999999139 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r448\bottle\results.json |
| metal_nut | 512/448 | 297.289100009948 | 359.41584999673074 | 335 | 108.83557700001984 | 196.2392965000181 | 209.09399999998277 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r448\metal_nut\results.json |
| screw | 512/448 | 316.17459999688435 | 394.30875498801464 | 480 | 166.10650920000626 | 293.3112567999924 | 304.26600000000326 | contaminated (P3 running in parallel) | artifacts\2026-12-14\p2\r448\screw\results.json |



## Macro means

dinov2_vits14 256/224: 0.9415022272568438

dinov2_vits14 512/448: 0.9564346063628704

dinov2_vits14_masked 256/224: 0.9250129674081788

dinov2_vits14_masked 512/448: 0.9486038942673367



## Run statuses

| run | exit_code | wall_seconds | killed_at_cap | source |
| --- | --- | --- | --- | --- |
| r224_bottle | 0 | 60.09399999998277 | False | artifacts\2026-12-14\p2\logs\r224_bottle.status.json |
| r224_metal_nut | 0 | 65.10899999999674 | False | artifacts\2026-12-14\p2\logs\r224_metal_nut.status.json |
| r224_screw | 0 | 105.4210000000021 | False | artifacts\2026-12-14\p2\logs\r224_screw.status.json |
| r448_bottle | 0 | 182.79699999999139 | False | artifacts\2026-12-14\p2\logs\r448_bottle.status.json |
| r448_metal_nut | 0 | 209.09399999998277 | False | artifacts\2026-12-14\p2\logs\r448_metal_nut.status.json |
| r448_screw | 0 | 304.26600000000326 | False | artifacts\2026-12-14\p2\logs\r448_screw.status.json |



## Not run



Repo masking = first-principal-component foreground mask (ForegroundMask in src/visurex_fewshot/detector.py), a simplification of AnomalyDINO; no rotation augmentation; so this is not a reproduction of AnomalyDINO's published 98.0 at 8 shots. 3 categories x 3 seeds only. CPU timings, 4 threads. MVTec only, not the real screws.
