# VisureX platform plan (final)

**Executive summary**
1. VisureX replaces the paper lot book for all ~180 parts, with first lots paperless by end of January week 2, on one on-site PC, with no internet and no recurring software cost.
2. The detector only gives advice: *Looks normal*, *Look here* or *Retake*. A person makes every call, and green or red appear only on calls a person made.
3. The bench is proven before the model is: a re-placement test in January, and a golden check every shift.
4. A check earns *Assisting* only with ≥29 defective and ≥59 good fresh pieces and strict bounds. We expect 0–3 checks to qualify by May, and Manual is a respected outcome.
5. From February, failed lots are sorted, NCRs raised and rework re-inspected in the system. From April, one PDF audit pack answers a customer visit.
6. One developer plus Codex builds it, Jan–May 2027; every monthly gate has a named automated test.

## Day in the life: one lot, from arrival to closed record

**07:50.** A lot of 2,000 brackets arrives; the "missing hole" check is *Assisting*. The inspector taps their name tile and enters a PIN. **Station check** opens: golden good piece, pedal, golden defect piece, pedal. 60 s. Pass: AI is on for this bench today.

**08:05.** They scan the lot card. The screen says "Check 32, allow 1" and shows a picture of the right jig. They scan the jig barcode; the first-piece framing check passes. Then: place, pedal, glance. A steel *Looks normal* tag with one soft click means "glance and go". The pedal records *Glanced: no issue*. Piece 9 gets the **Your call first** banner, so they label it before any tag shows. Piece 14 shows amber *Look here* with a circle on the photo. The flag check puts the circled spot beside the same spot on a good reference, with limit samples. They tap **Defect** and the hole picture card. The defect photo slides into the lot strip. Piece 27 is a second defect.

**08:20. Lot decision:** "2 defects, 1 allowed: the plan says sort this lot." Rejecting needs a lead, so the lot goes on hold.

**08:30.** The **QA lead**'s Today screen shows the hold and "Settle queue: 6 of 15". They check the two defect photos, enter their 6-digit PIN and tap **Send to sort**. In the same sitting they settle six disagreements, batched by part, before 08:45.

**09:00–11:30.** Any bench picks up the sort. It is pedal-only, with Good / Defect / Unsure counters. The Unsure pieces go to the lead. When the sort ends, the NCR draft appears with quantities, photos, supplier and recipe version, each marked "suggested". The lead confirms the fields and submits.

**Next day.** Reworked pieces come back as a linked **re-inspection lot** and are checked 100%. Once that lot is decided, the NCR closes by itself. The register row now shows the lot, the sort, the NCR and the closure, all linked.

**End of shift.** The inspector's card reads "6 lots, 3 flags caught". It has no ranking. The outgoing senior inspector signs the handover by PIN, and the incoming one accepts it.

**Monday.** The **owner** reads one printed page: lots recorded, inspector minutes per lot against the January baseline (measured, dated), the bracket check "proven on this bench since 4 Mar", the checks refused and why, and NCRs by age. If a customer asks about this lot, the lead prints the audit pack in one click.

## 1. Product

**Pitch:** *The QC bench's lot book, with a second pair of eyes that has to earn its place.*

Every part starts as **Manual**: scan a lot card, record findings with a pedal and picture cards, and the decision, register, NCR and audit pack fill themselves in. On a fixed bench, one check at a time can move **Collecting → Shadowing → Assisting** (§6.4). If nothing qualifies, the plant still has an audit-proof paperless lot book.

## 2. Roles

| Role | Does | Never |
|---|---|---|
| **Inspector** (~25) | Station check, lots, sorts, confirms flags, blind labels, practice | Change recipes or thresholds; decide a failed lot |
| **Senior inspector** (2–3, signed off per part) | Settles routine disagreements; signs and accepts handover | Approve recipes |
| **QA lead** | Registers parts, qualifies, decides held and failed lots, owns NCRs, places seeds | Edit a decided lot without a re-open record; approve their own recipe |
| **Owner** | Reads the weekly page and audit packs. Co-signs qualification (always for critical checks), and is **second signer whenever only one lead exists** | Inspect |
| **Setup** (the developer) | Installs, updates, restores, station health | Label or sign |

