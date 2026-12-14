/**
 * Gedragscontrole van de onderdelen die een schermafdruk niet laat zien:
 * de cookiebanner, de toestemming voor YouTube, de popup en de formulieren.
 *
 *   python -m http.server 8791    (vanuit de repo-root)
 *   node scripts/checks.mjs [basisurl]
 *
 * fetch wordt in de formuliertests nagebootst: er gaat nooit iets echt naar FormSubmit.
 * puppeteer-core komt uit de snoo-instant installatie; deze repo heeft geen npm-deps.
 */
import { createRequire } from 'node:module';
const require = createRequire('C:/Claude Code/snoo-instant/package.json');
const puppeteer = require('puppeteer-core');
const BASE = process.argv[2] ?? 'http://localhost:8791/';
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new' });
const ok = [], bad = [];
const t = (naam, waar) => (waar ? ok : bad).push(naam);
const KEUZE = JSON.stringify({ v: 1, media: true, marketing: false, ts: Date.now() });
const nieuw = async (opslag = {}) => {
  const p = await b.newPage();
  await p.setViewport({ width: 1440, height: 900 });
  await p.evaluateOnNewDocument((o) => {
    try { localStorage.clear(); for (const [k, v] of Object.entries(o)) localStorage.setItem(k, v); } catch (e) {}
  }, opslag);
  return p;
};
const w = (ms) => new Promise((r) => setTimeout(r, ms));

// 1. video achter toestemming
{
  const p = await nieuw();
  await p.goto(BASE + 'videos.html', { waitUntil: 'networkidle2' });
  await w(900);
  await p.click('#cc [data-cc="need"]');
  t('banner verdwijnt na een keuze', await p.$eval('#cc', (e) => e.hidden));
  t('keuze opgeslagen', JSON.parse(await p.evaluate(() => localStorage.getItem('mmak_consent'))).media === false);
  await p.evaluate(() => { const g = document.querySelector('.yt-go'); g.scrollIntoView({ block: 'center' }); g.click(); });
  await w(400);
  t('geen iframe zonder toestemming', await p.evaluate(() => !document.querySelector('iframe')));
  t('vraag verschijnt in de tegel', await p.evaluate(() => !!document.querySelector('.yt-ask')));
  await p.evaluate(() => document.querySelector('.yt-ask button').click());
  await w(700);
  const src = await p.evaluate(() => { const f = document.querySelector('.yt-live iframe'); return f && f.src; });
  t('iframe laadt via nocookie', !!src && src.includes('youtube-nocookie.com/embed'));
  t('media-toestemming bewaard', JSON.parse(await p.evaluate(() => localStorage.getItem('mmak_consent'))).media === true);
  t('window.mmakConsent klopt', await p.evaluate(() => window.mmakConsent('media') === true && window.mmakConsent('marketing') === false && window.mmakConsent('noodzakelijk') === true));
  await p.close();
}

// 2. instellingenvenster
{
  const p = await nieuw();
  await p.goto(BASE, { waitUntil: 'networkidle2' });
  await w(900);
  await p.click('#cc [data-cc="open"]');
  t('venster open', await p.evaluate(() => !document.getElementById('cc-dlg').hidden));
  t('focus staat in het venster', await p.evaluate(() => document.activeElement.classList.contains('cc-x')));
  await p.keyboard.press('Escape');
  await w(300);
  t('esc sluit het venster', await p.evaluate(() => document.getElementById('cc-dlg').hidden));
  t('esc laat de banner staan', await p.evaluate(() => !document.getElementById('cc').hidden));
  await p.click('#cc [data-cc="open"]');
  await p.evaluate(() => { document.querySelector('[data-cat=media]').checked = true; document.querySelector('[data-cc=save]').click(); });
  await w(300);
  const keuze = JSON.parse(await p.evaluate(() => localStorage.getItem('mmak_consent')));
  t('opslaan bewaart per categorie', keuze.media === true && keuze.marketing === false);
  const ev = await p.evaluate(() => new Promise((res) => {
    document.addEventListener('mmak:consent', (e) => res(e.detail), { once: true });
    document.querySelector('.foot-cc').click();
    document.querySelector('[data-cc=all]').click();
  }));
  t('mmak:consent event met details', !!ev && ev.media === true && ev.marketing === true);
  await p.close();
}

