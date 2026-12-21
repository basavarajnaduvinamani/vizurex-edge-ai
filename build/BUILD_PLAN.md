# VisureX build plan (for Codex)

**Source of truth:** `visurex-platform-plan/FINAL_PLAN.md` (product) and `DESIGN_SYSTEM.md` (look). This file turns them into 28 strictly sequential task cards (`tasks/T-01.md` … `T-28.md`). Each card is one Codex session (1–3 h) and leaves `main` green.

**What changes from FINAL_PLAN §9:** the order only. The manual core loop (sign in → part → lot → pieces → decision → register) goes live as a **public demo** in P2, before any camera work. Nothing in the plan's rules changes: advisor not judge, no Auto state, green or red only on a person's call, critical parts never get a pass cue.

## 1. Two modes, one codebase

| | **Plant mode** (`VISUREX_MODE=plant`) | **Demo mode** (`VISUREX_MODE=demo`) |
|---|---|---|
| Where | i5 + GTX 1650 PC, Windows service, LAN only | Render free web service at `visualx.demo.vrsl.in` |
| Data | Real plant, SQLite WAL on disk, nightly backup | Seeded sample plant, SQLite on ephemeral disk, reset nightly |
| Scoring | `GpuWorkerEngine`: server captures with OpenCV, GPU worker scores | `BrowserOnnxEngine`: the visitor's browser runs the existing DINOv2 ONNX encoder (`deploy/onboarding`); the server only records and maps to a tag |
| Images | Content-addressed store, retention rules | Only the generated sample images shipped with the demo pack. Visitor photos never leave the browser |
| Sign-in | PIN per person | Same PIN screen; demo PINs printed on the tiles |
| Guards | Refuses non-LAN hosts (reuse `backend/network.py`), refuses client-side scores, never seeds | Refuses GPU engine and real uploads, shows a "Demo: sample data, resets nightly" band |

Mode is read once at start-up (`app/visurex_app/settings.py`). `test_plant_mode_never_seeds` and `test_plant_rejects_client_scores` keep the two apart.

### Scoring-engine interface (built in T-12)

```python
class ScoringEngine(Protocol):
    name: str                                   # "browser-onnx" | "gpu-worker" | "fake"
    def status(self, recipe: Recipe) -> EngineStatus          # ready | warming | off(reason)
    def score(self, req: ScoreRequest) -> RawScore            # never returns a tag

ScoreRequest = (recipe_id, recipe_version, view_id, capture: bytes | None,
                client_result: ClientScore | None)            # exactly one of the two
RawScore = (score: float | None, patch_map: list[float] | None, quality: Quality,
            model_sha256, engine, latency_ms, trust: "server" | "client")
tag_for(raw: RawScore, recipe: Recipe, part: Part) -> Tag     # one shared rule, app/visurex_app/scoring/tags.py
```

- **Tag rule (single source):** quality failed → *Retake* (reason in words); score ≥ `recipe.likely_threshold` → *Look here (likely)*; score ≥ `recipe.threshold` (frozen calibration p99) → *Look here*; else *Looks normal*. Critical part → banner *Check fully*, never a pass cue. Shadowing / Your call first → tag stored hidden. `static/tags.mjs` mirrors the rule for instant display; both are tested against one fixture file `app/tests/fixtures/tag_cases.json`. The server's tag is the one stored.
- **BrowserOnnxEngine** (demo): the browser runs `dinov2-vits14.onnx` + `score.onnx` (same graphs as `scripts/prepare_onboarding.py`) against a precomputed reference bank, runs `qualityFromGray` from `deploy/onboarding/core.mjs`, and posts `ClientScore`. The engine checks `model_sha256`, `recipe_version`, finite score and patch-map length (256), and returns `trust="client"`. Plant mode rejects it.
- **GpuWorkerEngine** (plant): a separate worker process owns CUDA. It loads recipes from the registry, which generalises `backend/engine.py`. The worker runs DINOv2 kNN (`KShotPatchNN` with a new `device` argument) or PatchCore, fp32. It uses `backend/quality.py` as the Retake authority and logs p95 pedal-to-tag latency. If the GPU is missing or p95 > 1.5 s, the status is `off("AI off: check by hand")`. It never falls back silently to CPU.
- **FakeEngine:** deterministic scores from the fixture file. CI and every Playwright test use it, so no test needs the 88 MB model.

## 2. Demo hosting decision

