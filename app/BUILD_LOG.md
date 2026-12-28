# VisureX app build log

## T-01

Added the installable entry point and separate demo and plant boot modes. The demo delegates to the existing simulator, and plant mode starts with health and the shared private network policy. Plant routes will be added by later cards.

## T-02

Moved the application layout and local assets into the package. Demo and plant share a base template. The compact sample indicator follows UI_CLEANUP. Added Playwright 1.51.1 and an Ubuntu browser check.

## T-03

Schema version 1 as emitted from SQLite after running the migration CLI.

```sql
CREATE TABLE user (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, name TEXT NOT NULL,
            photo_sha TEXT, role TEXT NOT NULL CHECK (role IN ('inspector','senior','lead','owner','setup')),
            pin_hash TEXT NOT NULL, lead_pin_hash TEXT, failed_tries INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT, active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
            UNIQUE (plant_id,id)
        );
CREATE TABLE part (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_no TEXT NOT NULL,
            name TEXT NOT NULL, customer TEXT, drawing_rev TEXT,
            critical INTEGER NOT NULL DEFAULT 0 CHECK (critical IN (0,1)),
            plan_kind TEXT NOT NULL CHECK (plan_kind IN ('sample','all')),
            sample_n INTEGER, accept_ac INTEGER,
            status TEXT NOT NULL DEFAULT 'manual', status_reason TEXT,
            UNIQUE (plant_id,part_no), UNIQUE (plant_id,id)
        );
CREATE TABLE part_check (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, part_id INTEGER NOT NULL,
            name TEXT NOT NULL, defect_type TEXT, method TEXT NOT NULL CHECK (method IN ('camera','eye','gauge')),
            critical INTEGER NOT NULL DEFAULT 0 CHECK (critical IN (0,1)),
            FOREIGN KEY (plant_id,part_id) REFERENCES part (plant_id,id)
        );
CREATE TABLE lot (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_no TEXT NOT NULL,
            part_id INTEGER NOT NULL, qty INTEGER NOT NULL CHECK (qty > 0), supplier TEXT,
            kind TEXT NOT NULL CHECK (kind IN ('incoming','production','reinspection')),
            linked_ncr_id INTEGER, status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','held','decided','reopened')),
            entered_after INTEGER NOT NULL DEFAULT 0 CHECK (entered_after IN (0,1)),
            UNIQUE (plant_id,lot_no), UNIQUE (plant_id,id),
            FOREIGN KEY (plant_id,part_id) REFERENCES part (plant_id,id)
        );
CREATE TABLE piece (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_id INTEGER NOT NULL,
            seq INTEGER NOT NULL CHECK (seq > 0),
            call TEXT NOT NULL CHECK (call IN ('okay','glanced','defect','unsure')),
            defect_type TEXT, seconds REAL CHECK (seconds >= 0),
            blind INTEGER NOT NULL DEFAULT 0 CHECK (blind IN (0,1)),
            seed INTEGER NOT NULL DEFAULT 0 CHECK (seed IN (0,1)),
            entered_after INTEGER NOT NULL DEFAULT 0 CHECK (entered_after IN (0,1)), undone_reason TEXT,
            UNIQUE (plant_id,lot_id,seq),
            FOREIGN KEY (plant_id,lot_id) REFERENCES lot (plant_id,id)
        );
CREATE TABLE lot_decision (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, lot_id INTEGER NOT NULL,
            outcome TEXT NOT NULL CHECK (outcome IN ('accept','reject','hold','reopen')),
            reason TEXT, decided_by INTEGER NOT NULL,
            lead_pin_used INTEGER NOT NULL DEFAULT 0 CHECK (lead_pin_used IN (0,1)),
            FOREIGN KEY (plant_id,lot_id) REFERENCES lot (plant_id,id),
            FOREIGN KEY (plant_id,decided_by) REFERENCES user (plant_id,id)
        );
CREATE TABLE audit (
            id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL, at TEXT NOT NULL,
            user_id INTEGER, action TEXT NOT NULL, entity TEXT NOT NULL,
            entity_id INTEGER, detail_json TEXT NOT NULL,
            FOREIGN KEY (plant_id,user_id) REFERENCES user (plant_id,id)
        );
CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit
            BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit
            BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TABLE demo_meta (
            plant_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            PRIMARY KEY (plant_id,key)
        );
```

