# UI CHARACTER PASS: "real factory software", own identity (timebox 25 min)
Owner: "Polished, proper software with a distinct character. Not AI slop. Don't copy Second Read." Reviewed by a product designer, a front-end engineer and a QMS/shop-floor UX lead. Visual + markup pass only: NO logic, routes, data, ids, form actions, data-* attributes, button text or bench button order changes. Keep everything from UI_CLEANUP (one job per screen, one main button, short role nav, More menu).

## Identity in one line
VisureX looks like the quality system of a precision machine shop: drawing title blocks, controlled ids, signed decisions, audit lines. Quiet everywhere, one signature (the title block), one bold object on the bench (the hang tag). No marketing.

## Where things are (verified)
- Templates: `app/visurex_app/templates/page.html` (ALL demo screens), plus plant screens `base.html, signin.html, bench_lot.html, register.html, part_detail.html, lot_lead.html, lot_decision.html, _hang_tag.html`.
- CSS: `app/visurex_app/static/tokens.css`, `static/app.css` (append your block at the END so it wins), `static/hang-tag.css`. There is no demo.css.
- Tests forbid: `<style>`, `style=`, `on*=` in templates; any `http(s)://` in static (no font URLs). Shipped fonts: Plex Sans 400/600 + Plex Sans Condensed 600 only. Mono stack = `ui-monospace,"SFMono-Regular",Consolas,monospace` + `font-variant-numeric:tabular-nums`.
- Do not touch `/classic`, `sample_scoring.html`, any .js/.mjs, `static/ort`.

## Tokens (tokens.css :root, keep existing names, override values)
`--paper:#f3f5f6; --surface:#fff; --ink:#16212b; --muted:#5d6b76; --rule:#d9dfe3; --grid:#e8ecee; --accent:#1f4e8c; --accent-strong:#173d6e; --stamp-ok:#1e6b3f; --stamp-hold:#8a5a00; --stamp-bad:#b3261e; --stamp-closed:#16212b; --mono:ui-monospace,"SFMono-Regular",Consolas,monospace; --cond:"IBM Plex Sans Condensed","IBM Plex Sans",sans-serif; --tag-shadow:0 1px 2px #16212b14,0 14px 28px -16px #16212b40;`
Remove every other shadow, gradient and `text-transform` in app.css.

## Desk rules (everything except Bench)
1. Density like real enterprise software: max width 1240px, left-aligned on one 24px edge; body 15px; table rows 40px, cell padding 0 12px; key-value lists with a fixed 160px label column.
2. Type: page titles `--cond` 600 28px, letter-spacing -0.3px; section heads Plex 600 16px; no serif anywhere. Ids, lot numbers, part codes, revisions, counts, times in `--mono` tabular.
3. Times: 24-hour `09:42`; dates `21 Dec` only for days before today; relative only under 60 min ("12 min ago"). Quantities with units: `32 pcs`. Model scores always with threshold: `0.87 (limit 0.80)`.
4. Top bar `.site-head`: 52px, white, 1px rule under. `.brand` "VisureX" in `--cond` 600 20px ink; `.factory-name` muted 14px; `.sample-pill` dashed 1px muted border, 12px. Tabs `.main-tabs a, .tabs a`: Plex 15px muted, `[aria-current]` ink + 2px accent underline, no other underlines.
5. Buttons: `.btn-primary` filled accent, white Plex 600 15px, radius 4px, 40px high desk; secondary `button, .button` = white with 1px rule border, ink text, radius 4px; text links accent, underline on hover only. Panels `.panel, .menu`: white, 1px rule, radius 4px, no shadow.
6. Today / This week (`.metrics/.metric`): replace the big stat tiles look with ONE summary line in a panel: e.g. "1 lot on hold | 4 of 15 to settle | 1 piece in waiting tray | 1 open problem report", figures in mono and each figure a link (reuse existing links/markup; restyle `.metric` as inline items separated by a 1px rule, number 18px mono 600, label 14px muted). Below it, the existing list/table and the single main button.
7. Tables (`.register, .plant-register, .records`): hairline `--grid` row rules, header 12px muted sentence case, first column ids in mono, numbers right-aligned mono, whole row clickable, no zebra.
8. Status: part states (`.status[data-state=…]`) = flat calm pills 13px, radius 999, tint bg, no border. Person-made outcomes in tables = plain coloured text (Accepted ok, On hold hold, Rejected bad, Closed ink), no border. The bordered STAMP is used ONLY inside the title block decision cell (rule 9): 2px border in stamp colour, radius 3px, `--cond` 600 14px, letter-spacing .4px, no rotation.
9. SIGNATURE: drawing title block. Under the `title-row` of the part (page.html ~line 115), lot (~102) and NCR (~143) screens add
   `<dl class="title-block"><div><dt>Part</dt><dd>…</dd></div>…</dl>` using ONLY fields the page already has (part code, name, status / lot id, part, qty, plan, decision / NCR id, source lot, state). Style: 1px ink border, cells in a row separated by 1px rules, `dt` 11px muted Plex, `dd` mono 15px ink, cell padding 8px 12px; the decision/state cell holds the stamp. On lot_decision.html style `.status.confirmed` as the stamp.