**Choice: Render free web service, Python native runtime, `rootDir: app`, Blueprint `render.yaml` at the repo root.** The co-grader already runs there, so the owner knows the dashboard.

| Option | Custom domain + TLS free | Long-running FastAPI + SQLite | Verdict |
|---|---|---|---|
| **Render free** | Yes (CNAME, managed cert) | Yes, 512 MB, ephemeral disk (a feature: reset on restart) | **Pick** |
| Vercel (hosts the current onboarding demo) | Yes | No: serverless, no process or SQLite | Static parts only |
| Hugging Face Spaces | Paid tier only | Yes | No domain |
| Fly.io / Railway / Koyeb | Trial credit or card-gated; limits change often | Yes | Not "free" enough to rely on |
| Cloudflare Pages + Workers | Yes | Would need a JS rewrite of the backend | Two codebases |

**Known costs, stated on the demo's About page:**
- **Cold start:** the service sleeps after about 15 min idle, and the first visit can take 30–60 s. The owner opens the URL 2 minutes before a meeting. An external uptime ping is possible but is the owner's call; it is not built.
- **Model download:** about 88 MB on a visitor's first Bench visit. It is served same-origin with `Cache-Control: immutable` and a progress line ("Loading the checker, 88 MB, once per browser"). The free bandwidth allowance (check Render's current limit) covers roughly a thousand first-time visitors a month.
- **750 instance-hours a month** fits one always-on service.

**Owner actions (not Codex):** create the Render service from the Blueprint, add the custom domain, and add a DNS CNAME `visualx.demo` → `<service>.onrender.com` at the `vrsl.in` DNS host. Confirm the spelling: the product is *VisureX*, the requested host is *visualx*. The host is an env var (`VISUREX_PUBLIC_HOST`), so changing it costs nothing.

**Demo assets.** The ONNX files and the reference banks are not in git (models are gitignored). T-13 builds a **demo pack** on the owner's laptop and uploads it as a GitHub Release asset. The pack holds the generated sample images (224×224, so the browser and Python agree with no resizing), bank `.f32` files, frozen thresholds and the two ONNX graphs. `app/demo_assets.lock.json` pins its URL and sha256, and the Render build fetches and verifies it.

**Demo images.** The default is generated parts only: the washer `drawing()` from `deploy/public_demo/app.py`, plus a generated bracket and a generated bushing. An optional MVTec-derived part (CC BY-NC-SA 4.0, non-commercial, attributed on `/about`) stays behind `VISUREX_DEMO_MVTEC=1` and is off by default.

**Nightly reset.** Render free has no cron, so the reset is lazy: middleware compares `demo_meta.seeded_on` with today's date in Asia/Kolkata and reseeds on the first request of a new day. A restart reseeds too, because the disk is ephemeral. The reset is atomic: a fresh database file is built, then swapped in.

## 3. Repository layout (new code only under `app/`)

```
app/pyproject.toml   app/package.json   app/playwright.config.mjs   app/BUILD_LOG.md
app/visurex_app/     settings, main (create_app), db, migrations, audit, auth/, domain/,
                     scoring/, capture/, routes/, templates/, static/, demo/, i18n/
app/tests/           pytest (unit + TestClient)          app/e2e/   Playwright (*.spec.mjs)
app/scripts/         backup.py, restore.ps1, build_demo_pack.py, fetch_demo_assets.py, install_service.ps1
app/docs/            DESIGN_SYSTEM.md (dropped in by the brain), OPERATIONS.md
.github/workflows/app-checks.yml     render.yaml (repo root)
```

**Do not edit:** `src/`, `backend/`, `deploy/`, `scripts/`, `.github/workflows/software-checks.yml`. There are two exceptions, both named on their cards: T-14 adds an optional `device` argument (default stays CPU) to `src/visurex_fewshot/detector.py` and `src/patchcore`, and `app/` may **import** `backend.quality`, `backend.network` and `backend.bundles` with the repo root on `sys.path`. Co-grader code is copied in with a header comment naming its source file, never imported.

## 4. How every task runs (applies to all cards)

