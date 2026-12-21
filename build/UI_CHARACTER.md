# UI CHARACTER PASS (timebox 20 min, deadline 11:00 AM IST Mon 21 Dec)
Owner: "Make the UI amazing, with a distinct character, like Second Read has its own. Not AI-sloppy. Do not copy Second Read." Visual pass only: CSS + template markup/copy. NO logic, route, data or test changes. Keep every feature from the UI_CLEANUP pass (one job per screen, one main button, short role nav, More menu).

## The character: "a precision workshop's inspection system" (our own, not Second Read's)
Lesson taken from Second Read (NOT its look): it feels like proper software because it has ONE metaphor from its own world (a marked answer sheet), ONE signature object, a tight palette, real typography and calm restraint. Do NOT copy its warm paper, Georgia serif or red accent. VisureX takes its metaphor from the machine shop: **engineering drawings, title blocks, gauges and QC stamps.**

1. **Palette (cool, technical):** background `#f3f5f6` (drafting film), panels `#ffffff`, ink `#16212b`, muted `#5d6b76`, rules `#d9dfe3`, hairline grid `#e8ecee`. Action colour = **machinist blue `#1f4e8c`** (one filled button per screen, links, selected tab). Tag colours stay as DESIGN_SYSTEM (steel / amber / charcoal hatch). Nothing else.
2. **Typography (engineering, one family):** IBM Plex Sans for body (already shipped). Page titles and big numbers in **IBM Plex Sans Condensed 600** (drawing-label feel; fallback Plex Sans 600 with letter-spacing -0.4px). Part codes, lot ids, revisions, counts in **IBM Plex Mono** tabular. No serif anywhere.
3. **Title block header (signature of every detail page).** Part card, lot, NCR pages open with a drawing-style title block: a bordered strip split into cells with tiny muted labels above values: `Part  W-12 | Name  Flat washer | Rev  v3 | Status  Assisting | Owner  Meera`. 1px ink border, cells separated by 1px rules, labels Plex 11px muted, values Plex Mono 15px. This is the strongest "real factory software" cue: use it, don't decorate around it.
4. **QC stamps for decisions a person made.** Accepted / On hold / Rejected / Closed shown as inspection stamps: transparent fill, 2px border, radius 3px, Plex Sans Condensed 600 14px, letter-spacing .4px, a small mono date inside ("Accepted 21 Dec"), no rotation. Accepted `#1e6b3f`, On hold `#8a5a00`, Rejected `#b3261e`, Closed `#16212b`. Part statuses stay flat calm pills.
5. **The hang tag is the one bold object (bench).** Real tag shape: notched corner via clip-path, punched hole (12px circle, background colour, 1px rule), the only shadow in the app `0 1px 2px #16212b14, 0 14px 28px -16px #16212b40`. Verdict word in Plex Sans Condensed 600.
6. **Gauge-style evidence.** Evidence bars look like a measuring scale: 8px track, tick marks every 10%, a thin vertical marker at the 29 / 59 target with the label "needed", value in mono at the right end.
7. **Tables = inspection sheets.** 48px rows, hairline rules, header labels Plex 12px muted, lot ids mono in the first column, numbers right-aligned mono. No zebra, no per-row buttons.
8. **Numbers panels (Today / This week):** label Plex 13px muted, number Plex Sans Condensed 600 44px, one context line. No icons.
9. **Top bar:** "VisureX" wordmark Plex Sans Condensed 600 20px, factory name muted, 1px rule under. "Sample data" pill dashed border, muted, 12px. Tabs: selected = ink + 2px blue underline.
10. **Sign-in page:** left: headline (Plex Sans Condensed 600, 44px) "Inspection records your plant can trust." one-line lede, three role tiles as clean panels with a mono role code (OWN, QAL, INS) top-right in muted. Right: the hang tag large ("Look here", amber) beside a small title block of the sample part W-12. Quiet links below.
11. **Buttons:** main filled blue, white Plex 15px 600, radius 4px, 44px (bench 88px). Secondary = text buttons. Defect button ink-outlined, never red fill.

## Forbidden
Gradients, glow, emoji, ALL-CAPS labels, middle-dot meta strings, icons per row, hover lift, card shadows (except the tag), more than these colours, centred body text, any new animation except the existing tag stamp-in.

## Done
1. Edit app/static/tokens.css + demo.css (+ templates for the sign-in hero and stamp/ledger classes). Keep /classic untouched.
2. Run only `python -m pytest app -q` (owner said: no screenshot testing). Must pass.
3. Commit "UI: lot-book character pass" as the owner (no AI lines), push branch ui/character, open PR to main.
4. Deploy: first a Vercel PREVIEW. Open it once in the browser: sign-in, lead Today, bench, register, NCR. If it renders correctly and it is before 11:00 AM IST, promote to production (`vercel promote <preview-url>`) and merge the PR. If not ready by 11:00, STOP and leave production as is.
5. Fallback (current good production): https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app ; if anything looks wrong after promote: `vercel rollback https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app`.
6. Report in 5 lines: preview URL, production status, fallback URL, pytest result.