## T-04

Added the plant PIN workflow, separately signed plant sessions, role gates, local user administration, and the idle switch. The public sample workspace retains its existing role chooser.

## T-05

Added the plant parts workspace, atomic CSV import, check editor, and the lead's first-run checklist. The CSV fixture contains fictional parts.

## T-06

Added the persistent plant bench, barcode-style lot scan, sample count, pedal input, defect cards and undo records. The browser run reopened a five-piece lot and completed the prescribed 32-piece sample.

## T-07

Added the plant lot decision, lead PIN confirmation, recorded reopening and waiting-tray resolution.

## T-08

Added the plant register, Excel and CSV exports, paper-entry provenance and the paper reconciliation counter.

## T-09

Added online backup snapshots, offline verified restore, a plant server lock, PowerShell operations helpers and a restore drill record.

## T-10

Added deterministic demo fixtures, generated sample images, daily demo epochs, sample-only imports and a write-rate guard.

## T-11

Prepared the existing Vercel project candidate with welcome, health, headers and a live check workflow. Production promotion is gated on the rest of the full run.

## T-12

Added the scoring protocol, deterministic fake engine, shared tag cases and immutable approved recipes.

## T-13

Built and locally verified the generated ONNX pack and the browser-only sample check. Kept the release URL empty pending the owner upload.

## T-14

Added the spawn-isolated plant scoring worker, manifest verification, device-aware nearest-neighbour evaluation and the replay command.

## T-15

Added plant station profiles, server-side preview, content-addressed JPEG storage, camera drift suspension and the re-placement rule and trial record.

## T-16

Added a plant capture and tag path, changeover checks, pedal enforcement and flagged-piece decision protection. Verified against stored fixture advice.

## T-B11

Results: pre-registered screw miss as a result card at the top; threshold explorer, per-defect-type recall and latency card that appear when their experiment files exist; misses gallery from the demo pack. Try it: KolektorSDD2 tab from static/demo/ksdd2/, and the in-browser live run (self-hosted onnxruntime-web, WebGPU then WASM) gated on parity.json. Fixture site (e2e/fixture_site.py) shows every part with data present.

## T-B12

Reviewer panel fixes: every number links to its source (new /sources page lists every results.json key with its file at commit, or its rule or formula); one trust ladder (Manual › Collecting › Shadowing › Assisting) on Overview, Try it and Evidence; Evidence explains 29/29 and 0/59 with generated Clopper-Pearson bounds; pre-registered card names its model and run commit; honest exploratory caveat; Try it step 5 is blind until the inspector decides (server param, works without JS); phone stepper labelled; square step-5 frame; near miss on the Overview hero; conveyor drawing cleaned; empty "Published, not ours" removed. Playwright checks sourced numbers and 390 px width on every route.

## T-B13

Reviewer panel round 2. Try it step 5 is a real blind check: pieces p1..pN in a fixed seeded order that mixes good and defective and differs from step 3; images under opaque URLs (/try/img/<piece>/<kind>); old ?sample= links redirect to their piece; no defect name, file name or defect count in the markup before a decision. Decisions persist in the query string (d=, one letter per piece, works without JS), each reveal shows "VisureX: true catch / miss / correct pass / false alarm" and "You: right call / wrong call" separately, and after the last piece a tally (You x/N correct · VisureX y/N) carries the misses line. One checks vocabulary (SCREW_CHECKS, the five MVTec screw defect types) on step 1 and Evidence; step 4 table header "Status"; hero stamp "run 11058928" links to its /sources row; Try it header Next hidden on steps 1-4; /sources tables use one fixed column grid; SVG favicon (also at /favicon.ico).

## T-B14

