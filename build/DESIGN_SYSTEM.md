# VisureX design system

Extends `vizurex-edge-ai/docs/archive/DESIGN_PLAN.md` and `deploy/onboarding/style.css`. Light only. Screens and copy follow FINAL_PLAN §3–4.

Standing rules: no gradient washes, no shadowed card grids, no ALL-CAPS eyebrow labels, no scroll fade-ins, no hover lift, no emoji, no middle-dot meta strings, sentence case, plain verbs ("Send to sort", not "Proceed"). The hang tag is the one bold element. The only motion is the tag stamp-in (180 ms) and the defect photo sliding into the strip (200 ms). Both are off under `prefers-reduced-motion`.

## Tokens

Copy into `app/static/tokens.css`. Onboarding variable names are kept.

```css
:root {
  color-scheme: light;
  /* Record */
  --paper:#f4f6f6; --surface:#fff; --ink:#1a2630; --muted:#52626d;
  --rule:#d8dfe3; --field:#7d8c96; /* field darkened from #8c9ba5 to pass 3:1 */
  --table:#edf1f2; --grid:#dde4e7;
  --accent:#1f4e8c; --accent-strong:#183f72; --accent-tint:#eaf0f7;
  --disabled-bg:#e6eaed; --disabled-ink:#5e6e79;
  /* Detector advice (hang tag only) */
  --tag-normal-band:#52626d; --tag-normal-body:#eef1f3; --tag-normal-mark:#1a2630;
  --tag-look-band:#e8a33d;   --tag-look-body:#fff3df;   --tag-look-mark:#7a4600;
  --tag-retake-band:#2b3137; --tag-retake-body:#2b3137; --tag-retake-hatch:#c4cdd2; --tag-retake-ink:#fff;
  /* Confirmed by a person (never on detector output) */
  --ok:#1e6b3f;  --ok-tint:#e3f1e8;
  --bad:#b3261e; --bad-tint:#fbe7e5;
  --hold:#7a4600; --hold-tint:#fff3df;
  /* Type */
  --sans:"IBM Plex Sans","Segoe UI",system-ui,sans-serif;
  --narrow:"IBM Plex Sans Condensed","IBM Plex Sans","Arial Narrow",sans-serif;
  --fs-fine:.875rem;  /* 14px, desk only */
  --fs-table:.9375rem;/* 15px */
  --fs-body:1rem;     /* 16px */
  --fs-h3:1.125rem; --fs-h2:1.375rem; --fs-h1:2rem;
  --fs-bench:1.25rem;       /* 20px bench body; bench minimum is 18px */
  --fs-bench-strip:1.75rem; /* 28px */
  --fs-button:1.5rem;       /* 24px */
  --fs-tag-verdict:6rem;    /* 96px, cap height about 67px */
  --fs-tag-reason:2rem;     /* 32px */
  --fs-banner:1.75rem;
  /* Space, 4px base */
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:32px; --s7:48px; --s8:64px;
  /* Radii */
  --r-sm:2px; --r:4px; --r-lg:6px; --tag-notch:24px;
  /* Hit targets */
  --hit-desk:44px; --hit-bench:88px; --hit-bench-min:64px;
  /* Focus */
  --focus:0 0 0 2px #fff, 0 0 0 5px var(--accent);
  font:16px/1.55 var(--sans); accent-color:var(--accent);
}
:focus-visible { outline:none; box-shadow:var(--focus); }
.num, td.num { font-variant-numeric:tabular-nums; text-align:right; }
```

**Colour rules.**
- Steel, amber and charcoal belong to the detector. They appear only on the hang tag, the circle drawn on the photo (amber, 4 px, with a 2 px ink outline) and the waiting tray count.
- Green appears only on something a person confirmed: "Lot accepted by {name}", the Accepted cell in the register, a settled "Inspector right". Red appears only on a Defect a person confirmed: the defect strip thumbnail border, the Rejected decision, the confirmed defect count. No button is ever filled red or green. The Defect button is ink-outlined with a picture icon.
- Blue: actions, links, focus, selected tab. One filled blue button per screen.
- Held lots use hold amber text on a hold tint, with the word "On hold". They never use the tag shape.

