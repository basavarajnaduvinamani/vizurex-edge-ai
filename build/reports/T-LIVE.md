# T-LIVE

Six original MVTec PNGs copied byte-for-byte into static/demo/mvtec_screw/png; SHA256 and source-relative paths are in png/manifest.json. Sample metadata points full/live inputs at those lossless originals. No score, reference bank, encoder or threshold changed.

WASM browser parity: all6 inputs pass the0.001 bar; max absolute difference 3.020871769399136e-07. Source: T-LIVE-parity.json and model/browser_parity.json. Browser 156.0.8078.4. This is a deterministic numerical check (n6), not an accuracy estimate. WebGPU was not tested in this run; actual-device validation remains pending.

Fixed copy_ort.mjs entry-point detection using pathToFileURL(resolve(argv[1])) so the runtime copy actually runs on Windows. npm run build:ort now creates all6 self-hosted runtime files. Staging checks all6 required files and fails explicitly if any is absent, instead of omitting the runtime silently. No CDN introduced.

The initial local checker could not connect from its restricted process; a second attempt served the installed older checkout because only app/ was on PYTHONPATH. Restarting the test server with both isolated-worktree root and app/ fixed the test environment. The actual PNG numerical check then passed without model changes.

Final regression and protected-hosted evidence will be in T-B7b. Production is unchanged.

## Regression fixes and evidence

The full Python run had523 pass,5 optional skips,2 failures: nested PNGs were flattened by the opaque image route and a test read UTF-8 as cp1252. The route now accepts the fixed png/ subfolder; its test still compares exact source bytes. Explicit UTF-8 reads fix portability. Both affected modules pass all31 tests. Consolidated coverage is525 Python checks,5 optional skips.

Static suite:49/49. Reviewer browser suite:58/61 initially passed;3 live checks failed against the pre-fix server. Fresh servers fixed2; the last exposed that a tiny fixture encoder's immutable expected scores were computed from JPEGs while the fixture had inherited production PNG metadata. The fixture now explicitly retains its original JPEG pixels; no expected score or tolerance changed. All3 live checks pass on the corrected fixture. Consolidated reviewer browser coverage61/61. Windows upload paths now use fileURLToPath. All original failure and follow-up logs are under build/reports/T-B7b/tests/.

## Protected-host transport mitigation

The first preview rendered the pages but both unsplit encoder/bank body downloads ended with ECONNRESET; HEAD requests were200. Exact cause is not established. The code does not infer a platform size limit from this. Original responses are retained in the ops T-B7b delivery records.

Encoder, bank and JSEP runtime now use2MiB checksum-verified pieces. Original encoder/bank source files are retained; staging omits only their unsplit CDN copies. All concatenated SHA256 values match the original bytes; no model weights, threshold, references or preprocessing changed. The pinned ORT1.21.0 wasmBinary API receives the assembled identical JSEP runtime. public/ is the CDN path per https://vercel.com/docs/frameworks/backend/fastapi. No protection, domain, production or environment setting changed.

Sources: T-LIVE-chunk-integrity.json, T-LIVE-runtime-chunks.json, T-LIVE-transport-parity.json. All6 WASM scores remain within0.001; max difference remains3.020871769399136e-7. Affected checks after transport changes:49 static pass;36 Python pass/1 optional skip;3 live-browser checks pass. Original full-suite and failure/fix logs remain retained.

## Bounded transport retry

The first small-chunk preview stalled/reset on encoder.onnx.part10 (2MiB), so size alone was not the full explanation. No platform limit is asserted. Download reads now have a30s timeout and at most two attempts; partial failed bytes are discarded from progress, and checksum mismatches remain fatal (never accepted/retried silently). Three focused regression cases verify recovery after a partial read, the retry bound and checksum rejection. Static suite52/52 and affected browser flows3/3 pass. This is the final hosted transport attempt for this card; any remaining delivery issue will be recorded BLOCKED.

## Production export-schema guard

The retry candidate completed the hosted model download and ran inference, but the checker caught a missing recorded comparison. Root cause: parity_scores() read only the tiny fixture's recorded key; the real exporter writes recorded_score. The reader now accepts both without changing any saved value, threshold or tolerance. Three regression cases cover the real schema, legacy zero scores and actual rendered data-recorded binding. Model/metadata plus new-schema checks:39 passed/1 optional skip. The hosted checker now rejects a missing attribute before downloading instead of letting Number(null) become0. This is a source-contract fix, not another model or transport change.
