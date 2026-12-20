# UI CLEANUP (do first, before 9:30 AM IST Mon 21 Dec)
Owner feedback: "The site looks cluttered, confusing, like a random HTML page / AI slop. Fewer things, fewer buttons."
Goal: calm, product-grade screens. Same features, same data, same routes, same tests. This is a visual + layout pass only.

## Rules (apply to every screen)
1. **One job per screen.** Each screen answers one question. Everything else moves behind a tab or a "More" menu.
2. **One filled blue button per screen** (the main action). At most 2 other actions, shown as quiet text buttons. Everything rarer (undo, export, print, reset) goes into a small "More" menu (three-dot or "More" text button) at the top right of the content.
3. **Navigation is role-based and short (max 5 items), styled as tabs, not underlined links.**
   - Inspector: Today, Bench.
   - Senior inspector: Today, Bench, Settle.
   - QA lead: Today, Lots, Parts, Problems (NCR), More (Station, Settle queue, Handover, Audit pack).
   - Owner: This week, Lots, Parts, Problems, More (Station, Audit pack, Import, Reset demo).
   Selected tab = ink text + 2px accent underline; others = muted text, no underline. No link underlines in nav anywhere.
4. **Top bar (56px):** "VisureX" wordmark left; factory name muted next to it; right side = person name + role, click opens "Switch person". Demo notice becomes a small quiet pill in the top bar: "Sample data" (tooltip/About link has the full sentence "Demo factory with sample data. Results are illustrative, not tested on real parts."). Remove the separate full-width banner row.
5. **Footer:** delete it. "About this demo" and "Single-photo demo" move into the person menu and the sign-in page only.
6. **Content width 1040px, centred.** Page title (32px) + one muted line under it max. 48px between sections. No horizontal rules between every block; use white panels (surface, 1px --rule border, radius 6px, no shadow) to group.
7. **Numbers first.** Today pages = a row of max 4 panels, each: label (muted 14px), big number (32px tabular), one line of context, the whole panel is the link. Example lead Today: On hold 1 / To settle 4 of 15 / Waiting tray 1 / Problems open 1. Below: one "Next lot" panel with the single blue "Start next lot" button. Practice sign-off, bench readiness, suspensions go to a single quiet "Bench" status line ("Bench ready. Golden check passed 07:40.") and the Parts page.
8. **Status = one consistent pill** (14px, radius 999, tint background, no border): Assisting (accent tint), Shadowing / Collecting (grey), Suspended (hold tint), Manual (grey outline), Critical (bad-tint text "Check fully"). Lot states: Accepted (ok tint), On hold (hold tint), Rejected (bad tint), In progress (grey). Never raw text in a bordered box.
9. **Tables** (register, parts, NCR list): 15px, row height 48px, header muted 13px sentence case, numbers right-aligned, the row is clickable, no per-row buttons. Max 6 columns visible; the rest live on the detail page. Filters collapse into one search box + one "Filter" menu.
10. **Captions:** remove repeated "Sample image" / "Sample verdict" text under every picture. Instead one small "Sample" corner badge on images and the global pill. Honesty stays: About page and DEMO_SCRIPT keep the full sentence.
11. **Copy:** sentence case, plain verbs, no middle-dot meta strings ("Flat washer W-12, lot L-115", not "Flat washer · L-115"), no "Glanced: no issue" style jargon on buttons. Rename NCR to "Problem report (NCR)" in titles, "Problems" in nav.
12. **Forbidden:** shadows, gradients, emoji, ALL-CAPS labels, hover lift, icons on every row, more than one accent colour, centred body text.

## Screen specifics
- **Sign-in:** title "Try the demo", one line under it. Two groups, 3 tiles total visible: Owner (runs the factory), QA lead (decides lots, owns problems), Inspector (checks pieces). Tile = name, role, one line of what it can do; no initials avatar boxes. "More people" text link reveals Senior inspector + second inspector. Below: "Single-photo demo" and "About" as quiet links.
- **Bench (keep the hang tag as the one bold element):** left = photo (larger, 560px), right = big hang tag + three equal 88px buttons in one row: Defect (ink outline, icon) / Okay / Not sure. Above photo: one line "Lot L-115, flat washer W-12" and a progress bar "Piece 9 of 32, defects 0 of 1 allowed". Waiting tray + reference thumbnail collapse into a small side panel only when relevant. Undo + reason live in "More". Remove the "Lot mode. Confirm each piece..." banner (put it in the empty state only).
- **Flag check overlay:** full-height side sheet, not a floating box over the tag. Two images side by side, labels "This piece" / "Reject sample" / "Good reference", one line of guidance, buttons Defect / Okay inside the sheet.
- **Lot decision:** one sentence result ("2 defects found, 1 allowed. Lot goes on hold."), why-it-is-blocked list if blocked, one blue button. Reject is shown only to lead.
- **Part card:** header = name, code, status pill, one-line reason. Tabs stay (Checks, Views, Limit samples, Drawings, Evidence, Lots). Evidence: two bars with numbers at right end, one line on what unlocks Assisting.
- **NCR detail:** header = id, status pill, one-line summary. Two panels: Details (key/value, max 6) and History (timeline). Actions in one row at the top right.
- **Owner weekly page:** 4 number panels (lots checked, accepted %, problems open, parts on camera advice), one short table "Needs your sign-off", Print in More.
- **Empty states:** one sentence + one action.

## Validation (must pass before deploy)
1. Playwright: take BEFORE screenshots now (1920x1080) for all 24 screens in build/reports/shots/ui-before/, AFTER in build/reports/shots/ui-after/. Same names.
2. Automated clutter check (add `app/test_ui_clutter.py` via Playwright or HTML parse) for every screen: at most 1 `.btn-primary`; at most 3 visible buttons outside the bench decision row and the More menu; nav items <= 5; no element with text-decoration underline inside nav; no footer element; no "Sample image" caption text repeated more than once per page.
3. Run DESIGN_SYSTEM.md 20-item visual QA checklist; write pass/fail per item in the report.
4. All existing pytest + the Playwright walkthrough still pass. DEMO_SCRIPT.md updated for any renamed buttons/nav.
5. Self-critique: look at each AFTER screenshot and remove one more element per screen if it doesn't help the user's one job. Note what you removed.
6. Deploy to https://visurex-demo.vercel.app ONLY if all of the above pass AND it is before 10:00 AM IST. Before deploying, note the current production deployment URL in the report as rollback (`vercel rollback <url>` if anything breaks). Verify home, bench, NCR, /classic live.
7. Report: build/reports/UI_CLEANUP.md with before/after pairs for sign-in, lead Today, bench, flag check, NCR, part evidence, register. Push build/v1.
