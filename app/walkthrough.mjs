import assert from 'node:assert/strict';
import {mkdir} from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const {chromium} = await import(process.env.VISUREX_PLAYWRIGHT ?
  pathToFileURL(process.env.VISUREX_PLAYWRIGHT).href : '../deploy/onboarding/node_modules/playwright/index.mjs');

const base = process.env.VISUREX_TEST_URL || 'http://127.0.0.1:8765';
const browser = await chromium.launch({
  executablePath: process.env.VISUREX_CHROMIUM || undefined,
  args: ['--no-sandbox'],
});
const target = 'build/reports/shots/demo';
await mkdir(target,{recursive:true});

try {
  for (const [label,viewport] of [['desktop',{width:1920,height:1080}]]) {
    const context = await browser.newContext({viewport, reducedMotion:'reduce'});
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    async function go(route) {
      const response = await page.goto(base+route);
      assert.equal(response.status(),200,route);
    }
    async function shot(labelForScreen) {
      await page.evaluate(() => document.fonts.ready);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), page.url());
      await page.screenshot({path:path.join(target,label+'-'+labelForScreen+'.png')});
    }
    async function sign(person) {
      await go('/');
      await page.getByRole('button',{name:new RegExp('Sign in as '+person)}).click();
      await page.waitForURL('**/today');
    }
    async function post(labelForButton) {
      await page.getByRole('button',{name:labelForButton,exact:true}).click();
    }
    await go('/');
    await shot('sign-in');
    await sign('Ananya');
    await post('Reset demo');
    await go('/reports');
    await shot('weekly');
    await go('/audit/L-112');
    await shot('audit');
    await sign('Meera');
    await shot('lead-today');
    await go('/settle');
    await shot('settle');
    await go('/handover');
    await shot('handover');
    await go('/station');
    await shot('station');
    await go('/parts');
    await shot('parts');
    await go('/import');
    await shot('import');
    await post('Import sample parts as Manual');
    await page.getByText('SP-101 · Spacer').waitFor();
    await go('/register');
    await shot('register');
    const download = page.waitForEvent('download');
    await page.getByRole('link',{name:'Export Excel'}).click();
    assert.equal((await download).suggestedFilename(),'visurex-sample-register.xlsx');
    await sign('Kiran');
    await shot('inspector-today');
    await go('/bench');
    await shot('lot-picker');
    await go('/bench/L-115');
    for (let i=1;i<=32;i++) {
      await post('Capture sample piece');
      if(i===9){
        await shot('bench');
        await post('Open flag check');
        await shot('flag-check');
        await page.keyboard.press('Escape');
        await post('Defect');
      } else if (i===27) {
        await post('Defect');
      } else {
        await post('Glanced: no issue');
      }
    }
    await page.getByRole('link',{name:'Lot decision'}).click();
    await post('Record lot decision');
    await page.locator('.status').getByText('On hold').waitFor();
    await shot('decision');
    await sign('Meera');
    await go('/decision/L-115');
    await post('Send to sort');
    await shot('sort');
    await page.getByLabel('Good',{exact:true}).fill('118');
    await page.getByLabel('Defect',{exact:true}).fill('2');
    await post('Draft nonconformance record');
    await page.getByText('Suggested quantities', {exact:false}).waitFor();
    await shot('ncr-draft');
    await page.getByLabel('Confirm suggested fields').check();
    await post('Submit record');
    await post('Record containment');
    await post('Open re-inspection lot');
    for(let i=0;i<2;i++){
      await post('Capture sample piece');
      await post('Okay');
      await post('Tap again: Okay');
    }
    await page.getByRole('link',{name:'Lot decision'}).click();
    await post('Record lot decision');
    await go('/record/NCR-03');
    await page.locator('.status').getByText('Closed').waitFor();
    await go('/ncr');
    await shot('ncr-list');
    await go('/record/NCR-01');
    await shot('ncr-closed');
    await go('/part/B-40?tab=Evidence');
    await shot('part-evidence');
    await go('/part/M8');
    await shot('part-suspended');
    await go('/part/P-3');
    await shot('part-critical');
    await go('/about');
    await shot('about');
    await go('/classic/');
    await page.locator('#view-home h1').waitFor();
    await page.locator('[data-route=inspect]').first().click();
    await page.locator('#view-inspect h1').waitFor();
    if (label === 'desktop' && process.env.VISUREX_TEST_ONNX === '1') {
      await sign('Ananya');
      await post('Reset demo');
      await sign('Kiran');
      await go('/bench/L-115');
      const image = await page.request.get(base+'/classic/samples/test-normal-200.png');
      assert.equal(image.status(),200);
      await page.locator('#browser-capture input[type=file]').setInputFiles({
        name:'washer.png', mimeType:'image/png', buffer:await image.body(),
      });
      await post('Check photo');
      await page.getByText('Browser advice',{exact:true}).waitFor({timeout:90000});
      await page.getByText('Camera photo',{exact:true}).waitFor();
      await shot('browser-advice');
      console.log('Browser ONNX advice passed');
    }
    assert.deepEqual(errors,[]);
    console.log(label+' walkthrough passed');
    await context.close();
  }
} finally {
  await browser.close();
}