## 3. What it looks like

**Design language.** Keep the quality-paperwork look of `docs/archive/DESIGN_PLAN.md` and `deploy/onboarding/style.css` (record paper, graphite ink, ballpoint-blue actions, IBM Plex). Leads get dense tables; inspectors never see one.

**The hang tag** (the existing `.decision-slip`, readable at 2 m). There are three core tags, each with its own colour, shape and sound:

| Tag | Look | Sound | Meaning |
|---|---|---|---|
| **Looks normal** | Steel band, open circle | One soft click | "Camera saw nothing. Glance and go." Never green, never "Good". |
| **Look here** | Amber band, outlined triangle, circle on the photo | Two rising tones | Check the circled area. *Likely* = **filled amber triangle with a thicker border**, never red. |
| **Retake** | **Charcoal with a white hatch**, dashed square | Low buzz | Photo not usable. The reason is given in words. |

**Banners above the tag** (not tags): *Check fully* (critical part; any flag only says where to look first), *Your call first* (blind piece: label before any tag), *AI off: check by hand*. Green appears only on something a person confirmed ("Lot accepted by …"), and red only on a Defect a person confirmed. Volume is set per bench. A 2 m colour-blind test runs in January.

**Part status tag:** *Manual · Collecting · Shadowing · Assisting · Suspended*, with a reason in words ("needs 12 more defect pieces"). Manual is calm, not a failure.

**Bench (1920×1080 kiosk).** Live photo and tag ~70% of the screen, good reference beside them, strip "17 of 32 · defects 1 of 1 allowed", ≥64 px buttons, no menu. **Input:** USB pedal (Space), barcode scanner, gloved touch. The Looks-normal loop is pedal-only; dismissing a flag needs a touch. Pressing the pedal on *Look here* or *Retake* does not advance: a short buzz and "Check the circled spot first" (or "Take the photo again").

**Language.** Icon-first buttons and defect picture cards from day 1. About 40 bench strings get **Kannada in April** (tested with 3 inspectors) and **Hindi in May**. Full translation comes later. **Copy:** plain words, no "AUROC", "anomaly" or "confidence". Inspectors never see a score. No plant or person names.

### 3a. A shift at a glance

| Who | When | What |
|---|---|---|
| Inspector | Shift start | Sign in, station check 60 s |
| Inspector | Per piece | Place, pedal, glance ≈2 s. *Not sure* sends the piece to an on-screen **waiting tray** and work continues. |
| QA lead | 08:30 | Settle batch (≤15 min), holds, NCRs. Weekly evidence review. |
| Owner | Monday | One printed weekly page |

## 4. Screens (v1 = 11; modes reuse screens)