No exit to the old look in the hosted build (VERCEL or VISUREX_HOSTED=1): every old demo route 302s (register, part, bench to Try it step 1; everything else to the overview), 404/403/400/500 render a branded page in the reviewer look, the Evidence "Enter as reviewer" form and every /classic and single-photo link are gone, and the classic page is no longer staged for Vercel; a Playwright crawl (depth 4, about 260 pages) checks every reached page. Live run: the live score is held to the exported model's recorded score for that image (parity.json); past the 0.001 bar the card warns and keeps the replay; the parity line names the six recorded images; uploads get no recorded comparison. Live heatmap: bilinear upsample, inferno (the recorded overlays' palette), up to 45% alpha with a soft edge. Upload: drop zone (drag and drop, click, keyboard) with a type and size hint. Caveats: one strip per section plus an EXP marker on each exploratory number. Phone: secondary Results tables behind "Show table", step-5 pieces in three columns. Try it step 5 "Pick any test image" appears when static/demo/<part>/testset/testset.json exists (screw, KolektorSDD2): paged blind grid under opaque ids in a seeded shuffled order, same decision, reveal and running tally, live run on screw. Screenshots: build/reports/shots/T-B14 (app/scripts/shots_t_b14.mjs).

## T-B15

Finish polish, all 40 audit items. Head: meta description per page (Try it per task), og:title/description/url/type, og:image 1200x630 (static/og.png, rendered by scripts/build_brand_assets.mjs from the real thread_top overlay, wordmark and the site tagline), twitter summary_large_image, theme-color, SVG + 32 px PNG favicon, 180 px apple-touch-icon, manifest.webmanifest. Fonts: Barlow 400/600/condensed preloaded, fallback faces sized with size-adjust and ascent/descent overrides; CLS measured 0 on Try it step 5 at 1440 and 390 (budget 0.05 in the browser test). Try it: "Task n of 5", a page title per task (also after htmx swaps, static/reviewer/try.mjs), focus to the task heading or revealed label after a swap, piece picker as a radio group with roving tabindex and arrow keys, phone verdict scrolled into view after a pick, Pick/Tap by pointer type, Next: Evidence secondary until all pieces are decided, step 4 numeric columns right-aligned, one Status weight, inset frame on the current rung, no square on the Replay chip, tighter checks grid. Copy: curly quotes, AUROC to 3 decimals (generator), "448 px · k=16", "29 of 29" in prose, "26 Dec 2026", "from January 2027", no zero-padded numbering, heat key "low … high". Layout and a11y: text-wrap, tabular figures, file paths uncased, contrast (small text off --faint, EXP marker, SVG labels), inset footer rule and wrapping footers, staggered "On one scale" labels, focusable scroll regions, valid Evidence dl, external links rel=noopener with an arrow, 404 in nav order with a sticky footer, 44 px rows on /sources, print stylesheet; axe reports 0 serious/critical on every reviewer page at both widths. Images: 160 px thumbnails and 1024 px srcset copies (scripts/build_thumbs.py). Serving: gzip for text, /static Cache-Control immutable for ?v= assets and fonts (app and vercel.json). Screenshots: build/reports/shots/T-B15 (app/scripts/shots_t_b15.mjs) and the OG image.

## T-B18

Reviewer panel round 3. /sampling: three OC curves, each explained in one line (perfect inspection; every VisureX flag counted as a reject, no inspector review, p·r + (1 − p)·f; VisureX flags and the inspector reviews them, false alarms cleared and misses escaping, p·r), in the plan summary and the table too; "100%" instead of "1 in 1"; a phone chart of its own (viewBox 360×340, over 300 px tall at 390, 13 px ticks); Table II-A in a sideways-scroll wrapper (min-width 640 px, tabindex 0, scroll hint, edge shadows). Home footer names MVTec AD, KolektorSDD2 and VisA (smoke run), each linked to its source. Results: sticky "On this page" contents (desktop side rail, phone chip row; current section marked by static/reviewer/toc.mjs; scroll-margin on anchors); VisA per-category table, latency table and threshold explorer folded into details whose summary carries the headline number; the pre-registered card lists every seed (56 (median), 67, 48 of 119; new prereg.seed.* keys from confirmatory.csv). Phone nav: "Results" as the phone label (full name kept for assistive tech), all five links fit at 390; if they overflow, static/reviewer/nav.mjs scrolls the current link into view and fades the cut edge. Inspection record: "Model stamp" column (ViT-S/14 · 448 px · k=16 (run 11058928)). Evidence simulator: one computed line under a pass chance below 1%. Screenshots: build/reports/shots/T-B18 (app/scripts/shots_t_b18.mjs).