10. Audit line at the foot of part, lot and NCR pages: 1px rule, then muted 13px mono-ish line from existing data, e.g. "Record L-112 | last change by Meera 21 Dec 09:42" (use what the page has; if no timestamp exists, show record id only; never invent).
11. Evidence gauge: wrap each evidence `<progress>` in `<span class="gauge">`; 8px track `--grid`, fill accent; ticks only at 0, target, 100 (background-image); add sibling `<svg class="gauge-mark" aria-hidden="true"><line x1="{{pct}}%" x2="{{pct}}%" y1="0" y2="100%"/></svg>` with pct = target/max*100 (attribute, not style=), label "needed 29" / "needed 59" muted 12px, value mono at right.
12. Sign-in (`screen=='home'`): NOT a landing page. Heading "Sign in to Demo Precision Components" (`--cond` 600 28px), one muted mono line "Sample plant | Shift A". Then the existing role tiles restyled as ONE bordered list: each row 52px, person name left (Plex 600 15px), role muted right, the one-line permission note muted 13px under the name; hover = `--paper` bg. "More people", "Single-photo demo", "About" as quiet text links under the list. Keep the existing h1 text if tests check "Try the demo" (grep tests first); if so put the new heading as the visible line under it. No hang tag, no hero image here.
13. Microcopy where it's template text only (not button labels): no "Successfully", confirmations past tense with the person ("Accepted by Meera at 09:42"), middle dots replaced by " | " or a line break.

## Bench (kiosk, 1920x1080, the one bold place)
- Top strip 56px, mono: `L-115 | W-12 flat washer | piece 9 of 32 | defects 0 of 1 allowed | Kiran, Shift A` (use existing data; skip fields not present).
- Left ~62%: photo large on `--surface` panel; the amber circle overlay as is.
- Right ~38%: the hang tag (`.decision-slip`, `.plant-tag` in hang-tag.css): keep DESIGN_SYSTEM tag colours; real tag shape via a small notched corner clip-path; the ONLY shadow `--tag-shadow`; verdict word `--cond` 600; under it in mono the facts the page has (part, lot, piece). No punched-hole decoration, no tilt. Below the tag: the lot tally line in mono.
- Bottom: `.bench-actions` three equal 88px buttons spanning the width, order unchanged; Okay filled accent, Defect ink outline, Not sure white outline; key hints `1 2 3` muted 12px under labels only if keyboard handling already exists.
- Check the 600px media query in hang-tag.css still works with the clip-path.

## Forbidden
Marketing headlines, hero images, stat-tile grids, icons per row, emoji, gradients, glow, card shadows (except the tag), ALL-CAPS, rotated elements, middle dots, serif fonts, new colours, new animations.

## Done
1. Edit only tokens.css, app.css (appended block), hang-tag.css and the listed templates.
2. Run only `python -m pytest app -q` (no screenshot testing). Must pass.
3. Commit "UI: factory-software character pass" as the owner (no AI lines), push branch ui/character, open PR to main.
4. Vercel PREVIEW deploy; open it once: sign-in, lead Today, bench, register, part W-12, NCR. If it renders right and it is before 11:05 AM IST, `vercel promote <preview>` and merge the PR. Otherwise STOP and leave production as is.
5. Fallback (current good production): https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app ; rollback: `vercel rollback https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app`.
6. Report 5 lines: preview URL, production status, fallback URL, pytest result, anything skipped.
