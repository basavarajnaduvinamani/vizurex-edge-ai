https://visurex-onboarding-y3h9lu30c-basavarajnaduvinamani34-1831.vercel.app

# T-LIVE / T-B7b final verified preview

App source: 47d3e4c4e60ef54d1ccea9b9836adab3c353533d. Deployment dpl_8yWG1ryxsVKMpDidG2M7VSJC7goR. Protected preview only; production unchanged.

- Hosted App CI run 52160074174: Ubuntu and Windows each 521 passed, 5 skipped; static 52 passed; browser E2E 73 passed. Software boundary run 52160074295 green.
- Final hosted reviewer tour: 3 passed, 12.2 seconds. Full route checks desktop 1440x900/mobile 390x844 passed, no browser errors, no broken images or horizontal scroll. Evidence: ops/inbox build/reports/shots/T-B7b-47d3e4c/checks.json and screenshots.
- Final cold mobile landing: LCP 1410.421 ms, 108802 bytes, n=1; pass 3000 ms/153600 bytes. Earlier guarded candidate: 1404.223 ms,108807 bytes,n=1. No CI or matched speed-improvement claim. Source build/reports/lighthouse/T-B7b-final-landing.json.
- Original six PNGs preserved byte-for-byte, n=6 local raw WASM parity maximum absolute score difference 3.020871769399136e-7, bar 0.001. Files T-LIVE-parity.json, T-LIVE-chunk-parity.json, T-LIVE-transport-parity.json.
- Final real-model UI run n=1: rendered score .1724, recorded .17242811620235443, rounded display difference .00002811620235443346; WASM 3930ms including decode. This sample is a known missed defect; numerical parity is not correct defect recognition. One aborted request recovered under bounded retry.
- Exact encoder, bank and JSEP bytes served in SHA-verified 2 MiB parts. Model weights, references, threshold and preprocessing unchanged. Added bounded transport retry, actual recorded_score schema binding, Windows runtime-copy fix and regression tests.
- CI portability: full history checkout, canonical UTF8 LF metadata, mathematically equivalent deterministic Clopper-Pearson inversion. Source bound-equivalence.json compares 48 saved bounds, maximum difference 1.6653345369377348e-16. No raw results changed.
- Before/after production deployment URL sets identical: production-unchanged.json. No promotion, alias, main merge or protection setting changed.

Limits/cuts: WebGPU physical hardware not tested; no glasses, phone, pilot or partner-part validation; roughly 137 MB one-time model/runtime/bank download; AQL10 column left out because unverified; synthetic development winner not an independent confirmation; negative screw result retained.

Strongest result: real model runs on the protected hosted UI with recorded-score guard and green hosted CI.
Weakest gap: known misses and untested physical capture path.
Next upgrade: locked pre-registered KolektorSDD2 check; do not tune on it.