1. Branch `build/T-XX` from the latest `main`. Read the card, then the files listed under *Context*.
2. Make every check pass locally: `python -m pytest app/tests -q`, `npm --prefix app test` (node unit tests), `npm --prefix app run e2e` (Playwright, FakeEngine, demo mode). CI runs the same commands on `ubuntu-latest`, plus pytest on `windows-latest`.
3. Merge only when CI is green. If a step needs the owner (DNS, Render, GPU, camera), finish everything else, add a `skip` marker carrying the reason, and say so in the report.
4. **Report back:** append one block to `app/BUILD_LOG.md` (card ID, date, what shipped, test names and their results, screenshots under `app/e2e/screens/T-XX/`, deviations, open questions). Put the same text in the PR description. The brain reads `BUILD_LOG.md` before writing the next instruction.
5. UI copy comes from FINAL_PLAN wording: plain words, no "AI score", "anomaly" or "confidence" on screens, no plant or person names. Inspectors never see a number.
6. No new runtime dependency without listing it in the report. Allowed: fastapi, uvicorn, jinja2, itsdangerous, python-multipart, openpyxl, pillow, numpy, onnxruntime (pack builder only). Plant extras: opencv-python, torch per `requirements-plant-gpu-lock.txt`.

## 5. Phases

### P0: Scaffold and CI (T-01, T-02) · maps to Jan wk 1 (pre-work)
**Goal:** an empty but styled app that boots in both modes, with CI guarding it.
**Exit (automated):** `test_healthz`, `test_mode_from_env`, `test_plant_refuses_public_host`, `e2e/smoke.spec.mjs` (page loads, Plex font, tokens applied, no console errors), and `app-checks.yml` green on ubuntu and windows.
**Exit (human, local):** `python -m visurex_app serve --mode demo` opens a paper-coloured page with the VisureX header and the demo band.
**Tasks:** T-01 app scaffold, settings, CLI, CI → T-02 base layout, tokens, fonts, Playwright harness.

### P1: Data model, PIN sign-in, CSV import, manual lot loop, register (T-03 → T-09) · Jan wk 1–2
**Goal:** the paper lot book replaced end to end, by hand, with no camera.
**Exit (automated):** `test_migrations_idempotent`, `test_audit_append_only`, `test_every_table_has_plant_id`, `test_pin_lockout`, `test_lead_pin_required_for_reject`, `test_csv_import_180_parts`, `test_lot_rule`, `test_decision_blocked_by_pending`, `test_piece_commit_resume`, `test_register_xlsx_columns`, `test_entered_after_marked`, `test_restore_roundtrip`, and Playwright `signin.spec`, `bench_manual_lot.spec`, `register.spec`.
**Exit (human, local):** import a 180-row CSV, run a 32-piece lot with the Space key as the pedal, record 2 defects, see "2 defects, 1 allowed: the plan says sort this lot", hold it with a lead PIN, and see the row in the register and in the Excel file.
**Tasks:** T-03 database and migrations → T-04 PIN sign-in and roles → T-05 parts, CSV import, Today first run → T-06 Bench Lot mode (manual) → T-07 Lot decision → T-08 register and export → T-09 backup and restore.

### P2: Public demo live on the custom domain (T-10, T-11) · end of Jan wk 2
**Goal:** anyone with the link can run the manual loop on a sample plant.
**Exit (automated):** `test_demo_seed_deterministic`, `test_demo_reset_on_new_day`, `test_demo_rejects_uploads`, `test_plant_mode_never_seeds`, `test_security_headers`, `e2e/demo_tour.spec.mjs`, and the scheduled `demo-live.yml` workflow (smoke test against `https://visualx.demo.vrsl.in/healthz` and the sign-in page).
**Exit (human, on the live demo):** the URL loads over HTTPS on the custom domain. The welcome page explains the demo in three lines. Signing in as "Asha (inspector, PIN 1111)" and running a lot of the sample washer works. Data changed today is gone tomorrow. `/about` lists sample-image sources and licences.
**Tasks:** T-10 demo mode, seed and reset → T-11 deploy (Render Blueprint, headers, welcome and about pages, live smoke).

### P3: Station, capture, bench tags, scoring engine (T-12 → T-16) · Jan wk 2–3
**Goal:** the three hang tags work, scored in the browser on the demo and on the GPU on the plant box.
**Exit (automated):** `test_tag_rule_fixtures` plus node `tags.test.mjs` (parity), `test_recipe_immutable`, `test_plant_rejects_client_scores`, `test_demo_pack_hashes`, `test_device_param_defaults_cpu`, `test_worker_off_when_over_budget`, `test_replacement_rule`, `test_config_hash_suspends`, `test_pedal_does_not_advance_on_look_here`, `test_changeover_blocks_wrong_jig`, and Playwright `bench_tags.spec`, `station.spec`.
**Exit (human, live demo):** on the Bench, the sample bracket shows *Looks normal* (steel band, soft click), a missing-hole piece shows amber *Look here* with a circle, and the dark sample shows *Retake* with a reason. Pressing the pedal on *Look here* buzzes and does not advance. **On the plant PC (developer):** p95 pedal-to-tag ≤ 1.5 s logged, or a fallback named.
**Tasks:** T-12 engine interface, tag rule, recipes → T-13 browser ONNX engine and demo pack → T-14 GPU worker and recipe registry → T-15 Station screen, capture, re-placement test → T-16 bench tags, flag check, changeover gate.