**Contrast (WCAG 2.2 AA, measured).**

ink/paper 14.19; muted/paper 5.82; muted/white 6.31; white/blue 8.31; blue/paper 7.66; ink/normal body 13.57; ink/look body 14.03; look mark/look body 7.08; ink/amber band 7.14; white/charcoal 13.15; hatch/charcoal 8.15; ok/ok-tint 5.58; bad/bad-tint 5.50; field/white 3.46 (non-text); disabled 4.36.

The tag's meaning never depends on colour alone. Each tag has its own word, shape, band pattern and sound.

## Hang tag

`<div class="decision-slip" data-advice="normal|look|look-likely|retake" role="status" aria-live="assertive">` with SVG mark, `<strong>` verdict, `<p>` reason. Onboarding geometry: notched corners, punched hole in the band.

| State | Band | Body | Mark (96 px SVG, left of verdict) | Verdict | Reason line | Sound |
|---|---|---|---|---|---|---|
| `normal` | steel, solid | `--tag-normal-body` | open circle, 8 px ink stroke | Looks normal | "Camera saw nothing. Glance and go." | one soft click: 2 kHz, 15 ms, −18 dB |
| `look` | amber, solid | `--tag-look-body` | outlined triangle, 6 px `--tag-look-mark` stroke, hollow | Look here | "Check the circled spot." | two rising tones: 660 Hz then 880 Hz, 110 ms each, 40 ms gap |
| `look-likely` | amber, solid | `--tag-look-body` | triangle filled amber with a 12 px ink border | Look here | "Likely. Check the circled spot." | same two tones, played twice |
| `retake` | charcoal with 45° hatch, 6 px lines on a 14 px pitch | charcoal, solid | dashed square, 6 px white stroke, 14/10 dash | Retake | Reason in words: "Too dark. Turn on the bench light." / "Part not in the frame." / "Blurred. Hold still." | low buzz: 180 Hz square wave, 300 ms |

**Sizes at 2 m.** Cap height ≥16 mm = ≥60 px on a 21.5–24 inch 1080p panel. Verdict 96 px (cap about 67 px), mark 96 px, reason 32 px. The tag is 220 px tall and spans the full photo column (1344 px), with a 160 px band. Desk and print: verdict 2.4 rem.

**Never** a score, %, "anomaly", "confidence", green, red or "Good" on a tag. Sounds are Web Audio oscillators; volume per bench (0 allowed).

**Banners** sit above the tag in a 64 px row that is always reserved, so the layout never shifts. Plain white bars, 6 px left rule, 28 px text. *Check fully*: ink rule, "Critical part. Check every piece fully. A flag only shows where to look first." *Your call first*: blue rule, "Your call first. Label this piece before the camera's view is shown." The tag shows an empty outline: "Hidden until you label". *AI off: check by hand*: muted rule plus the reason ("Station not checked today").

## Bench layout

Kiosk at 1920×1080. No menu, no scroll, no hover states.

```text
+--------------------------------------------------------------------------------+ 72
| {Inspector} [Switch inspector] Part BR-114 bracket   Lot L-2291   Lot mode       |
+---------------------------------------------------------+----------------------+
| banner row (reserved, 64)                               | Good reference       |
| live photo 1344 x 600, object-fit contain, grid table   | 576 x 432            |
|   amber circle drawn on photo when Look here            +----------------------+
|                                                         | Piece 17 of 32       |
+---------------------------------------------------------+ Defects 1 of 1 allowed|
| HANG TAG 1344 x 220                                     | defect strip (thumbs)|
+---------------------------------------------------------+----------------------+
| [Defect] [Okay] [Not sure] [Waiting tray 1]   pedal: Ready  [Undo last piece] | 120
+--------------------------------------------------------------------------------+
```

