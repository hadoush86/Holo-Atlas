// Collect the official boundary-data links (zip) of every NZ wine GI from the IPONZ register pages.
// Run: NODE_PATH=$(npm root -g) node pipeline/src/fetch_nz_boundary_links.js
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
(async () => {
  const reg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'raw', 'nz_gi_register.json')));
  const b = await chromium.launch(); const p = await b.newPage();
  const out = {};
  for (const r of reg.rows) {
    if (r.kind !== 'Wine') continue;
    const slug = r.name.split(' / ')[0].toLowerCase().replace(/[’']/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const url = `https://www.iponz.govt.nz/get-ip/geographical-indications/register/${slug}/`;
    try {
      await p.goto(url, { waitUntil: 'networkidle', timeout: 90000 });
      const links = await p.locator('a').evaluateAll(as => as.map(a => a.href).filter(h => /GIRegister\/.+\.zip$/i.test(h)));
      const local = await p.locator('body').innerText();
      const m = local.match(/Local geographical indications?\s*\n([\s\S]{0,400}?)\n\s*(Documentation|History)/);
      out[r.ip_number] = { name: r.name, page: url, zip: [...new Set(links)], local_section: m ? m[1].trim() : null };
      console.log(r.ip_number, r.name, links.length);
    } catch (e) { out[r.ip_number] = { name: r.name, page: url, error: e.message.slice(0, 200) }; console.log('ERR', r.name); }
    await p.waitForTimeout(1500);
  }
  fs.writeFileSync(path.join(__dirname, '..', 'raw', 'nz_gi_boundary_links.json'), JSON.stringify({ accessed: new Date().toISOString().slice(0, 10), gis: out }, null, 1));
  await b.close();
})();
