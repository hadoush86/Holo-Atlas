// Export OIV database (wine production + vineyard surface area, all countries, all years) via the official
// Power BI report "Export data" function on https://www.oiv.int/what-we-do/data-discovery-report.
// Run: NODE_PATH=$(npm root -g) node pipeline/src/fetch_oiv.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1100 }, acceptDownloads: true });
  const p = await ctx.newPage();
  await p.goto('https://www.oiv.int/what-we-do/data-discovery-report', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.waitForTimeout(20000);
  try { await p.getByText('No, thanks').click({timeout:3000}); } catch(e){}
  const f = p.frames().find(x => x.url().includes('reportEmbed'));
  const dds = f.locator('.slicer-dropdown-menu');
  async function pick(i, vals) {
    await dds.nth(i).click(); await p.waitForTimeout(1500);
    const pop = f.locator('.slicer-dropdown-popup:visible');
    let first = true;
    for (const v of vals) {
      await pop.locator('.slicerItemContainer', { hasText: new RegExp('^' + v + '$') }).click({ modifiers: first ? [] : ['Control'] });
      first = false; await p.waitForTimeout(1500);
    }
    await dds.nth(i).click(); await p.waitForTimeout(3000);
    console.log('set', i, await dds.nth(i).innerText());
  }
  await pick(2, ['Vineyard', 'Wine']);
  await pick(3, ['Production', 'Surface Area']);
  await p.waitForTimeout(5000);
  const vis = f.locator('.tableEx, .pivotTable').first();
  await vis.hover();
  await f.locator('button[aria-label="More options"]').last().click({ force: true });
  await p.waitForTimeout(1000);
  await f.locator('[role="menuitem"]', { hasText: 'Export data' }).click();
  await p.waitForTimeout(2000);
  await f.getByText('Summarized data', {exact:true}).click(); await p.waitForTimeout(1500);
  console.log('disabled?', await f.getByRole('button', { name: 'Export', exact: true }).isDisabled());
  const btns = await f.locator('[role="dialog"] button').allInnerTexts(); console.log('buttons', btns);
  const [dl] = await Promise.all([
    p.waitForEvent('download', { timeout: 240000 }),
    f.getByRole('button', { name: 'Export', exact: true }).dispatchEvent('click'),
  ]);
  const out = require('path').join(__dirname, '..', 'raw', 'oiv_wine_vineyard.xlsx');
  await dl.saveAs(out); console.log('saved', dl.suggestedFilename());
  await b.close();
})().catch(e => { console.error('ERR', e.message.slice(0,2500)); process.exit(1); });
