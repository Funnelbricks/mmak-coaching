# MMAK Coaching v2 — spec + build plan

Client: **Mitchell Mak / MMAK Coaching** (online fitness coach, Everfit app). Built by Funnelbricks.
Current site: https://mmakcoaching.nl (to be replaced completely). Preview target: https://funnelbricks.github.io/mmak-coaching/

## Rulings (binding, approved by Sem — override anything else)

1. **Booking = Calendly embed**, but the link comes later: `CAL = ""` constant at top of build.py. While empty, the booking box renders a clean card "Plan je kennismaking via WhatsApp" with the WhatsApp button (`WA` link below) — never a broken iframe, never 'nog in te vullen'. When `CAL` is set, the inline Calendly widget renders instead (`https://assets.calendly.com/assets/external/widget.js`, loaded only on the kennismaken page).
2. **Blog**: static, written in build.py data (`POSTS` list) + 3 start articles in Mitchell's tone (see Content). Sem posts later articles by adding an entry. No CMS.
3. **Reviews**: ONLY the 3 real Google reviews below, verbatim (EU Omnibus: never invent, never edit wording). Show stars + name + "Google-review". Average 4,7 on Google (3 reviews). Link "Schrijf een review": https://g.page/r/CRpD6N0h1syeEBM/review
4. **No packages / no prices**: one coaching offer. Never invent prices, durations, guarantees, client counts, response-time promises, or 'vrijblijvend'.
5. **YouTube auto**: build.py fetches `https://www.youtube.com/feeds/videos.xml?channel_id=UCG3KGDjSgFcJE02S2-rLQOg` (stdlib urllib + xml.etree; on network failure fall back to `data/youtube.json` cache, which build.py also writes on success; commit the cache). Videos render as click-to-load facades (thumbnail `https://i.ytimg.com/vi/<id>/hqdefault.jpg` + play button; on click swap to `https://www.youtube-nocookie.com/embed/<id>?autoplay=1` iframe). A GitHub Action `.github/workflows/youtube.yml` runs daily (cron `17 5 * * *`) + workflow_dispatch: `python build.py`, commit+push only if files changed (author Funnelbricks `365628186+Funnelbricks@users.noreply.github.com`, `permissions: contents: write`). Sample feed: `docs/brief/yt-sample.xml`.
6. **Instagram**: fixed hand-picked selection from `img/ig/posts.tsv` (slug \t url), thumbnails `img/ig/<slug>.webp`, each a link to the post (new tab, rel noopener). No Instagram embed script.
7. **Hosting**: static stdlib `build.py` -> HTML at repo root, GitHub Pages. `<meta name="robots" content="noindex">` + robots.txt `Disallow: /` until go-live (`LIVE = False` constant switches both + canonical base to https://mmakcoaching.nl/).
8. **Funnelbricks standing rules**: light-only (`color-scheme: only light` in :root + `<meta name="color-scheme" content="only light">`, no dark-mode rules); FULL screen width (wrap = `calc(100% - 2*clamp(20px,4.5vw,88px))`, no max-width column, except text measure inside blocks); footer carries "Powered by Funnelbricks" (img `img/funnelbricks.svg` = copy from `C:/Claude Code/snoo-instant/public/assets/brand/mark.svg`, link https://funnelbricks.com, new tab); nav = transparent at top over dark hero, logo left / centred links / CTA right, blurred solid bar after scroll (sentinel IntersectionObserver), slides up while scrolling down and returns on any scroll up (passive rAF-throttled listener, 6px threshold, never hides within first 140px or while mobile menu is open). Dark rounded `.site-foot` footer = closing CTA row + brand/socials + Pagina's + Contact + bottom bar (© 2026 MMAK Coaching · Privacy · Powered by Funnelbricks). Never style bare `footer`/`blockquote`/`details` elements globally; prefix component classes. No em/en dashes in visible copy (build asserts).
9. **Lighthouse recipe**: self-host fonts (woff2 in `fonts/`, @font-face, preload 2 body weights), inline the CSS in `<style>`, inline SVG icons (Phosphor regular paths, few), images `loading="lazy"` except hero, width/height attrs, `srcset` with the `-800.webp` variants. One `js/site.js` (defer). JSON-LD (ProfessionalService/Person) on home, sitemap.xml, OG tags + `img/og.jpg` 1200x630 (crop from `zee-portret-1`).
10. **Look = NEW**, never reuse Clearpath's visual vocabulary (framed page, tab carousel, panel UI). Only reuse its BUILD mechanics (see `C:/Claude Code/clearpath-advisory/build.py`: `page()`, nav/foot, sitemap, version hash) — read it, don't copy its CSS look.

## Brand / look

Palette (run 4, Sem 14-12-2026) — three colours, nothing else:
- **Raven Black `--black #0b090a`** = the page. Body, hero, page headers, most sections, footer. ~60% of every page.
- **Powder Blue `--blue #b3e1f2`** = the counter surface. Alternating sections (`.sec-blue`) and the cards/bands on black sections. ~30%.
- **Poppy Red `--red #e60023`** (hover `--red-h #c4001e`) = accent, used sparingly: primary buttons, icon chips, stars, the heading `<em>` word on black, step/stat numbers, focus ring, slider handle, active states. ~10%. Never a section background and never a block of red text.
- Text: `#fff` on black (secondary `rgba(255,255,255,.72)`), `#0b090a` on blue (secondary `rgba(11,9,10,.75)`). Lines: `rgba(255,255,255,.14)` on black, `rgba(11,9,10,.16)` on blue; control outlines at 50% for 3:1. Tints of the three colours only, no other hue.
- Contrast: red is large-text/icon only (4.15:1 on black, 3.4:1 on blue). On a blue section the heading `<em>` is black with a red underline marker instead. `build.py` asserts every token pair (`PALET_PAREN`, `check_palet`) and that no old colour is left in the CSS or the HTML; `tests/test_palette.py` covers the same.
- CSS mechanics: `:root` carries the surface tokens (`--bg --fg --fg-mut --faint --line --edge --tint --field --em --em-mark`) plus a `--flip-*` set with the opposite surface. `.sec-blue`/`[data-blue]` swap the two; cards and bands (`.card .rev .chan .gbadge .book .panel .faq-side .mailbox .yt-meta .band-alt .calc-band .res .art-cta .pop-card`) read the `--flip-*` set, so a card is always the opposite of the section it sits in. Button classes: `.btn-red` (primary), `.btn-solid` (fg on bg), `.btn-line` (outline).
- Type: **Barlow Condensed** 600/700/800 UPPERCASE for headings (tight, -0.01em, line-height .92), **DM Sans** 400/500/700 body. Self-host from Google Fonts (download woff2 latin subsets).
- Wordmark: text `<strong>MMAK</strong> COACHING` (as on current site) in Barlow Condensed. No invented logo mark.
- Devices (from refs, screenshots in `docs/brief/sheet-cn.jpg`, `sheet-kosso.jpg`; current site `sheet-mmak.jpg`):
  - CN: big condensed caps hero with one accent word (`<em>`), stats row under the hero, before/after drag slider card, "ALLES IN ÉÉN APP" app section with phone-shaped frames, 3-col review cards with stars, dark CTA band.
  - Kosso: blog cards = full-height photo with title in caps over a dark bottom fade + date chip; dark "gratis test" band linking to the calculator; horizontal scroll row for videos (scroll-snap, hidden scrollbar, arrow buttons).
  - Buttons: square-ish (radius 4px), caps Barlow Condensed 700 letter-spacing .04em; primary = Poppy Red with white text, secondary = outline or solid in the surface colours.
  - Subtle motion only: fade-up on scroll (IO, `prefers-reduced-motion` = none). Videos are muted autoplay loop playsinline with webp poster, paused when off-screen (IO).

## Assets (already in repo — do not re-encode)

`img/<slug>.webp` (1600w) + `img/<slug>-800.webp`. Contact sheet with numbers: `docs/brief/assets-sheet.jpg` (look at it first). Slugs:
- Podium (WNBF Nederland, oct 2026): `podium-front`, `podium-zij`, `podium-pose`, `podium-kniel`, `podium-lineup`, `podium-vuist`, `podium-vergelijking`, `podium-publiek`, `podium-dubbele-biceps`
- `medaille-met-coach` (Mitchell with medal next to his coach), `backstage-coach` (coach preparing him backstage)
- Before (heavier, mirror selfies): `spiegel-voor-1`, `spiegel-voor-2`, `spiegel-voor-3`; `voor-na-collage` (two photos side by side, left = later, right = before)
- `zee-portret-1`, `zee-portret-2` (black shirt, sea, calm — best hero/about portraits), `studio-donker`
- From the old site: `site-mitchell-portret`, `site-transformatie-toen`, `site-transformatie-later`, `site-mitchell-podium`, `site-mitchell-zonsondergang`
- Videos `video/<slug>.mp4` (muted, 960h, vertical) + poster `video/<slug>.webp`: `backstage-pump`, `spiegel-voor`, `hoodie-loop`, `hoodie-drink`, `medaille-close`, `spiegel-selfie`
- Instagram: `img/ig/posts.tsv` + `img/ig/ig-*.webp`

Before/after slider: use `site-transformatie-toen` (before) vs `site-transformatie-later` (after) — they are his own pair from the current site.

## Facts (the ONLY claims allowed)

- Mitchell Mak, online coach. Woog ooit meer dan 100 kilo, ~30 kilo afgevallen. Oktober 2026: eerste bodybuildingwedstrijd (natural, WNBF Nederland), medaille.
- Coaching = persoonlijk trainingsschema (doel, ervaring, beschikbare dagen) + voedingsplan rond wat je graag eet en je drukke dagen + check-ins (voortgang, wat goed gaat, waar je vastloopt, focus voor komende week). Alles in de **Everfit** app (trainingen met sets/herhalingen/gewichten loggen, voedingsafspraken, voortgang, terugkijken op check-ins; MyFitnessPal is te koppelen aan Everfit).
- Beginners welkom. Personal training in Den Haag op aanvraag.
- Kennismaken: bericht via WhatsApp, doel bespreken, kijken of coaching past, daarna bepaal je zelf of je start.
- Insta bio: "Online coach | Eerst lekker in je vel, dan resultaat" · "Mindset & consistentie" · 1-op-1 coaching.
- Contact: WhatsApp/tel `+31 6 49043895`, `WA = "https://wa.me/31649043895?text=Hey%20Mitchell%2C%20ik%20heb%20interesse%20in%20online%20coaching%20en%20wil%20graag%20kennismaken%21"`. Instagram https://www.instagram.com/mitchellmakk/ · YouTube https://www.youtube.com/@mitchellmakk
- Tone: warm, direct, 'je/jij', "We beginnen bij wie je nu bent", self-acceptance, no hype.

Real Google reviews (verbatim):
1. **Joas** ★5: "Ik heb ongeveer 3 maanden coaching gevolgd bij Mitchell. In deze 3 maanden ben ik mega vooruit gegaan en serieuze progressie geboekt. Mitchell is een superfijne gozer, geeft goede coaching en heeft kennis van wat hij doet. Hij pusht je verder, checkt in en zit er bovenop. Hij is altijd bereikbaar, en staat altijd voor je klaar. Ik begon met als doel om droger te worden, vet eraf en spier erbij. Mitchell heeft hierbij ontzettend goed geholpen en het resultaat mag er zijn. Hij heeft me bewuster gemaakt qua voeding en waar je allemaal op moet letten. Samengevat een betrouwbare en fijne coach die je zeker verder helpt! Mitch, bedankt maatje!"
2. **Sylvia Weyling** ★4: "Ik heb een begeleidingstraject bij Mitchel gevolgd, waarbij ik inzicht heb gekregen in voeding en de combinatie met sporten. Ik ben bewuster gaan eten en heb geleerd hoe voeding mijn trainingen kan ondersteunen. Dankzij zijn persoonlijke begeleiding en praktische tips kan ik nu betere keuzes maken en meer uit mijn trainingen halen. Zeker een aanrader!"
3. **Beppie Jansen** ★5: "Mitchell heb mijn weer laten zien dat ik ondanks mijn medicijnen toch kan afvallen. Hij geeft een goede begeleiding"

Instagram client post `ig-klant-joas` ("Zelfde gewicht. Toch 10x droger." 3 maanden online coaching) is Mitchell's own published post: show it as an Instagram tile linking to the post, not as a separate fabricated case.

## Pages (slug.html at repo root)

Nav: Home · Mijn verhaal · Coaching · Resultaten · Video's · Blog — CTA "Kennismaken".

1. **index** — dark hero (left: eyebrow "Online coaching met Mitchell Mak", h1 e.g. "STERKER WORDEN. <em>OP JOUW MANIER.</em>", lead from current site, CTA Kennismaken + secondary "Mijn verhaal"; right: `zee-portret-1` portrait with a small looping video card `hoodie-loop`) → stats row (`4,7 ★ Google-reviews` · `~30 kg afgevallen` · `WNBF-podium 2026` · `Coaching in Everfit`) → story teaser (text + before/after drag slider) → aanpak 3 cards (Training / Voeding / Check-ins) → Everfit app section (dark, "ALLES IN <em>ÉÉN APP</em>", 3 phone frames built in HTML/CSS showing illustrative training/voeding/voortgang screens — labelled "Illustratie", no fake numbers beyond example sets) → reviews (3 cards + Google 4,7 badge + write-review link) → laatste video's (scroll row, newest 8 from feed) → Instagram row (6 tiles + follow button) → calculator band (dark, Kosso style) → 3 latest blog cards → FAQ (4 from current site) → footer CTA.
2. **mijn-verhaal** — dark header with `podium-front`; chapter timeline: 01 "Meer dan 100 kilo" (spiegel-voor-1/2/3 + video `spiegel-voor`), 02 "De eerste stap" (start, gym, leren over voeding — keep to known facts), 03 "30 kilo verder" (voor-na-collage, transformatie pair), 04 "Het podium" (oktober 2026, WNBF Nederland, photos podium-*, `backstage-coach`, `medaille-met-coach`, video `medaille-close` + `backstage-pump`), then "Wat ik daarvan meeneem in jouw coaching" (rust van vooraf weten wanneer je traint en wat je eet; acceptatie). Photo grid (masonry via CSS columns) of podium shots. CTA.
3. **coaching** — hoe het werkt (4 steps: Kennismaken via WhatsApp/gesprek → Jouw plan (training + voeding) → Everfit → Check-ins), wat je krijgt (from Facts), voor wie (afvallen, aankomen, sterker worden, meer vertrouwen in de gym, beginners), personal training Den Haag op aanvraag, full FAQ, CTA. No prices.
4. **resultaten** — Google rating block, 3 review cards (full text), Mitchell's own before/after, Instagram client post tile, "Schrijf een review" CTA.
5. **videos** — YouTube grid (all feed items, Shorts 9:16 tiles + long videos 16:9, detect by title/`/shorts/` link in feed `link` element), subscribe button; Instagram section (all 8 from posts.tsv).
6. **blog** — card grid of POSTS; **blog/<slug>.html** article pages (hero photo, reading time computed, body, CTA box, "Meer artikelen"). Root-relative asset paths must work from /blog/ (use a `prefix` param in `page()`).
7. **calculator** — "Calorie- en eiwitcalculator": geslacht, leeftijd, lengte, gewicht, activiteit (5 levels), doel (afvallen −20% / onderhouden / aankomen +10%). Mifflin-St Jeor BMR × activity → kcal; eiwit 1,6–2,2 g/kg (show range). Pure JS in `js/calc.js` with exported pure function + `node --test` test. Disclaimer: "Richtlijn, geen medisch advies." Result card ends with CTA "Bespreek dit in een kennismaking".
8. **kennismaken** — hero with booking box (rule 1) next to proof points (4,7 Google, ~30 kg, podium, Everfit); "wat kun je verwachten" 3 cards (facts only); channels (WhatsApp, Instagram, telefoon); FAQ.
9. **privacy** — short standard privacy statement for a sole-trader coaching site (contact via WhatsApp/Calendly, Everfit as processor, embedded YouTube via nocookie, no analytics). Header notice: "Laat deze tekst controleren." is NOT shown on the site; instead put that note in docs/plan.md open items.

### Blog start articles (Mitchell's voice, practical, no medical claims, ~600–800 words each, each ends with CTA)
- `afvallen-zonder-alles-te-schrappen` — "Afvallen zonder alles te schrappen" (eat what you like, plan for busy days, consistency over perfection) — photo `zee-portret-2`
- `je-eerste-weken-in-de-gym` — "Je eerste weken in de gym" (schedule matching available days, learning exercises, logging sets/weights, confidence) — photo `studio-donker`
- `wat-een-check-in-je-oplevert` — "Wat een check-in je oplevert" (what goes well, where you get stuck, focus for next week, Everfit) — photo `site-mitchell-zonsondergang`

## Tests / verify gate
- `python build.py` must exit 0: asserts no `—`/`–` in output HTML text, every internal href/src resolves to a file, every page has exactly one h1, no heading level jumps on a page.
- `node --test "js/*.test.js"` for calc.js (Node 24 op Windows pakt een maparg niet op, een glob wel).
- `python -m unittest` in `tests/` for: YouTube feed parser on `docs/brief/yt-sample.xml` (≥ 10 items, shorts detected), CAL-empty renders WhatsApp card / CAL-set renders calendly, review texts present verbatim.
- Screenshots (`scripts/shots.mjs` using puppeteer-core via `createRequire('C:/Claude Code/snoo-instant/package.json')`, Chrome `C:/Program Files/Google/Chrome/Application/chrome.exe`, serve with `python -m http.server`): each page at 1440x900 and 390x844 fullPage into `.shots/` (gitignored). Wait ≥ 2 s after load. Read the screenshots and fix layout issues (overflow, overlaps, squeezed headings, horizontal scroll on mobile: assert `document.documentElement.scrollWidth <= innerWidth`).

## Tasks

**Run 1**
- T1 Scaffold: build.py (page(), nav, footer, sitemap, robots, version hash), fonts self-hosted, css (in `css/site.css`, inlined by build), js/site.js (nav behaviour, reveal, video IO, before/after slider, video facades, scroll rows), funnelbricks.svg, .gitignore (`.shots/`, `__pycache__/`, `.claude/`). Commit.
- T2 YouTube feed + Instagram data + tests. Commit.
- T3 Home page complete (all sections; blog cards may link to article pages created in run 2 — create POSTS data + article pages already if cheap). Screenshots desktop+mobile, fix, commit.

**Run 2**
- T4 mijn-verhaal · T5 coaching + resultaten · T6 videos · T7 blog + 3 articles · T8 calculator (+ node test) · T9 kennismaken · T10 privacy · T11 GitHub Action, OG image, JSON-LD, final full screenshot pass + Lighthouse-minded check. Commit per task.

**Run 3** (brief: `docs/run3.md`)
- A cookiebanner + instellingen + YouTube achter toestemming · B e-mailaanmelding via FormSubmit (home, artikelen, calculator, popup) · C privacy, cookies, algemene voorwaarden, disclaimer · D fixes uit Sems review (afsluitband in de tegenkleur, shorts in een eigen rij). Commit per deel.

**Run 4** (brief: `docs/run4.md`)
- Nieuw palet over de hele site: Raven Black / Powder Blue / Poppy Red (zie Brand / look). Geen goud, creme of bruin meer, ook niet in de rgba-tinten. Layout, inhoud en gedrag blijven gelijk. `scripts/palette.py` (`uv run --with pillow python scripts/palette.py`) meet de verdeling op de volledige desktopafdrukken.

## Global constraints
- Python stdlib only for build (pillow allowed only in a one-off script via `uv run --with pillow` for og.jpg). No npm deps in the repo.
- `git add <explicit paths>` (never -A), commit per task, run git from repo root without `-C`, NEVER push.
- Never read `.env*` or credentials.
- Dutch copy, no em/en dashes, no invented facts (see Facts).

## Open items for Sem
- Calendly link (set `CAL`). Zodra die er is: de Calendly-widget nog achter de toestemming voor externe media zetten (nu laadt hij direct, de cookie- en privacytekst noemen hem al zodra `CAL` gevuld is).
- Privacy text: Mitchell should have it checked. Dat geldt nu voor alle vier de juridische pagina's (privacy, cookies, algemene voorwaarden, disclaimer): standaardteksten, geen juridisch advies.
- KvK-nummer: `KVK = ""` in build.py. Zolang dat leeg is laten de voettekst en de juridische pagina's die regel weg. Adres is niet bekend en staat er bewust niet op.
- FormSubmit: de eerste aanmelding via het formulier zet een activatiemail klaar op `mitchellmakzakelijk@gmail.com`. Mitchell moet die een keer bevestigen, daarna komen de aanmeldingen binnen. Tot die bevestiging komt er niets aan.
- Marketing-categorie in de cookiebanner is gereserveerd: er staat nu geen pixel op de site. Komt er een Meta- of Google-pixel, dan moet die luisteren naar `window.mmakConsent('marketing')` of het `mmak:consent`-event.
- Go-live: set `LIVE = True`, point mmakcoaching.nl DNS to Pages.
