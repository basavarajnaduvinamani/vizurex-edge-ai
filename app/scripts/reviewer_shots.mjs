import {mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {createRequire} from 'node:module';
const require = createRequire(process.env.VISUREX_PLAYWRIGHT_PACKAGE || resolve('package.json'));
const {chromium} = require('@playwright/test');
const [card, base, ...routes] = process.argv.slice(2);
if (!card || !base || !routes.length) throw Error('Usage: reviewer_shots.mjs CARD BASE /route ...');
const browser = await chromium.launch(process.env.VISUREX_CHROMIUM ? {executablePath:process.env.VISUREX_CHROMIUM} : {});
const folder = resolve('../build/reports/shots',card);
await mkdir(folder,{recursive:true});
try {
  for (const route of routes) {
    for (const [width,height,scale] of [[1440,900,1],[390,844,1]]) {
      const context = await browser.newContext({viewport:{width,height},deviceScaleFactor:scale,isMobile:width===390,reducedMotion:'no-preference'});
      const page = await context.newPage();
      if (route==='/bench') await context.request.post(new URL('/reviewer/enter',base).href);
      const response = await page.goto(new URL(route,base).href);
      if (!response.ok()) throw Error(route+' HTTP '+response.status());
      await page.evaluate(()=>document.fonts.ready);
      await page.waitForTimeout(1500);
      const slug=route.replace(/^\//,'').replace(/[^a-zA-Z0-9]+/g,'-') || 'overview';
      await page.screenshot({path:resolve(folder,slug+'_'+width+'x'+height+'.png')});
      if (width===390) await page.screenshot({path:resolve(folder,slug+'_390_full.png'),fullPage:true});
      await context.close();
    }
  }
} finally {await browser.close();}