1. **Sign in.** Name tiles with photos, or a badge, then a 4-digit PIN. Decisions need a 6-digit lead PIN. Three wrong PINs lock the tile for 1 minute and say so. A shared bench auto-locks after 3 minutes idle; one tap on **Switch inspector** changes the person and keeps the open lot.
2. **Today.** Role cards. *Inspector:* station check due, lots waiting ("Check 32, allow 1"). *Lead:* holds, **waiting-tray count**, **settle-queue count against its cap (batched by part)**, parts near qualifying, suspensions. **First run:** a checklist "1 Import parts → 2 Add users → 3 Station check → 4 First lot", ticked as each is done. *Primary:* **Start next** or scan a lot card.
3. **Bench.** Modes: *Lot, Sort, Collect/Shadow, Practice, Re-inspection*. The **flag check** overlay shows the zoomed spot beside the reference, limit samples ("accept like this / reject like this") and picture cards. **Defect** is one tap, and its photo slides into the lot strip. **Okay** needs a second tap. **Not sure** sends the piece to the waiting tray. **Undo last piece** (reason required). *Errors:* "Wrong part or placed the other way round?", "Station not checked today: AI off".
4. **Lot decision.** Confirmed defects against the plan, in words, with photos. Blocked while any flag is unconfirmed or any piece sits in the waiting tray (`pendingSuggestions`): "3 flags not yet checked, 1 piece waiting for the lead. Go back."
5. **Lot register** (the grade sheet). Date, part, qty, sampled, flags, confirmed defects, decision, inspector, minutes, NCR, recipe@version, "entered after". **Export Excel / Audit pack.**
6. **Parts → Part card.** Tabs: *Checks* (camera / by eye / gauge; critical), *Views* (template, mask, jig), *Limit samples*, *Drawings* (stored only), *Evidence* (bars like "Defect pieces 17 of 29", bounds, lot simulation, sign-off), *Lots*. *Empty:* "Import your part list (CSV) to begin."
7. **Station.** Profile, re-placement test, shift-check log, health. *Empty:* "No station set up yet. Setup runs the re-placement test first." *Error:* "Camera unplugged. Lots continue by hand."
8. **NCR.** Draft from a failed lot or sort. Fields read "suggested" until confirmed. Links to the re-inspection lot. *Empty:* "No open NCRs."
9. **Handover.** Open lots, holds, sorts, station issues, golden result, "entered after" pieces. *Empty:* "Nothing open. Sign out to end the shift."
10. **Reports.** Owner weekly page, inspector-time card, audit pack builder. *Empty:* "Reports start after the first full week of lots."
11. **Settle queue** (lead and senior inspectors). Disagreements batched by part. The person re-checks the physical piece and taps **Inspector right / Camera right / Unclear**. *Empty:* "Nothing to settle."

Admin (users, PINs, backups) sits under Station.

## 5. Information model (SQLite WAL; every table carries a cheap `plant_id`)

- **user** (name, photo_sha, role, pin_hash, lead_pin_hash, failed_tries, locked_until)
- **station** (camera_serial, exposure/WB, light, jig_ids, profile_version, baseline, config_hash)
- **part** (part_no, customer, drawing_rev, critical, plan n/Ac or 100%, status) → **check** (defect type, method, critical) → **view** (template, mask, jig_id) → **limit_sample** (photo, accept/reject, approved_by)
- **document** (part, kind, revision, sha256, confidential): drawings, stored only
- **item**: one physical piece (tag_code, truth, defect_type, origin real/staged, split reference/calibration/evidence/seed/practice)
- **recipe vN** (view, model dino-knn | patchcore, reference ids, threshold frozen at calibration p99, artifact hash, station profile, created_by, approved_by, supersedes). **Immutable once approved.**
- **lot** (lot_no, part, qty, supplier, kind incoming/production/re-inspection, linked_ncr) → **piece** (seq, captures, tag per view, recipe@version, config_hash, call: *Okay / Glanced: no issue / Defect*, seconds, blind?, seed?, entered_after?)
- **lot_decision**, **qualification** (per check: counts, misses, false alarms, bounds, lot simulation, signers, invalidated_by)
- **golden_check** (shift, station, good_score, defect_score, pass), **seed** (physical id, truth, lot, caught_by_person), **practice_result** (user, part, score, signed_by), **change_event**, **handover**
- **finding / ncr / action** from `platform/schemas/*.v1.json`, plus an append-only **audit** table (no hash chain)
- **Images:** content-addressed (`sha256/ab/…jpg`), written once. Qualification, seed and NCR images are kept for the part's active life + 3 years. Routine lot images are thinned after 12 months, but flagged ones are kept.

## 6. Workflows

**6.1 Station setup and re-placement test.** Setup mounts camera, light and jig, locks exposure and white balance, and records the camera serial. Test: re-seat one good piece 10× and one defective piece 10×. If the largest same-piece spread is more than one third of the gap between the defect and good medians, the station **fails** (`test_replacement_rule`) ("The bench moves the score more than the defect does. Fix the jig or light first."). This tests the scanning method, not the model.

