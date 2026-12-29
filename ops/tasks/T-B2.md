# T-B2: Reviewer shell (styles, layout, nav + tour stepper, Enter as reviewer, tooling)
**Branch:** `build/reviewer-v1` (pull first). **Depends on:** T-B1.

## Goal
Build the shared frame of all four reviewer pages so that it looks exactly like the B2 mock-ups: the wordmark, the nav (Overview / Results & method / Try it / Evidence), the "Reviewer tour · N of 4" stepper with "Next: …", the footer, and the "reviewer preview" mark. Add the §8b entry into the existing demo app, plus the screenshot and Lighthouse tooling that later cards use.

## Files
1. **`app/visurex_app/static/reviewer.css`** (new). Start from the `<style>` blocks of the four mock-ups (`ops/tasks/mockups/B2_*.html`). Merge them into one file, keep the mock-up custom properties (`--bg --ink --ink2 --muted --faint --line --rule --frame --acc --acc-tint --acc-ink --m0..--m4 --sans --cond`) and scope them under `.rv` (the reviewer `<body>` class) so nothing leaks into other pages. Fonts: follow BUILD_INDEX Common rules (Barlow governs): decode the mock-ups' base64 `@font-face` data (aliases VX = Barlow regular/semibold, VXC = Barlow Condensed) into `static/fonts/barlow-*.woff2`, keep the VX/VXC alias names in CSS, add `static/fonts/BARLOW_OFL.txt`. Remove duplicates. Keep it to one file, minified by hand only if it is over 40 KB.
2. **`app/visurex_app/templates/reviewer/base.html`** (new). Standalone: it does not extend `base.html` or `page.html`, so the old look is untouched. It has `<link rel="stylesheet" href="/static/reviewer.css">`, preloads the Barlow regular (VX 400) woff2 only, and has blocks `title`, `main`, `scripts`. It includes `_nav.html` and `_tour.html`. Use `lang="en"`, a skip link and visible focus (DR7).
3. **`templates/reviewer/_nav.html`**: nav as in the mock-ups. The active item comes from the `step` variable. There is no link to `/classic`, `/bench` or `/register` in the main nav.
4. **`templates/reviewer/_tour.html`**: the stepper ("Reviewer tour · {step} of 4", "Next: {label}") and the bottom "Step N of 4 / Next" card. Mark step numbers with `data-ui-ordinal` (see the T-B1 test). Use `aria-current="step"`. It must work without JS.
5. **`app/visurex_app/routes/reviewer.py`** (new) with `build_router(ident, env)`, included in `app/main.py` **above** `@app.get("/")` and the catch-all `/{screen}`. In this card:
   - `GET /results`, `GET /evidence`: stub pages that extend `reviewer/base.html` with the title only (filled in T-B3 and T-B5).
   - **Enter as reviewer (§8b Entry):** `POST /reviewer/enter` calls `ident(request)`, sets `request.session["user"] = "inspector"` (the seeded demo inspector; this is the demo-mode form of `set_user`; one role per session) and redirects 303 to `/bench`. `POST /reviewer/lot-book` sets `request.session["user"] = "lead"` (it replaces the inspector; it never holds two roles) and redirects 303 to `/register`. Change no role checks. DemoGuard (30 writes, reset per session epoch) stays as it is. Lead-PIN actions are not linked from the tour.
   - The `/` route stays the old home until T-B3 replaces it.
6. **One allowed edit to `templates/page.html`:** when a reviewer session is active (`session["reviewer"] = True`, set by `/reviewer/enter`), show a slim bar on the existing seeded pages. It reads "Demo data, fictional factory", has a "Back to the review" link to `/evidence`, and on Bench has a "Open the Lot book (switches to the demo QA lead)" form button posting to `/reviewer/lot-book`. Put any styles in `reviewer.css`, loaded only when that flag is set. No other changes to the old pages.
7. **`app/scripts/reviewer_shots.mjs`** (new, Playwright 1.51.1 is already a devDependency). Usage: `node scripts/reviewer_shots.mjs <CARD-ID> <base-url> /route1 /route2 …`. For each route it writes `build/reports/shots/<CARD-ID>/<slug>_1440x900.png` (viewport 1440x900) and `<slug>_390x844.png` (viewport 390x844, deviceScaleFactor 3, isMobile), both above the fold, plus `<slug>_390_full.png`. It sets reduced-motion off and waits for fonts.
8. **`app/scripts/landing_budget.mjs`** (new). Runs `npx -y lighthouse@12 <url> --only-categories=performance --form-factor=mobile --throttling-method=simulate --output=json` (Lighthouse's default mobile throttle is Slow 4G, mid-tier phone, cold cache). Writes `build/reports/lighthouse/<CARD-ID>-landing.json` and exits non-zero unless LCP <= 3000 ms **and** `total-byte-weight` <= 153600 bytes (150 KB).
   - **Baseline now:** run it against today's production landing `https://visurex-demo.vercel.app/` (read-only, no deploy) and record LCP and bytes in the report as the §8b baseline.
9. **Tests, `app/tests/test_reviewer_shell.py`:**
   - `/results` and `/evidence` return 200 with `reviewer.css` and no inline style or script.
   - The `/reviewer/enter` session is `inspector` and `/bench` opens. After `/reviewer/lot-book` the session is `lead` and `/register` opens. A lead-PIN decision still needs the PIN.
   - The nav has no `/classic` link.
   - `/today`, `/bench`, `/register` and `/classic` behave as before (the existing tests prove it).

## Acceptance
C1-C5. Shots: `/results` and `/evidence` stubs, plus `/bench` with the demo banner, at both sizes. The report includes the baseline Lighthouse numbers.

## Cut-line
This card must finish by about 07:00 Dec 27 so that T-B3 can meet 12:00. If it runs late, drop step 6 (the banner) to T-B6, but never drop the Enter route.