Grid: `grid-template: 72px 1fr 120px / 1344px 1fr` (1344 = 70%). Gutter 0. Photo sits on the onboarding light table. Strip values: 28 px tabular label-value pairs.

**Buttons.** 88 px tall, at least 200 px wide, 24 px labels with a 40 px icon, 16 px apart. Never below 64 px. **Defect** takes one tap and opens the picture cards (a 4×2 grid of 200×160 cards). The chosen card's photo slides into the strip. **Okay** takes two taps: the first changes its label to "Tap again: Okay". Resets after 4 s. **Not sure** moves the piece to the waiting tray. **Undo last piece** asks for a reason from fixed choices.

**Pedal states** (an indicator on the action bar: 24 px text and a pedal icon).

| State | Indicator | Pedal press does |
|---|---|---|
| Ready | "Pedal: next piece" | capture |
| Capturing | "Taking photo" | nothing |
| Looks normal | "Pedal: glanced, next" | records *Glanced: no issue*, next piece |
| Look here or Retake | "Touch needed" (amber or charcoal underline) | short 100 ms buzz plus a message under the tag: "Check the circled spot first" / "Take the photo again" |
| Your call first | "Label first" | buzz, "Label this piece first" |
| AI off / Manual / Sort | "Pedal: next piece" | next piece (Sort: counts Good; Defect and Unsure need a touch) |

**Flag-check overlay.** Opens when the tag or the circle is touched. Covers the photo column only (strip and buttons stay visible); solid paper, no dimming or fade. Top row: the zoomed spot (640×480) beside the same spot on the reference (640×480), captioned "This piece" and "Good reference". Then limit samples, "Accept like this" and "Reject like this" (≤4 thumbnails each, 150 px), then picture cards. Close with "Back to photo" (88 px) or Escape. Focus trapped; returns to the tag.

**At 390×844** (demo only): one column: header, photo 4:3, tag (48 px verdict and mark), strip, 2×2 grid of 64 px buttons. 18 px minimum still applies.

## Tables

- 15 px text, 40 px rows, 12 px cell padding, hairline row rules, 1 px vertical rules between columns (ruled register paper), a 2 px ink rule under the header, and a sticky header on paper.
- Text is left-aligned. Numbers are right-aligned and tabular. Dates use `12 Mar`, times `08:20`. No zebra stripes and no row hover tint. A selected row gets a 4 px blue left rule.
- Status cells use small tags (`.tag`, 13 px/600 is allowed only inside tags; checked as at least 13 px): Accepted (ok), Rejected (bad), On hold (hold), Sorting (muted), "Entered after" (muted outline).

**Lot register (the grade sheet).** Columns in this order: No. (row number in the margin, muted), Date, Part, Qty, Sampled, Flags, Confirmed defects, Decision, Inspector, Minutes, NCR, Recipe (`v3`), Entered after. Filters: Part, Decision, Date range. Days grouped under a 15 px/600 date row, like lot-book pages; totals in a 2 px top rule. Actions sit top right: **Export Excel** (outlined), **Audit pack** (filled). Below 760 px each row becomes a label-and-value block with a hairline between rows.

## Forms

**PIN pad.** A 3×4 grid of keys (1–9, Clear, 0, Back), 96×96 px on the bench and 64×64 px at 390 px, 32 px digits. Entry shows as 4 or 6 boxes (6 when a lead decision needs the lead PIN), filled with a dot, never with the digit. Keyboard digits and Backspace work. Wrong PIN: "Wrong PIN. 2 tries left." After the third: "Three wrong PINs. This tile is locked for 1 minute," with a 60 s countdown in tabular figures. No red wash. Name tiles 240×200, photo or initials, 20 px name.