**6.2 Part registration.** The lead imports all 180 parts by CSV, each starting as **Manual**. For 5–10 pilot parts the lead adds checks, views (template, mask over stamps and jig, jig barcode) and limit samples.

**6.3 Collection and blind shadow.** Only qualification pieces get sticker codes. Splits are fixed per item before scoring (8 reference, ≥10 calibration, rest evidence; the `validate_capture_manifest.py` rule, enforced in the database). Staged defects count separately. On Shadowing parts every lot piece is **Your call first**, and the tag is stored hidden. The second model is replayed nightly. Each view's model is chosen on calibration plus two weeks of shadow, then frozen; only later pieces count. Settling re-checks the piece; the inspector is not assumed right.

**6.4 Qualification (per check).** It unlocks at **≥29 real defective and ≥59 good fresh items**. One-sided 95% Clopper–Pearson bounds:

| Pieces | Allowed |
|---|---|
| 29 / 46 / 61 defective | 0 / 1 / 2 misses |
| 59 / 93 / 124 good | 0 / 1 / 2 false alarms |

A check passes when the catch lower bound is ≥0.90 **and** the false-alarm upper bound is ≤5%. The tab replays the lot rule ("good lots sent to sort: x%"). **Warning, shown on screen:** at the benchmark's 5–8% false alarms, most checks will fail the 5% bound unless imaging improves. **Expected: 0–3 checks Assisting by May.** Sign-off needs the lead plus a second signer (the owner for critical checks, or when there is one lead). A fail offers three paths: one imaging fix and re-shadow, keep collecting, or Manual, with a reason.

**6.5 Daily lot inspection.**
1. Scan the lot card. The plan and recipe load.
2. **Changeover gate:** jig barcode plus a framing check on the first piece. A wrong jig or recipe is **blocked**. Production lots get a full check on the first-off and last-off pieces.
3. Per piece: place, pedal, tag (budget §8). *Looks normal:* glance, pedal, recorded as **Glanced: no issue**, kept apart from a confirmed Okay so the register never over-claims. *Look here:* flag check. *Retake:* reposition, and after two, check by hand.
4. On **Assisting** parts the server randomly picks ~10% of pieces as *Your call first*, stored blind.

**6.6 Flag confirmation.** **Defect** (picture card), **Okay** (second tap) or **Not sure** (waiting tray, sent to the lead). Waiting-tray pieces block the Lot decision exactly like unconfirmed flags, and their count shows on the lead's Today. An Okay on a flag feeds the override rate.

**6.7 Lot decision.** Only confirmed defects count. The inspector accepts a lot within plan. Reject, hold or re-open needs a lead PIN and a reason.

**6.8 Failed-lot sort and NCR.** **Send to sort** queues the lot for any bench. **Manual sort mode** (from February) is pedal-only with picture cards and Good / Defect / Unsure counters, and the Unsure bin goes to the lead. Camera-assisted sort follows in April. The NCR draft (`ncrFromInspection`) carries quantities, photos, supplier, recipe@version and a suggested containment. Rework returns as a linked re-inspection lot, checked 100%. **The NCR closes only when its linked re-inspection lot is decided.** Until Manual sort mode ships in February, a failed lot is held in the system, sorted on paper, and keyed in afterwards as "entered after" with its NCR.

**6.9 Shift start, suspension, handover.** The first login of a shift runs the golden pair (~60 s). On a fail, AI is off for that bench and work continues by hand. A recipe is **suspended automatically** when:
- the config hash changes
- a golden check fails, **or is skipped before the first lot**
- **golden replay drifts after a software or driver update**
- the detector misses a seed or a Your-call-first defect (a person missing a seed is coaching only, §6.13, not a suspension)
- the flag rate leaves its band for 3 lots
- overrides go above 20%, or retakes above 15%
- a new supplier or drawing revision is entered

