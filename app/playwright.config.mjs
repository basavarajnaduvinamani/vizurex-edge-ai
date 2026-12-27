import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { defineConfig } from '@playwright/test';

const dataDir = mkdtempSync(join(tmpdir(), 'visurex-e2e-'));
const port = Number(process.env.VISUREX_E2E_PORT || 8765);
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Invalid VISUREX_E2E_PORT');
const remoteBaseURL = process.env.BASE_URL;
const baseURL = remoteBaseURL || `http://127.0.0.1:${port}`;
const plantDir = mkdtempSync(join(tmpdir(), 'visurex-plant-e2e-'));
const benchDir = mkdtempSync(join(tmpdir(), 'visurex-bench-e2e-'));
const decisionDir = mkdtempSync(join(tmpdir(), 'visurex-decision-e2e-'));
const fixtureDir = mkdtempSync(join(tmpdir(), 'visurex-fixture-e2e-'));
const hostedDir = mkdtempSync(join(tmpdir(), 'visurex-hosted-e2e-'));

export default defineConfig({
  testDir: './e2e',
  testIgnore: '**/live/**',
  use: {
    baseURL,
    browserName: 'chromium',
    launchOptions: process.env.VISUREX_CHROMIUM
      ? { executablePath: process.env.VISUREX_CHROMIUM }
      : {},
    screenshot: 'only-on-failure',
    viewport: { width: 1920, height: 1080 },
  },
  webServer: remoteBaseURL ? undefined : [{
    command: `python -m visurex_app serve --mode demo --port ${port}`,
    url: `${baseURL}/healthz`,
    env: {
      VISUREX_DATA_DIR: dataDir,
      VISUREX_DB: join(dataDir, 'demo.sqlite'),
    },
    reuseExistingServer: false,
  }, {
    command: `python e2e/seed_plant.py && python -m visurex_app serve --mode plant --port ${port + 1}`,
    url: `http://127.0.0.1:${port + 1}/healthz`,
    env: { VISUREX_DATA_DIR: plantDir },
    reuseExistingServer: false,
  }, {
    command: `python e2e/seed_plant.py && python -m visurex_app serve --mode plant --port ${port + 2}`,
    url: `http://127.0.0.1:${port + 2}/healthz`,
    env: { VISUREX_DATA_DIR: benchDir },
    reuseExistingServer: false,
  }, {
    command: `python e2e/seed_plant.py --decision && python -m visurex_app serve --mode plant --port ${port + 3}`,
    url: `http://127.0.0.1:${port + 3}/healthz`,
    env: { VISUREX_DATA_DIR: decisionDir },
    reuseExistingServer: false,
  }, {
    // T-B11 "data present" site: fixture model, KolektorSDD2 pack, breakdown and latency data.
    command: `node scripts/copy_ort.mjs && python e2e/fixture_site.py ${join(fixtureDir, 'site')} && python -m visurex_app serve --mode demo --port ${port + 4}`,
    url: `http://127.0.0.1:${port + 4}/healthz`,
    env: {
      VISUREX_DATA_DIR: fixtureDir,
      VISUREX_DB: join(fixtureDir, 'demo.sqlite'),
      VISUREX_DEMO_DIR: join(fixtureDir, 'site/demo'),
      VISUREX_REVIEWER_DIR: join(fixtureDir, 'site/reviewer'),
    },
    reuseExistingServer: false,
  }, {
    // T-B14 hosted reviewer build (as on Vercel): old demo routes closed, branded error pages.
    command: `python -m visurex_app serve --mode demo --port ${port + 5}`,
    url: `http://127.0.0.1:${port + 5}/healthz`,
    env: {
      VISUREX_HOSTED: '1',
      VISUREX_DATA_DIR: hostedDir,
      VISUREX_DB: join(hostedDir, 'demo.sqlite'),
    },
    reuseExistingServer: false,
  }],
});