**CSV import.** Step 1: a dashed file field with the label "Part list (CSV)" and a link to the sample file. Step 2: a preview of the first 10 rows as a dense table, with a column-mapping select above each column (Part number, Name, Customer, Critical). Step 3: problems by row in words ("Row 41: part number missing"), cells outlined red. Primary: **Import 182 parts**. With errors, the label is **Import 179 parts, skip 3**.

**Part card tabs.** A `role="tablist"` underline style like `#platform-tabs`: a 2 px blue underline on the selected tab, 44 px targets, arrow keys move between tabs. Tabs: Checks, Views, Limit samples, Drawings, Evidence, Lots. The part status tag sits beside the title: plain text in a 1 px muted outline with the reason after it, for example "Collecting: needs 12 more defect pieces". Manual uses the same calm outline. Suspended adds the hold tint. System-filled fields carry "suggested" and the dashed amber rule until confirmed.

## Empty states

One sentence, one action, no illustration.

| Screen | Copy | Action |
|---|---|---|
| Sign in | "No inspectors yet. Setup adds people under Station." | Open Station (setup PIN) |
| Today (first run) | Checklist: "1 Import parts, 2 Add users, 3 Station check, 4 First lot", ticked as each is done | the next unticked step |
| Today (inspector) | "No lots waiting. Scan a lot card to start." | Scan lot card |
| Bench | "Scan a lot card to start." | none |
| Lot decision | "Record pieces on the bench first." | Back to bench |
| Lot register | "No lots recorded yet. Your first lot appears here when it is decided." | Start next |
| Parts | "Import your part list (CSV) to begin." | Import parts |
| Station | "No station set up yet. Setup runs the re-placement test first." | Start re-placement test |
| NCR | "No open NCRs." | none |
| Handover | "Nothing open. Sign out to end the shift." | Sign out |
| Reports | "Reports start after the first full week of lots." | none |
| Settle queue | "Nothing to settle." | none |

Errors: same layout, 3 px red left rule: "Camera unplugged. Lots continue by hand." / "Wrong part or placed the other way round?" / "Station not checked today: AI off".

## Lead screens

**Today (lead).** A 1120 px column of plain sections, not cards. Each: h2 with count, first rows. In order: Holds (lot, part, defects against allowed, **Decide**), Settle queue "6 of 15" (a counter plus a 15-segment ruled bar), Waiting tray "1 piece", Parts near qualifying, Suspensions. Primary: **Start next**. Carry-over past 2 days: tag "2 days old".

**Settle queue.** Grouped by part under h3 headings. Each row: the defect photo (160 px) beside the reference crop, the inspector's call, the camera's advice (shown as words with the small tag mark), and three 56 px buttons: **Inspector right**, **Camera right**, **Unclear**. Keys 1–3 work; the queue advances without reload.

**Evidence bars** (part card, Evidence tab). One horizontal bar per requirement, 16 px tall. The track is `--rule`, the fill is `--ink` and the target is a 2 px tick. Label and value sit above the bar: "Defect pieces 17 of 29", "Good pieces 59 of 59". A met requirement shows the word "Met" after the value. Colour stays ink. Bounds and lot simulation follow as label-value pairs. Sign-off: name, PIN date, "Owner co-sign required" where it applies.

## Owner page

A printed weekly page on one A4 portrait sheet, also shown on screen at 794 px width.

```text
VisureX weekly page            Week 11, 10–16 Mar 2027      printed 17 Mar 08:02
------------------------------------------------------------------------------
Lots recorded        412        Inspector minutes per lot   3.1  (Jan baseline 4.6, measured 14 Jan)
Checks assisting  1 BR-114 missing hole, proven on bench 2 since 4 Mar
Checks refused    2 (reasons in words)
NCRs by age       0–7 days 3 | 8–30 days 1 | over 30 days 0
Held or failed lots this week (table, max 8 rows)
Station checks    golden passes 33 of 33 shifts
------------------------------------------------------------------------------
Generated from the lot register. Figures marked "suggested" were not confirmed.
```