**Handover:** signed out by the outgoing shift's senior inspector or lead and accepted by the incoming one, each by PIN. A shift with no lead uses a senior inspector.

**6.10 Re-qualification.** After a suspension, or every 30 days / 20 lots: ~20 good plus all available defectives against stored bounds. A fail returns the check to Shadowing; old results stay linked to their recipe version.

**6.11 Training.** **Practice** mode runs on the real bench with a practice box and the defect library, and is never counted in production. It starts with a **10-minute first run**. In First week mode the reference is larger and every piece is Your call first. **Sign-off per part:** 20 known pieces (≥8 defective), every defect caught and ≤1 false call. The lead signs it, and it is stored as `practice_result` (the IATF competence record). Until signed off, the inspector records that part by hand only.

**6.12 Reports.**
- **Owner weekly page** (printable): lots recorded; inspector minutes per lot against the January baseline; checks refused beside checks qualified, with reasons ("proven on this bench since 4 Mar"); seeded catch rate; NCRs by age; top defects and suppliers. Every rate is labelled *measured* with dates. *Illustrative opening sentence:* "412 lots recorded, 3 checks assisting, 2 refused."
- **Inspector-time card:** seconds per piece against the measured manual baseline.
- **Audit pack** (one PDF per lot or date range, built on the co-grader's `@media print` CSS and saved with the browser's own print-to-PDF; no server-side PDF library on Windows). It contains: plan, inspectors **with their training records**, defect photos, station profile and recipe@version, **shift-check log**, NCR / sort / rework / closure, and **"entered after" markers**.

**6.13 What inspectors get back.** An end-of-shift card: lots done, flags caught. **No rankings.** Seed misses are seen only by the person and the lead.

## 7. Imperfect-detector safeguards

- **No Auto state exists in code.** Critical parts never show a pass cue. Detector fields are stored `confirmed:false`, and `pendingSuggestions` blocks closure.
- Gates run before scoring: quality (`qualityFromGray` in the browser, `backend/quality.py` as the authority), framing, and wrong part (embedding distance).
- Inspectors see two strengths of Look here, never a number.
- **Physical seeds:** at least one per assisting part per week, about 1 per 10–20 lots, placed by the lead; coaching only. No digital fake flags, no timer advance.
- Your call first on ~10% of Assisting pieces keeps catch rate measured.
- Settle load is capped: every qualification-set disagreement is settled; routine ones are sampled into the Settle queue: at most 10 per part per day and 15 per day plant-wide, shown on Today as "x of 15". Anything over the cap carries over and is flagged after 2 days.

## 8. Architecture

**Plant box.** The existing i5 + GTX 1650 PC runs as a Windows service (WinSW), LAN only, on a UPS. **FastAPI + Jinja + htmx + SQLite WAL** (the co-grader pattern), with one JS bench page.

**Reuse (checked in the repos, 20 Dec 2026):**

| Path | Status | Use |
|---|---|---|
| co-grader `web/db.py`, `migrate.py`, `repository.py` | Layer good; schema is teacher/class | Keep the layer, rewrite the tables |
| co-grader `auth.py` (itsdangerous cookie) | `login.py` uses emailed one-time codes | Reuse the cookie. **PIN sign-in is new work.** |
| co-grader `jobs.py`, `exports.py` (`csv_bytes`, `xlsx_bytes`), `teacher_time.py` | Present | Nightly replay; Excel; inspector-time card |
| co-grader `class.html`, `review.html`, `class_report.html`, `flag_chips.html`, `static/app.css` print rules | Present | Part card, settle queue, register, picture-card chips, audit pack |
| `backend/app.py`, `quality.py`, `network.py`, `bundles.py` | Present; `bundles.py` has a fixed MVTec RECIPE | API shell, Retake authority, LAN rule, recipe bundles (generalised) |
| `backend/engine.py` | **CPU-only, PatchCore-only, `CATEGORIES=('bottle','grid','transistor')`** | Rewrite as recipe registry plus GPU worker (new work) |
| `src/visurex_fewshot/detector.py` (`KShotPatchNN`), `src/patchcore/` | Hard-code `torch.device("cpu")` | Add a device parameter; GPU path is new |
| `deploy/onboarding/core.mjs` (`freezeCalibration`, `verdict`, `qualityFromGray`), `style.css`, `fonts/` | Present | Bench logic, tokens, Plex |
| `platform/domain.mjs` (`ncrFromInspection`, `pendingSuggestions`, `transitionNcr`), `schemas/`, `privacy.mjs` | Present | Ported to Python; phone-photo face redaction |
| `scripts/validate_capture_manifest.py`, `calibrate_heatmaps.py`, `prepare_fewshot_weights.py`, `verify_offline_bundles.py`, `start_local.ps1` | Present | Split rule, calibration, vendored weights, no-download proof, install |

