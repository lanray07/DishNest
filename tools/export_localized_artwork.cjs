// Export the local canvas renderer only. No account access, uploads or remote assets.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const http = require('node:http');
const { chromium } = require(path.join(process.env.DISHNEST_NODE_MODULES || 'C:/Users/User/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules', 'playwright'));
const root = path.resolve(__dirname, '..');
const stage = path.join(root, 'build/visual-localization');
const sha = file => crypto.createHash('sha256').update(fs.readFileSync(path.join(root, file))).digest('hex');
const copyPath = 'marketing/visual-localization.json';
const copies = JSON.parse(fs.readFileSync(path.join(root, copyPath), 'utf8'));
const screens = ['recipes','plan','shopping','cooking','import','pantry','recipe-detail','plan'];
(async () => {
  const server = http.createServer((req,res) => {
    const file = path.resolve(stage, '.' + decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (!file.startsWith(stage + path.sep)) { res.writeHead(403).end(); return; }
    try { const data = fs.readFileSync(file); res.setHeader('Content-Type', file.endsWith('.html')?'text/html; charset=utf-8':file.endsWith('.json')?'application/json; charset=utf-8':'image/png'); res.end(data); }
    catch { res.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({headless:true, ...(process.env.DISHNEST_BROWSER_EXECUTABLE ? {executablePath:process.env.DISHNEST_BROWSER_EXECUTABLE} : {})});
    const page = await browser.newPage();
    await page.route('**/*', route => new URL(route.request().url()).hostname === '127.0.0.1' ? route.continue() : route.abort());
    const manifest = [];
    for (const locale of Object.keys(copies)) {
      for (const id of [...Array.from({length:8},(_,i)=>String(i+1).padStart(2,'0')), 'promo']) {
        await page.goto(`http://127.0.0.1:${server.address().port}/index.html?locale=${encodeURIComponent(locale)}&screen=${id}`);
        await page.locator('output[data-testid="ready"]').waitFor();
        const result = await page.locator('output').evaluate(el=>({overflow:el.dataset.overflow,loaded:el.dataset.imagesLoaded}));
        if (result.overflow !== 'false' || result.loaded !== 'true') throw new Error(`Invalid artwork ${locale}/${id}`);
        const href = await page.locator('#export').getAttribute('href');
        if (!href?.startsWith('data:image/png;base64,')) throw new Error('Missing PNG');
        const output = `marketing/screenshots/localized/${locale}/${id}.png`;
        fs.mkdirSync(path.dirname(path.join(root,output)), {recursive:true});
        fs.writeFileSync(path.join(root,output),Buffer.from(href.split(',')[1],'base64'));
        const row = {locale,id,output,sha256:sha(output),overflow:false,images_loaded:true,native_language_approved:false,physical_device_verified:false,release_approved:false,
          icon_sha256:sha('marketing/assets/icon-512.png'),renderer_sha256:sha('tools/prepare_visual_renderer.py'),copy_sha256:sha(copyPath),exporter_sha256:sha('tools/export_localized_artwork.cjs')};
        if(id!=='promo') {const i=Number(id)-1; row.source=`artifacts/screens/localized/${locale}/tablet-${screens[i]}.png`;row.source_sha256=sha(row.source);row.headline=copies[locale].headlines[i];row.subheadline=copies[locale].subheadlines[i];}
        manifest.push(row);
      }
    }
    fs.writeFileSync(path.join(root,'marketing/screenshots/localized/manifest.json'),JSON.stringify(manifest,null,2)+'\n');
    console.log(`Exported ${manifest.length} local artwork files; no store contacted.`);
  } finally { if(browser) await browser.close(); await new Promise(resolve=>server.close(resolve)); }
})().catch(error=>{console.error(error);process.exitCode=1;});
