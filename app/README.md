# Run the VisureX demo

From the repository root in PowerShell, with Python installed:

```powershell
python -m pip install -r app/requirements.txt && python -m app serve
```

Open http://localhost:8000. Choose a demo role. The Owner can reset the sample
plant. Roles share the same sample workspace within one browser session.
SQLite lives in the system temp directory by default. Set VISUREX_DB to a
different database path to run independently.

The one-command local setup runs with seeded sample verdicts on a clean clone.
To enable browser ONNX and the older single-photo demo, build the classic
assets using deploy/onboarding/README.md. The server uses
artifacts/onboarding/dist by default, or the directory in VISUREX_CLASSIC.

```powershell
python -m pytest app/test_demo.py -q
$env:VISUREX_TEST_URL = 'http://127.0.0.1:8000'
node app/walkthrough.mjs
```

Tests require pytest and httpx. Install the browser test dependencies using
npm ci in deploy/onboarding and install Playwright Chromium, or set
VISUREX_CHROMIUM to an installed Chromium executable.

## Existing Vercel project

With current classic assets built and the existing project link available:

```powershell
python -B app/stage_vercel.py --name demo-sprint-vercel-final
cd artifacts/demo-sprint-vercel-final
vercel project inspect --non-interactive
vercel deploy --prod --yes
```

The staging command writes a fresh upload directory and serves classic ONNX
files through the static public directory. Check that the selected project is
the existing VisureX project before deploying. After deployment, check the
role tiles at the root and open the classic Inspect screen at /classic.
