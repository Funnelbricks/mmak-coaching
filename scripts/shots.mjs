/**
 * Screenshots of every page, desktop (1440x900) and mobile (390x844), full page.
 *
 *   python -m http.server 8777    (vanuit de repo-root)
 *   node scripts/shots.mjs [basisurl] [uitvoermap] [pagina ...]
 *
 * puppeteer-core komt uit de snoo-instant installatie; deze repo heeft geen npm-deps.
 */
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire('C:/Claude Code/snoo-instant/package.json');
const puppeteer = require('puppeteer-core');

const BASE = process.argv[2] ?? 'http://localhost:8777/';
const OUT = process.argv[3] ?? '.shots';
const PAGES = process.argv.slice(4);
const CHROME = process.env.CHROME_PATH ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const ALLE = [
  'index', 'mijn-verhaal', 'coaching', 'resultaten', 'videos', 'blog', 'calculator', 'kennismaken',
  'privacy', 'cookies', 'algemene-voorwaarden', 'disclaimer',
  'blog/wat-een-check-in-je-oplevert', 'blog/je-eerste-weken-in-de-gym', 'blog/afvallen-zonder-alles-te-schrappen',
];
// 'staten' = de losse toestanden (banner, instellingen, popup, formulier) in plaats van de paginareeks.
const STATEN = PAGES[0] === 'staten';
const pages = STATEN ? [] : PAGES.length ? PAGES : ALLE;

mkdirSync(OUT, { recursive: true });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--hide-scrollbars', '--disable-gpu'],
});

const views = [
  ['desk', 1440, 900, false],
  ['mob', 390, 844, true],
];

/** Keuze al gemaakt + popup pas over 30 dagen: de gewone paginafoto's blijven zo schoon. */
const GEZIEN = {
  mmak_consent: JSON.stringify({ v: 1, media: true, marketing: false, ts: Date.now() }),
  mmak_popup: String(Date.now()),
};

async function nieuwePagina(w, h, mobiel, opslag = GEZIEN) {
  const page = await browser.newPage();
  await page.setViewport({ width: w, height: h, isMobile: mobiel, hasTouch: mobiel, deviceScaleFactor: 1 });
  await page.evaluateOnNewDocument((o) => {
    try {
      localStorage.clear();
      for (const [k, v] of Object.entries(o)) localStorage.setItem(k, v);
    } catch (e) {}
  }, opslag);
  return page;
}

let fouten = 0;
for (const slug of pages) {
  for (const [naam, w, h, mobiel] of views) {
    const page = await nieuwePagina(w, h, mobiel);
    const url = BASE + (slug === 'index' ? '' : `${slug}.html`);
    const naamBestand = slug.replace(/\//g, '-');
    await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });

    // Alles een keer langsscrollen zodat lazy afbeeldingen en reveals klaar zijn.
    await page.evaluate(async () => {
      for (let y = 0; y < document.body.scrollHeight; y += 600) {
        window.scrollTo(0, y);
        await new Promise((r) => setTimeout(r, 80));
      }
      window.scrollTo(0, 0);
    });
    await page
      .waitForFunction(() => Array.from(document.images).every((i) => i.complete), { timeout: 20000 })
      .catch(() => console.warn(`${slug}/${naam}: niet alle afbeeldingen geladen`));
    await wait(2200);

    const over = await page.evaluate(() => ({
      scrollW: document.documentElement.scrollWidth,
      inner: window.innerWidth,
      breed: Array.from(document.querySelectorAll('body *'))
        .filter((el) => el.getBoundingClientRect().right > window.innerWidth + 1)
        .slice(0, 6)
        .map((el) => `${el.tagName.toLowerCase()}.${String(el.className).slice(0, 40)}`),
    }));
    if (over.scrollW > over.inner) {
      fouten += 1;
      console.error(`OVERFLOW ${slug}/${naam}: scrollWidth ${over.scrollW} > ${over.inner} :: ${over.breed.join(' | ')}`);
    }

    await page.screenshot({ path: join(OUT, `${naamBestand}-${naam}.png`), fullPage: true });
    console.log(`${naamBestand}-${naam}.png`);
    await page.close();
  }
}

/* ---------- losse toestanden: banner, instellingen, videovraag, popup, formulier ---------- */
async function staat(naamBestand, w, h, mobiel, opslag, stappen) {
  const page = await nieuwePagina(w, h, mobiel, opslag);
  await stappen(page);
  await page.screenshot({ path: join(OUT, `${naamBestand}.png`) });
  console.log(`${naamBestand}.png`);
  await page.close();
}

if (STATEN) {
  const leeg = {};
  const metKeuze = { mmak_consent: GEZIEN.mmak_consent };
  for (const [naam, w, h, mobiel] of views) {
    // 1. eerste bezoek: de banner
    await staat(`cc-banner-${naam}`, w, h, mobiel, leeg, async (p) => {
      await p.goto(BASE, { waitUntil: 'networkidle2' });
      await wait(1600);
    });

    // 2. instellingenvenster open
    await staat(`cc-instellingen-${naam}`, w, h, mobiel, leeg, async (p) => {
      await p.goto(BASE, { waitUntil: 'networkidle2' });
      await wait(1200);
      await p.click('#cc [data-cc="open"]');
      await wait(900);
    });

    // 3. video achter de toestemming: eerst weigeren, dan een facade aanklikken
    await staat(`cc-video-${naam}`, w, h, mobiel, leeg, async (p) => {
      await p.goto(`${BASE}videos.html`, { waitUntil: 'networkidle2' });
      await wait(1200);
      await p.click('#cc [data-cc="need"]');
      await p.evaluate(() => {
        const b = document.querySelector('.yt-go');
        b.scrollIntoView({ block: 'center' });
        b.click();
      });
      await wait(900);
    });

    // 4. popup na 60 procent scrollen
    await staat(`mail-popup-${naam}`, w, h, mobiel, metKeuze, async (p) => {
      await p.goto(BASE, { waitUntil: 'networkidle2' });
      await wait(1200);
      await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight * 0.7));
      await p.waitForFunction(() => { const el = document.getElementById('pop'); return el && !el.hidden; }, { timeout: 15000 });
      await wait(1200);
    });

    // 5. formulier in de geslaagde toestand (fetch wordt nagebootst, nooit echt naar FormSubmit)
    await staat(`mail-ok-${naam}`, w, h, mobiel, GEZIEN, async (p) => {
      await p.evaluateOnNewDocument(() => {
        window.fetch = function (url) {
          window.__verstuurd = url;
          return Promise.resolve({ ok: true, json: function () { return Promise.resolve({ success: 'true' }); } });
        };
      });
      await p.goto(BASE, { waitUntil: 'networkidle2' });
      await wait(1200);
      await p.evaluate(async () => {
        const f = document.querySelector('form[data-mail]');
        f.scrollIntoView({ block: 'center' });
        f.querySelector('input[name=naam]').value = 'Sem';
        f.querySelector('input[name=email]').value = 'sem@voorbeeld.nl';
        f.querySelector('input[type=checkbox]').checked = true;
        f.requestSubmit();
      });
      await p.waitForFunction(() => document.querySelector('form[data-mail].is-ok'), { timeout: 15000 });
      const url = await p.evaluate(() => window.__verstuurd);
      if (!String(url).includes('formsubmit.co/ajax/')) throw new Error(`verwachtte een FormSubmit-url, kreeg ${url}`);
      await wait(900);
    });
  }
}

await browser.close();
if (fouten) {
  console.error(`${fouten} pagina(s) met horizontale overflow`);
  process.exit(1);
}