Plex 10.5 pt, headline numbers 20 pt tabular, hairline rules, no charts except one ink sparkline of minutes per lot.

## Print

The audit pack and owner page use `@media print`:

```css
@media print {
  @page { size:A4; margin:14mm 14mm 18mm; }
  @page { @bottom-right { content:"Page " counter(page) " of " counter(pages); } }
  body { font:10pt/1.4 var(--sans); background:#fff; color:#000; }
  nav,.bench-actions,button,.demo-banner,.no-print { display:none !important; }
  .pack-section { break-before:page; }
  tr,figure,.decision-slip,.sign-off { break-inside:avoid; }
  thead { display:table-header-group; }
  a[href]::after { content:none; }
  .decision-slip { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  img { max-width:100%; }
}
```

Audit pack order: cover (part, lot, dates, recipe version, record hash), lot record, defect photos (6 per page, captioned), decision and signers, sort counts, NCR with "suggested" fields marked, re-inspection lot, station check for that shift. Footer: lot number and "Printed from VisureX". Must read in greyscale.

## Demo banner

On visualx.demo.vrsl.in only: the onboarding `.prototype-note` style, a white bar with a hairline border, 14 px muted text, not dismissible, and hidden in print.

> "Public demo. Plants, parts, people and lots here are made-up demo data. Nothing you enter is kept: the demo resets every night."

On the bench at kiosk size it becomes an 18 px line in the header: "Demo data".

## Visual QA checklist

Playwright at 1920×1080 and 390×844 before every task report; attach screenshots.

1. Bench at 1920×1080: the verdict's computed font-size is at least 96 px and the mark is at least 96 px for all four tag states.
2. 2 m simulation: downscale the bench screenshot to 240 px wide with a 1 px Gaussian blur. A reviewer, or a template match, tells normal, look, look-likely and retake apart from the mark and band alone, in greyscale.
3. No bench element has computed text under 18 px (desk screens: under 14 px, tags 13 px).
4. Every pair in the Tokens contrast table, as rendered, meets 4.5:1 for text and 3:1 for marks and borders (axe-core, no colour-contrast violations).
5. Green and red appear only on elements with `data-confirmed="true"`. Script: scan the computed colours of all tags and buttons.
6. No element shows a score, "%", "anomaly", "confidence" or "AUROC" in text on inspector screens.
7. Bench buttons are at least 64 px tall (target 88) and touch targets on desk screens are at least 44 px.
8. Layout shift: CLS is 0 over a scripted run of 5 pieces covering every tag state, banners toggling and an overlay open and close.
9. The banner row height stays the same with and without a banner.
10. Keyboard: Tab reaches every control in visual order, and each focused control shows the 2 px white plus 3 px blue ring in its screenshot.
11. The flag-check overlay traps focus, Escape closes it, and focus returns to the tag.
12. Space on Look here or Retake does not advance the piece number and shows the "first" message.
13. No hover-only affordance: screenshots with and without hover match on every card and row (no lift, no shadow change).
14. No `box-shadow` other than the focus ring, no `linear-gradient` other than the band, light-table grid and retake hatch (stylesheet lint).
15. No text-transform uppercase and no all-caps strings longer than 3 letters outside part codes (DOM scan).
16. With reduced motion emulated, there are no running animations or transitions.
17. 390×844: no horizontal scroll (`scrollWidth <= 390`) on every screen, and the register collapses to label-value rows.
18. Each empty state shows its exact copy from the table above.
19. Print emulation of the audit pack: A4, no buttons or banner visible, no table row split, page numbers present, readable in greyscale.
20. Fonts: `document.fonts.check('600 16px "IBM Plex Sans Condensed"')` is true with the network offline (self-hosted woff2), and there is no fallback flash in the screenshots.