### P4: Collect, shadow, settle, qualification evidence (T-17 → T-19) · Jan wk 4 – Mar
**Goal:** a check can earn *Assisting* only through counted evidence.
**Exit (automated):** `test_split_no_leakage`, `test_threshold_frozen_from_calibration_only`, `test_shadow_tag_hidden`, `test_settle_caps_and_carryover`, `test_clopper_pearson_table`, `test_qualification_unlocks_at_29_59`, `test_no_self_approval`, `test_critical_needs_owner_cosign`, `test_blind_rate_about_10pct`, and Playwright `shadow_settle.spec`, `evidence.spec`.
**Exit (human, live demo):** the sample washer's Evidence tab shows "Defect pieces 29 of 29, good 59 of 59", the bounds, the lot simulation, and the on-screen 5–8% warning. A seeded "bracket" part sits in Shadowing with "needs 12 more defect pieces". The Settle queue shows "x of 15".
**Tasks:** T-17 Collect mode and splits → T-18 Shadow, Settle queue, nightly replay → T-19 Evidence tab, sign-off, Assisting, seeds.

### P5: Sort, NCR, rework, handover, suspension (T-20 → T-23) · Feb (the plant uses these before Assisting goes live)
**Goal:** a failed lot is sorted, raised as an NCR, re-inspected and closed, and the AI turns itself off when the bench drifts.
**Exit (automated):** Playwright `bench_sort_ncr.spec`, `test_ncr_closes_on_reinspection`, `test_ncr_fields_suggested_until_confirmed`, `test_handover_two_pins`, `test_golden_skip_suspends`, `test_suspension_triggers` (parametrised over all 7 triggers in FINAL_PLAN §6.9), `test_requalification`. **Guard:** `test_assist_requires_golden` (Assisting refuses to run in plant mode until a golden check passes).
**Exit (human, live demo):** the held sample lot goes to sort. The NCR draft shows "suggested" fields. A re-inspection lot closes the NCR by itself. The handover screen signs out and accepts.
**Tasks:** T-20 Manual sort mode → T-21 NCR, rework lot, phone evidence photo → T-22 handover → T-23 golden check, suspension, re-qualification.

### P6: Reports, audit pack, practice, languages, hardening (T-24 → T-28) · Apr – May
**Goal:** the owner's Monday page, one-click audit pack, training records, Kannada and Hindi bench strings, and an installable, recoverable plant box.
**Exit (automated):** `test_weekly_page_labels_measured`, `test_no_rankings_anywhere`, `test_audit_pack_contents`, `test_practice_never_counts`, `test_practice_signoff_rule`, `test_kannada_strings_complete`, `test_hindi_strings_complete`, `test_update_rollback`, `test_image_retention`, and the full Playwright suite plus `print_audit.spec` (print-media screenshot).
**Exit (human, live demo):** print the weekly page and an audit pack to PDF from the browser, switch the bench to ಕನ್ನಡ, and run a 20-piece practice. **Plant:** install as a service, update, roll back, restore.
**Tasks:** T-24 weekly page, time card, shift card → T-25 audit pack → T-26 Practice and First week mode → T-27 languages → T-28 hardening.

## 6. Dependencies the brain watches

- **Owner/developer-only steps:** Render and DNS (T-11); the GPU lock file and the CUDA driver note (T-14); the camera model and serial (T-15); the demo-pack upload (T-13, needs the local DINOv2 weights fingerprinted in `artifacts/finish-fewshot/model-intake.json`); the real stopwatch baseline (T-24 reads it as data).
- **Plant go-live of P1 does not wait for P2–P6.** After T-09 the plant box can record real lots (paper in parallel for 20 lots, per FINAL_PLAN §9). Plant installs before T-28 use `app/scripts/start_plant.ps1` from T-09.
- **Risk:** if T-13 parity fails (browser vs Python score differ by more than 1e-3), the demo keeps the manual loop and tags show "AI off: check by hand". The demo never fakes a tag.
