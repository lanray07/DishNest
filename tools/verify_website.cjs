const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const modules = process.env.DISHNEST_NODE_MODULES || 'C:/Users/User/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const { chromium } = require(path.join(modules, 'playwright'));
const evidenceDir = process.env.DISHNEST_QA_DIR || path.join(root, 'artifacts');
fs.mkdirSync(evidenceDir, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.DISHNEST_BROWSER_EXECUTABLE ? {executablePath: process.env.DISHNEST_BROWSER_EXECUTABLE} : {}) });
  const results = [];
  const snapshot = () => JSON.parse(execFileSync('python', ['tools/website_evidence.py', '--inputs'], { cwd: root, encoding: 'utf8' }));
  const inputs = snapshot();
  const help = JSON.parse(fs.readFileSync(path.join(root, 'localisation/website-help.json')));
  const guides = JSON.parse(fs.readFileSync(path.join(root, 'localisation/website-guides.json')));
  const manifest = JSON.parse(fs.readFileSync(path.join(root, 'website/locale-manifest.json')));
  if (Object.keys(help).length !== 17 || JSON.stringify(Object.keys(help)) !== JSON.stringify(manifest.help_locales))
    throw new Error('Incomplete help locales');
  const slugs = ['weekly-meal-planning', 'shopping-lists', 'voice-cooking'];
  for (const tag of Object.keys(help)) {
    for (const slug of slugs) {
      if (!guides[tag]?.[slug] || !fs.existsSync(path.join(root, 'website', tag, slug + '.html')))
        throw new Error('Missing localized guide ' + tag + '/' + slug);
    }
  }
  let passed = false;
  try {
    for (const [device, width, height] of [['desktop', 1440, 1000], ['phone', 390, 844]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('console', message => { if (['error', 'warning'].includes(message.type())) errors.push(message.text()); });
      const response = await page.goto('http://127.0.0.1:8765', { waitUntil: 'load' });
      if (response.status() !== 200) throw new Error('Homepage did not return HTTP 200');
      await page.locator('h1').waitFor();
      const identity = (await page.title()).includes('DishNest') && page.url().startsWith('http://127.0.0.1:8765');
      if (!identity) throw new Error('Unexpected page identity');
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      const brokenImages = await page.locator('img').evaluateAll(images => images.filter(i => !i.complete || !i.naturalWidth).map(i => i.src));
      await page.getByText('Can I access saved recipes offline?', { exact: true }).click();
      const answerVisible = await page.locator('details[open]').count();
      await page.getByRole('link', { name: 'Français', exact: true }).click();
      await page.waitForURL('**/fr/index.html');
      await page.getByText('Puis-je consulter mes recettes hors connexion ?', { exact: true }).click();
      const frenchFaqOpened = await page.locator('details[open]').count() === 1;
      await page.getByRole('link', { name: 'English', exact: true }).click();
      await page.waitForURL('**/index.html');
      const links = await page.locator('a[href]').evaluateAll(a => a.map(n => n.href));
      for (const url of [...new Set(links)].filter(url => url.startsWith('http://127.0.0.1:8765') && !url.includes('#'))) {
        if ((await page.request.get(url)).status() !== 200) throw new Error(`Broken page link: ${url}`);
      }
      await page.screenshot({ path: path.join(evidenceDir, `website-${device}.png`), fullPage: true });
      const checkedPages = [];
      const commands = new Map();
      const helpCommands = new Map();
      for (const entry of fs.readdirSync(path.join(root, 'website'), { recursive: true }).filter(file => file.endsWith('.html'))) {
        const file = entry.split(path.sep).join('/');
        const slug = path.basename(file, '.html');
        const french = file.startsWith('fr/');
        const locale = file.includes('/') ? file.split('/')[0] : 'en-GB';
        const alternate = locale !== 'en-GB' ? 'en-GB' : 'fr';
        const expectedAlternate = locale !== 'en-GB' ? `/${slug}.html` : `/fr/${slug}.html`;
        const changedResponse = await page.goto(`http://127.0.0.1:8765/${file}`, { waitUntil: 'load' });
        const text = await page.locator('main').innerText();
        if (slug === 'index') {
          const menu = page.locator('.languages');
          await menu.locator('summary').click({timeout: 3000});
          const targets = await menu.locator('a').evaluateAll(links =>
            links.map(a => [a.lang, a.hreflang, new URL(a.href).pathname, a.offsetWidth]));
          const locales = [...manifest.generated_locales, ...manifest.help_locales];
          if (locales.length !== 19 || !locales.includes(locale) || targets.length !== 18 ||
              !locales.filter(t => t !== locale).every(t => targets.some(([lang, alt, url, size]) =>
                lang === t && alt === t && size > 0 && url === (t === 'en-GB' ? '/index.html' : '/' + t + '/index.html'))))
            throw new Error('Missing language link on ' + file);
          if (help[locale]) {
            if (await page.locator('footer a[href="support.html"]').innerText() !== help[locale].title ||
                await page.locator('footer a[href="support.html#privacy"]').count() !== 1 ||
                !fs.existsSync(path.join(root, 'website', locale, 'support.html')))
              throw new Error('Missing local help link on ' + file);
            const copy = JSON.parse(fs.readFileSync(path.join(root, 'marketing', 'listing-' + locale + '.json')));
            const direction = await page.locator('html').getAttribute('dir');
            const normalize = value => value.split(/\s+/).join(' ');
            if (direction !== (locale === 'ar' ? 'rtl' : 'ltr') ||
                ![copy.title, copy.short_description, ...copy.feature_bullets, copy.full_description]
                  .every(part => normalize(text).includes(normalize(part))))
              throw new Error('Incorrect localized content on ' + file);
          }
        }
        await page.evaluate(() => document.fonts.ready.then(() => true));
        const pageOverflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
        const images = await page.locator('img').evaluateAll(nodes => nodes.filter(i => !i.complete || !i.naturalWidth).map(i => i.src));
        const meaningful = text.trim().length > 80 && await page.locator('h1').count() === 1 && (await page.title()).includes('DishNest');
        const expected = slug === 'privacy'
          ? (french ? ['identifiants Amazon', '64 Mo', 'compteurs d’utilisation'] : ['receipt identifiers', '64 MB total limit', 'optional usage counts']).every(term => text.includes(term))
          : slug === 'pricing' ? text.includes(french ? 'achats sont désactivés' : 'Purchases remain disabled') : true;
        if (help[locale] && (slug === 'index' || slugs.includes(slug))) {
          for (const target of slugs.filter(name => name !== slug)) {
            const link = page.locator('main a[href="' + target + '.html"]');
            if (await link.count() !== 1 || !(await link.isVisible()) ||
                await link.innerText() !== guides[locale][target].title)
              throw new Error('Missing local guide link on ' + file);
          }
          if (slug !== 'index') {
            const guide = guides[locale][slug];
            if (slug === 'voice-cooking') {
              commands.set(locale, await page.locator('main .commands').innerText());
              if (!(await page.locator('main aside').innerText()).trim()) throw new Error('Missing timer warning ' + file);
            }
            if (await page.locator('h1').innerText() !== guide.title ||
                !guide.paragraphs.every(part => text.includes(part)) ||
                await page.locator('html').getAttribute('dir') !== (locale === 'ar' ? 'rtl' : 'ltr') ||
                await page.locator('footer a[href="support.html"]').innerText() !== help[locale].title)
              throw new Error('Wrong guide content on ' + file);
          }
        }
        if (slug === 'support' && help[locale]) {
          helpCommands.set(locale, await page.locator('#voice p').last().innerText());
          const {qualifier, ...copy} = help[locale];
          if (!Object.values(copy).every(value => text.includes(value)) ||
              await page.locator('html').getAttribute('dir') !== (locale === 'ar' ? 'rtl' : 'ltr') ||
              await page.locator('aside a[href="https://github.com/lanray07/DishNest/issues"]').count() !== 1 ||
              await page.locator('footer a[href="https://github.com/lanray07/DishNest/blob/main/PRIVACY.txt"]').count() !== 1)
            throw new Error('Incorrect help copy or links on ' + file);
          for (const id of ['backup', 'voice', 'premium', 'privacy', 'counts']) {
            const link = page.locator('main a[href="#' + id + '"]');
            await link.click({timeout: 3000});
            if (!page.url().endsWith('#' + id) || await link.innerText() !== await page.locator('#' + id + ' h2').innerText() ||
                await page.locator('#' + id + ' p').count() < 1)
              throw new Error('Broken help topic on ' + file + '#' + id);
          }
        } else if (['privacy', 'support'].includes(slug)) {
          for (const [label, href] of [[french ? 'Assistance sur GitHub' : 'GitHub support', 'https://github.com/lanray07/DishNest/issues'], [french ? 'Confidentialité sur GitHub' : 'Privacy information on GitHub', 'https://github.com/lanray07/DishNest/blob/main/PRIVACY.txt']]) {
            if (await page.getByRole('link', {name: label, exact: true}).getAttribute('href') !== href) throw new Error(`Wrong GitHub link: ${slug}/${label}`);
          }
        }
        if (changedResponse.status() !== 200 || !meaningful || !expected || pageOverflow || images.length)
          throw new Error(`Changed page failed: ${file}/${device} overflow=${pageOverflow} meaningful=${meaningful}`);
        const languageVerified = await page.evaluate(({ locale, alternate, expectedAlternate }) => {
          const switchLink = document.querySelector(`nav a[hreflang="${alternate}"]`);
          return document.documentElement.lang === locale && switchLink?.lang === alternate &&
            new URL(switchLink.href).pathname === expectedAlternate;
        }, { locale, alternate, expectedAlternate });
        if (!languageVerified) throw new Error(`Language navigation failed: ${file}`);
        if (french && slug === 'index' || !help[locale] && ['privacy', 'support'].includes(slug))
          await page.screenshot({ path: path.join(evidenceDir, `${french ? 'fr-' : ''}${slug}-${device}.png`), fullPage: false });
        const renderedViewport = await page.evaluate(() => ({ width: innerWidth, height: innerHeight }));
        if (renderedViewport.width !== width || renderedViewport.height !== height) throw new Error(`Wrong viewport: ${file}/${device}`);
        const navigation = await page.evaluate(() => ({
          navigationVisible: document.querySelectorAll('nav a').length > 0 && [...document.querySelectorAll('nav a')].every(a => a.getBoundingClientRect().width > 0 && a.getBoundingClientRect().height > 0),
          skipLinkPresent: !!document.querySelector('a[href="#main"]'),
          landmarkPresent: !!document.querySelector('main#main')
        }));
        if (!navigation.navigationVisible || !navigation.skipLinkPresent || !navigation.landmarkPresent) throw new Error(`Navigation inaccessible: ${file}/${device}`);
        checkedPages.push({ file, title: await page.title(), http: changedResponse.status(), viewportWidth: renderedViewport.width, viewportHeight: renderedViewport.height, overflow: pageOverflow, contentVerified: true, brokenImages: images, languageVerified, ...navigation });
      }
      for (const tag of Object.keys(help)) {
        if (!commands.get(tag) || commands.get(tag) !== helpCommands.get(tag))
          throw new Error('Voice guide and help commands differ for ' + tag);
      }
      const result = { device, identity, http: response.status(), overflow, brokenImages, pageErrors: errors, faqOpened: answerVisible > 0, frenchFaqOpened, checkedPages, browserPath: 'Playwright Chromium', evidenceDir };
      results.push(result);
      if (overflow || brokenImages.length || errors.length || !answerVisible || !frenchFaqOpened) throw new Error(`Website verification failed: ${device}`);
      await page.close();
    }
    if (JSON.stringify(inputs) !== JSON.stringify(snapshot())) throw new Error('Website inputs changed during verification');
    passed = true;
  } finally {
    await browser.close();
    fs.writeFileSync(path.join(root, 'artifacts/website-verification.json'), JSON.stringify({passed, verifiedAt: new Date().toISOString(), inputs, results}, null, 2));
  }
  console.log(JSON.stringify(results));
})().catch(error => { console.error(error); process.exitCode = 1; });