// 3. popup
{
  const p = await nieuw({ mmak_consent: KEUZE });
  await p.goto(BASE, { waitUntil: 'networkidle2' });
  await w(800);
  await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight * 0.8));
  await p.waitForFunction(() => !document.getElementById('pop').hidden, { timeout: 15000 });
  t('popup verschijnt na 60 procent scrollen', true);
  t('focus in de popup', await p.evaluate(() => document.activeElement.classList.contains('pop-x')));
  await p.keyboard.press('Escape');
  await w(300);
  t('esc sluit de popup', await p.evaluate(() => document.getElementById('pop').hidden));
  t('popup onthouden in mmak_popup', !!(await p.evaluate(() => localStorage.getItem('mmak_popup'))));
  await p.close();

  const p2 = await nieuw({ mmak_consent: KEUZE, mmak_popup: String(Date.now()) });
  await p2.goto(BASE, { waitUntil: 'networkidle2' });
  await p2.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await w(3000);
  t('popup blijft weg binnen 30 dagen', await p2.evaluate(() => document.getElementById('pop').hidden));
  await p2.close();

  const p3 = await nieuw({});
  await p3.goto(BASE + 'kennismaken.html', { waitUntil: 'networkidle2' });
  t('geen popup op kennismaken', await p3.evaluate(() => !document.getElementById('pop')));
  await p3.close();

  const p4 = await nieuw({});
  await p4.goto(BASE, { waitUntil: 'networkidle2' });
  await p4.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await w(3000);
  t('geen popup voordat de cookiekeuze is gemaakt', await p4.evaluate(() => document.getElementById('pop').hidden));
  await p4.close();
}

// 4. formulier: fout en honeypot
{
  const p = await nieuw({ mmak_consent: KEUZE, mmak_popup: String(Date.now()) });
  await p.evaluateOnNewDocument(() => {
    window.__n = 0;
    window.fetch = (u, o) => { window.__n++; window.__laatste = { u: u, body: JSON.parse(o.body), headers: o.headers }; return Promise.reject(new Error('offline')); };
  });
  await p.goto(BASE, { waitUntil: 'networkidle2' });
  await w(800);
  await p.evaluate(() => {
    const f = document.querySelector('form[data-mail]');
    f.querySelector('[name=naam]').value = 'Sem';
    f.querySelector('[name=email]').value = 'sem@voorbeeld.nl';
    f.querySelector('[type=checkbox]').checked = true;
    f.requestSubmit();
  });
  await w(700);
  t('foutmelding verwijst naar whatsapp', await p.evaluate(() => { const e = document.querySelector('.mform-err'); return !e.hidden && !!e.querySelector('a[href*="wa.me"]'); }));
  t('invoer blijft staan na een fout', await p.evaluate(() => document.querySelector('form[data-mail] [name=naam]').value === 'Sem'));
  t('knop weer bruikbaar na een fout', await p.evaluate(() => !document.querySelector('form[data-mail] button[type=submit]').disabled));
  const payload = await p.evaluate(() => window.__laatste);
  t('payload klopt', payload.u.includes('formsubmit.co/ajax/mitchellmakzakelijk@gmail.com')
    && payload.body.bron === 'home' && payload.body._template === 'table' && payload.body._captcha === 'false'
    && payload.body._honey === '' && payload.headers.Accept === 'application/json'
    && payload.body._subject === 'Nieuwe aanmelding via mmakcoaching.nl');
  await p.evaluate(() => { const f = document.querySelector('form[data-mail]'); f.querySelector('[name=_honey]').value = 'bot'; f.requestSubmit(); });
  await w(400);
  t('honeypot verstuurt niets', await p.evaluate(() => window.__n === 1));
  await p.close();
}

// 5. calculator stuurt de uitkomst mee
{
  const p = await nieuw({ mmak_consent: KEUZE, mmak_popup: String(Date.now()) });
  await p.evaluateOnNewDocument(() => {
    window.fetch = (u, o) => { window.__laatste = JSON.parse(o.body); return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: 'true' }) }); };
  });
  await p.goto(BASE + 'calculator.html', { waitUntil: 'networkidle2' });
  await w(800);
  await p.evaluate(() => {
    const f = document.querySelector('.res-mail form[data-mail]');
    f.querySelector('[name=naam]').value = 'Sem';
    f.querySelector('[name=email]').value = 'sem@voorbeeld.nl';
    f.querySelector('[type=checkbox]').checked = true;
    f.requestSubmit();
  });
  await w(700);
  const d = await p.evaluate(() => window.__laatste);
  t('calculator stuurt kcal, eiwit en doel mee', !!d && d.bron === 'calculator' && /\d/.test(d.kcal) && /tot/.test(d.eiwit) && d.doel === 'Afvallen');
  t('bevestiging zichtbaar', await p.evaluate(() => document.querySelector('.res-mail form').classList.contains('is-ok') && !document.querySelector('.res-mail .mform-ok').hidden));
  await p.close();
}

await b.close();
console.log('OK   ' + ok.join('\n     '));
if (bad.length) {
  console.error('FOUT ' + bad.join('\n     '));
  process.exit(1);
}