`platform/store.mjs` (an IndexedDB demo) is not reused; audit lives in SQLite.

**Capture and timing.** OpenCV captures server-side with exposure and white balance locked. We buy one camera model with manual controls plus a spare, and recipes are bound to the camera serial. **Evidence** (`exp/2026-12-14-gpu-eval`, `p1_gpu_v2/timing.md`): DINOv2 ViT-S was measured at 13 ms (224 px) and 51 ms (448 px) on this GPU in fp32. fp16 was slower (54 / 193 ms), so fp32 is pinned. kNN search and PatchCore are **unmeasured**, and are measured in Jan wk 2. **Budget: p95 ≤1.5 s from pedal to tag.** If over budget, fall back to 224 px ViT-S, then to Manual. PatchCore is chosen only if its p95 fits.

**Version pinning.** The repo's `requirements-software-windows-lock.txt` pins `torch==2.7.0+cpu`, so it is **not** the plant lock. A new `requirements-plant-gpu-lock.txt` is frozen from the gpu-eval environment: torch 2.7.0+cu126, CUDA 12.6, cuDNN 90701 (per `p1_gpu/cuda_check.json`). That file does not record the driver, so the driver version is written down at freeze time. DINOv2 weights are vendored (no `torch.hub` at run time). Golden images are replayed after any upgrade.

**Phones** capture evidence only (`<input type=file capture>` over the LAN); they never score. **Power cuts:** UPS; every piece commits on confirmation and a lot resumes at that piece. PC down: paper card, keyed later as "entered after".

**Backups and updates.** Nightly SQLite online `.backup` (never a file copy of a live WAL database) plus image robocopy to USB; a second disk rotates weekly; alert at 80% full. `restore.ps1` is drilled monthly, and the **first drill passes before the first real lot**. Updates: versioned zip, back up, migrate, keep the previous version for rollback; reboots outside shifts.

**Testing.** pytest (lot rule, bounds, recipe immutability, closure block, split leakage, suspension triggers), CI golden-score regression, Playwright bench flow with pedal keys, on-site hardware smoke test after each update.

**Observability.** Health page (GPU memory, p95 latency, disk, last backup and drill, camera fps), JSON logs, image-free support bundle, no remote access.

**Cost per bench: estimates only, to confirm with quotes.**

| Item | Estimate |
|---|---|
| Camera with manual controls + spare | ₹16–30k |
| Diffuse light, jig | ₹5–13k |
| Pedal, scanner | ₹3.5–7k |
| UPS, 2 USB disks | ₹10–12k |
| **Total (PC exists)** | **≈ ₹35–60k** |
| Software, recurring | ₹0 |

## 9. Roadmap, Jan–May 2027 (one developer + Codex)

Codex writes CRUD, templates and tests. The developer does cameras, CUDA, installs and the site. The critical path is collecting defect pieces, so rejects are kept from 4 January.

