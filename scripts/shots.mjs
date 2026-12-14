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

const pages = PAGES.length
  ? PAGES
  : [
      'index', 'mijn-verhaal', 'coaching', 'resultaten', 'videos', 'blog', 'calculator', 'kennismaken', 'privacy',
      'blog/wat-een-check-in-je-oplevert', 'blog/je-eerste-weken-in-de-gym', 'blog/afvallen-zonder-alles-te-schrappen',
    ];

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

let fouten = 0;
for (const slug of pages) {
  for (const [naam, w, h, mobiel] of views) {
    const page = await browser.newPage();
    await page.setViewport({ width: w, height: h, isMobile: mobiel, hasTouch: mobiel, deviceScaleFactor: 1 });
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

await browser.close();
if (fouten) {
  console.error(`${fouten} pagina(s) met horizontale overflow`);
  process.exit(1);
}
