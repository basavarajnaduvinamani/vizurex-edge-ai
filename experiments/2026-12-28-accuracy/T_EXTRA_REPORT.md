# T-EXTRA completion

EXPLORATORY: publicMVTecdevelopmentdata,already scored. CPUmeasurementandall15curve rowscomplete before23:00IST. FrozenCONFIGandcriticalmodelcodeunchanged;k16seed0reused,no baseline rerun.

## C: warm CPU scoring

|Field|Saved value|Source|
|---|---|---|
|hardware|12th Gen Intel(R) Core(TM) i5-12450H|results/extra/cpu_latency.json|
|torch_version|2.7.0+cu126|results/extra/cpu_latency.json|
|threads|4|results/extra/cpu_latency.json|
|n_warmup|20|results/extra/cpu_latency.json|
|n_timed|100|results/extra/cpu_latency.json|
|p50_ms|704.4738499826053|results/extra/cpu_latency.json|
|p50_ci95|[695.2309000043897, 719.065050012432]|results/extra/cpu_latency.json|
|p95_ms|779.2951000184985|results/extra/cpu_latency.json|
|p95_ci95|[766.2554150010692, 802.0240150086465]|results/extra/cpu_latency.json|
|mean_ms|708.8259079999989|results/extra/cpu_latency.json|
|mean_ci95|[700.103666175899, 717.4052142506553]|results/extra/cpu_latency.json|
|bar_ms|1000|results/extra/cpu_latency.json|
|cuda_visible_devices|-1|results/extra/cpu_latency.json|

Scope: bankenrollmentexcluded;decode,resize,encoder,PCA,1NN,scoreincluded. Not ONNX,phone,glasses,camera or network timing.

## D: fixedfivecategory macro

|k|ImageAUROC|95percentimagebootstrapCI|Categories|Source|
|---|---|---|---|---|
|16|0.9746871334561241|[0.9604113282971649, 0.9865939223423031]|5|results/extra/fewshot.json|
|8|0.9760720321284457|[0.9619967628251064, 0.9874698840786277]|5|results/extra/fewshot.json|
|4|0.9699629153421319|[0.9542985229955792, 0.9832814061826132]|5|results/extra/fewshot.json|
|1|0.9648573157300442|[0.9488636342701504, 0.9790515320134963]|5|results/extra/fewshot.json|

Seed0only;no reference-seedvarianceclaim. ConditionalimageCIsare not new-category or field uncertainty. Individualpercategory counts,CPintervals,thresholds androwwalltimesare in fewshot.json. k8rowwallincludes sharedfeatureextraction;laterkrowsreuseit,so theseare not standaloneinference latencies.

## Execution deviation

CinitiallyfailedtheCUDA-isolationcheckbeforeanywarmup/timed inference. ThelauncheradvancedtoDtooearly. Thatfailedzero-sample recordwasarchivedunchanged;DfinishedbeforeCwasmeasuredusingCUDA_VISIBLE_DEVICES=-1,theWindowsall-devicesmask. RuntimeassertionsverifiedCUDAunavailableandbank/modelonCPU. No completedtimingordetectionrowwasrerun. Dmayhavewarmedfilesystemcaches;thisisnotacold-storagebenchmark. See T_EXTRA_C_SETUP_RECOVERY.json.

Strongest result:100CPUtimingsand15/15referencecurve rowsare committed,withconditionalintervals.
Weakest gap:developmentdataandone reference seed;CPUmeasurementfollowedDafterasetupfailure.
Next:reviewtheexploratoryresults;no further experimentsor production action.