| When | Build (Codex / developer) | Gate and automated test |
|---|---|---|
| Jan wk 1–2 | *Codex:* schema, PIN sign-in, CSV import, **Manual lot loop** (Bench Lot mode with picture cards, Lot decision, Lot register, Excel). *Dev:* install, nightly `.backup` + restore, buy hardware, freeze the GPU lock file, **stopwatch time study on 3 parts** for the manual baseline | 180 parts imported. Restore drill passes, then **first real lots recorded paperless by end of wk 2**. Cutover: for the first 20 lots the paper book runs in parallel and the lead checks each matches; paper stops only when all 20 agree. `test_restore_roundtrip`, `test_lot_rule` |
| Jan wk 2–3 | *Codex:* Station screen. *Dev:* locked capture, kNN/PatchCore timing, **re-placement test**, 2 m colour-blind and volume test (pass: 5 of 5 inspectors, including one colour-blind, name every tag correctly) | p95 ≤1.5 s or fallback chosen. Bench passes or a fix is named. `test_config_hash_suspends` |
| Jan wk 4 | Collect mode, item splits, frozen thresholds, model choice | ≥8 ref + 10 cal items for 5 parts. `test_split_no_leakage` |
| Feb | *Codex:* Shadow mode, Settle queue, golden check and suspension, **Manual sort mode, NCR draft, rework lot**, handover. *Dev:* nightly replay, changeover gate, tag check-in with 3 inspectors | ≥300 shadowed pieces. Golden check logged every shift. One failed lot sorted and its NCR closed. Playwright `bench_sort_ncr`, `test_ncr_closes_on_reinspection` |
| Mar | *Codex:* Evidence tab and sign-off, flag check with limit samples, sign-off test (20 pieces). *Dev:* Assist mode, Your call first 10%, physical seeds | Every pilot check decided (Assisting / Shadowing / Manual) with bounds. `test_recipe_immutable`, `test_no_self_approval` |
| Apr | *Codex:* owner weekly page, audit pack, full Practice mode, phone capture, Kannada bench strings. *Dev:* camera-assisted sort, **re-qualification** | Customer-style audit pack printed. Kannada tested with 3 inspectors. `test_audit_pack_contents`, `test_requalification` |
| May wk 1–2 | Hindi bench strings, parts 6–10, time study on assisted parts | Parts 6–10 set up with views; assisted time study logged; `test_hindi_strings_complete` |
| May wk 3–4 | **Hardening only, no new features:** restore drill, update and rollback rehearsal | Seeded catch by people ≥95%. Zero known escapes on assisted parts. Measured minutes per lot against the January baseline. Written go/no-go per part. `test_update_rollback`, full Playwright suite |

We report measurements, not promises: there is no "30% faster" claim.

## 10. Not building yet

Automatic accept/reject; cloud, tenancy, multi-plant, hash-chained audit, ERP; phone or glasses scoring, outbox sync; digital seeds, auto-advance; stickers on routine pieces; live dual-model scoring; recipe diffs; CAD used by the model; second bench and conveyor; full-UI translation; model training. None is revisited until at least 3 checks are Assisting.

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Recall <0.9 or false alarms >5% on most checks | The paperless register, sort and NCR pay anyway. Fix imaging before the model. Report refusals. |
| Too few defect pieces | Keep rejects from day 1; highest-scrap parts first; "not enough evidence yet" status |
| Bench slower than manual | January baseline, pedal loop, one view where possible; stay Manual if slower |
| Automation bias | Your call first, physical seeds, second-tap Okay, *Glanced: no issue*, no auto-advance |
| Inspectors find the tags noisy or patronising | Per-bench volume. February check-in with 3 inspectors, then adjust the copy. |
| Lead bottleneck | Senior inspectors; capped, batched Settle queue |
| PC failure, power cut, data loss | UPS, per-piece commit, paper "entered after", backups before the first lot, monthly drill |
| Update silently shifts scores | GPU lock file, vendored weights, golden replay, suspension |
| Scope (one developer) | 11 screens with modes, §10 hard list, May wk 3–4 frozen |
