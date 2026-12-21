# UI CHARACTER PASS (timebox 20 min, deadline 11:00 AM IST Mon 21 Dec)
Owner: "Make the UI amazing, with a distinct character like Second Read. Not AI-sloppy." Visual pass only: CSS + template markup/copy. NO logic, route, data or test changes. Keep every feature from the UI_CLEANUP pass (one job per screen, one main button, short role nav, More menu).

## The character: "the inspector's lot book"
Second Read feels like a teacher's marked answer sheet (warm paper, Georgia serif headings, red-pen accent, a slightly tilted sheet). VisureX is its sibling from the shop floor: a **QC lot book / inspection card**. Same family DNA, own personality.

Family DNA (copy from DA7016 Second Read app.css/landing.css):
- Warm paper background `#fbfaf8`, panels `#fffdf8`, ink `#222222`, muted `#6b6862`, rules `#e4e0d8`.
- Headings (h1, h2, page titles, big numbers) in `Georgia, "Times New Roman", serif`, weight 500, letter-spacing -0.6px (h1 -1px). Body stays IBM Plex Sans (already shipped as plex.woff2). Lot ids, part codes, piece counts in `"IBM Plex Mono", ui-monospace, monospace` tabular figures.
- Panels: 1px rule border, radius 8px, no shadow, except ONE signature object (below).

VisureX's own personality:
1. **Ink colour = workshop blue-black `#1d2b3a`** for links, selected tab and the single filled main button (Second Read uses red pen; we use the inspector's blue ballpoint). Hover `#14202c`.
2. **Ledger ruling.** Lot register, parts list, NCR list and handover look like a ruled lot book: faint horizontal rules `#ebe6dc` every row (48px), a single thin vertical margin line in muted red `#c9a19c` 56px from the left edge of the table panel, lot ids in mono in that left margin column. No zebra stripes.
3. **Rubber-stamp status.** Lot and NCR outcome badges look like ink stamps: transparent fill, 2px border in the status colour, radius 4px, Georgia italic 15px, letter-spacing .3px, rotated -2deg. Accepted `#1e6b3f`, On hold `#8a5a00`, Rejected `#b3261e`, Closed `#1d2b3a`. Only on outcomes a PERSON decided (DESIGN_SYSTEM colour rule). Part status pills (Assisting/Shadowing/Collecting/Manual/Suspended) stay calm flat pills, not stamps.
4. **The hang tag is the one signature object** (bench). Keep the existing tag colours (steel / amber / charcoal hatch). Give it a real tag shape: notched top-left corner (`clip-path`), a punched hole circle (12px, paper colour, 1px rule) near the notch, a very slight -1deg tilt, and the only shadow in the app: `0 1px 2px #2222220d, 0 16px 32px -18px #1d2b3a40`. Verdict word in Georgia 500.
5. **Numbers like a tally.** Today/This-week number panels: label in Plex 13px muted sentence case, number in Georgia 44px, context line under. No icons.
6. **Top bar.** "VisureX" wordmark in Georgia 22px ink, factory name in Plex muted, thin 1px rule under the bar. "Sample data" pill: dashed 1px border, muted, Plex 12px (reads like a pencil note). Tabs: Plex 15px, selected = ink + 2px ink underline.
7. **Sign-in page** (first impression). Left column: Georgia 48px headline "Your inspection lot book, without the paper." one-line lede, then the 3 role tiles as index-card panels (thin top border in ink, name in Georgia 20px, role + one line). Right column: the hang tag rendered large ("Look here", amber) tilted, as the hero object, with a tiny caption "Sample tag". Quiet links below: More people, Single-photo demo, About.
8. **Buttons.** Main: filled ink, white Plex 15px 600, radius 6px, 44px high (bench 88px). Secondary: text button in ink with underline on hover only. Defect button stays ink-outlined, never red fill.

## Forbidden
Gradients, glow, emoji, ALL-CAPS labels, middle-dot meta strings, icons per row, hover lift, card shadows (except the tag), more than these colours, centred body text, any new animation except the existing tag stamp-in.

## Done
1. Edit app/static/tokens.css + demo.css (+ templates for the sign-in hero and stamp/ledger classes). Keep /classic untouched.
2. Run only `python -m pytest app -q` (owner said: no screenshot testing). Must pass.
3. Commit "UI: lot-book character pass" as the owner (no AI lines), push branch ui/character, open PR to main.
4. Deploy: first a Vercel PREVIEW. Open it once in the browser: sign-in, lead Today, bench, register, NCR. If it renders correctly and it is before 11:00 AM IST, promote to production (`vercel promote <preview-url>`) and merge the PR. If not ready by 11:00, STOP and leave production as is.
5. Fallback (current good production): https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app ; if anything looks wrong after promote: `vercel rollback https://visurex-onboarding-90o5xpdgq-basavarajnaduvinamani34-1831.vercel.app`.
6. Report in 5 lines: preview URL, production status, fallback URL, pytest result.
