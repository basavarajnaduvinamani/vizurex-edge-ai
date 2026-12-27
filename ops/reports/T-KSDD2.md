# T-KSDD2 — DONE

All twelve conditions completed before the 20:00 IST deadline. Results pushed on exp/2026-12-27-ksdd2; final validation/documentation commit be236a3; last condition f4156d6. No page or production changes by this card.

|k|seed|AUROC [95% bootstrap CI]|caught/110|false alarms/894|component median ms (n=20)|
|---|---|---|---|---|---|
|16|0|0.9589282082570674 [0.9310644193613992, 0.9794338519422413]|73|17|70.38135000038892|
|16|1|0.959253609924751 [0.9278691275167785, 0.9815759101077894]|75|6|70.94755000434816|
|16|2|0.9529794590197275 [0.9211607687614398, 0.9756169920683344]|77|18|70.56474998535123|
|64|0|0.963575350823673 [0.933074283099451, 0.9841707341875127]|86|14|114.00400000275113|
|64|1|0.9620296929021762 [0.9358084197681512, 0.9810494203782795]|75|15|113.40644999290816|
|64|2|0.9616636160260322 [0.9327013422818791, 0.9819610534878992]|79|12|113.60849998891354|
|8|0|0.961653447223917 [0.9376705816554809, 0.9780496237543217]|71|17|63.58084999374114|
|8|1|0.9521252796420582 [0.9181464815944682, 0.9769091925971121]|73|19|63.72775000636466|
|8|2|0.9609924750864348 [0.937824384787472, 0.9778935326418547]|78|20|64.19844999618363|
|full|0|0.9667988610941631 [0.9391811572096808, 0.986150345739272]|88|18|206.10820000001695|
|full|1|0.9677140532845231 [0.9411894956274153, 0.9863862619483424]|88|16|205.7978499942692|
|full|2|0.9680089485458613 [0.940742830994509, 0.9862436444986781]|87|16|205.89744999597315|

Sources: experiments/2026-12-27-ksdd2/rows/k<k>_seed<seed>.json, scores/*.npz, results.csv (CI columns included), KSDD2_RESULTS.md, validation.json. Each JSON has exact command, execution commit, seed, conformal threshold, one-sided exact binomial bounds, twenty timing samples and peak fit/search allocation.

Protocol: PROTOCOL.md, split.json and references/*.json. Fixed 417 train-good calibration normals, remaining1668 reference pool; train-defective246 excluded. Official test894 good +110 defective. Long-side448 aspect-preserving resize, square black padding, no augmentation/mask, ViT-S14 final patch tokens, cosine1NN, mean top ceil1% patches. Full bank10% inherited coreset. Archive train2331 total (2085 normals), not2085 total. Two exact extra archive copies excluded; provenance/hash in dataset_inventory.json.

Validation: ten-normal encoder smoke passed; cached-norm sampler selected identical features in its 400-vector smoke. All twelve score arrays reproduce their saved AUROC, rank406 threshold and counts. Checkpoints retained. One transient Windows checkpoint-lock failure was repaired with bounded replace retries and resumed; no protocol or scoring change.

Timing: feature_extraction.json and COMMANDS.md distinguish cached encoder plus warm-search component sum from fresh capture-to-answer latency. Peak per-condition memory covers fit/search separately from encoder allocation. Exact software environment in environment.json. No CPU fallback was needed.

Limitations: all full-reference seeds still miss22,22,23 of110 defects. Public-data performance does not establish partner-part, phone, glasses or factory readiness. Bootstrap intervals assume independent test images and do not model acquisition-series correlation.

Label: real production images (KolektorSDD2), non-commercial licence; not our partner's parts.

Strongest result: complete source-backed public-production-image benchmark with uncertainty and saved per-image scores.
Weakest gap: missed defects and absent partner/glasses validation.
Next upgrade: separately labelled held-out partner captures, with a locked evaluation protocol.
