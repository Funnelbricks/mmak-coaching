"""MMAK Coaching site generator. Edit the content here, run `python build.py`, commit the HTML."""
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).parent

CAL = ""  # Calendly link. Empty = the kennismaken page shows the WhatsApp card instead of an agenda.
LIVE = False  # True at go-live: canonical to the own domain, robots open, noindex off.

BASE = "https://mmakcoaching.nl/" if LIVE else "https://funnelbricks.github.io/mmak-coaching/"
TEL, TEL_TXT = "+31649043895", "06 49 04 38 95"
WA = "https://wa.me/31649043895?text=Hey%20Mitchell%2C%20ik%20heb%20interesse%20in%20online%20coaching%20en%20wil%20graag%20kennismaken%21"
IG_URL = "https://www.instagram.com/mitchellmakk/"
YT_URL = "https://www.youtube.com/@mitchellmakk"
REVIEW_URL = "https://g.page/r/CRpD6N0h1syeEBM/review"
YEAR = 2026
SITE = "MMAK Coaching"
VER = "dev"  # set in __main__ from a css/js hash (cache busting)
CSS = ""  # set in __main__ from css/fonts.css + css/site.css, inlined in every page
ICONS = {}  # set in __main__ from icons/*.svg

NAV = [
    ("index", "Home"),
    ("mijn-verhaal", "Mijn verhaal"),
    ("coaching", "Coaching"),
    ("resultaten", "Resultaten"),
    ("videos", "Video's"),
    ("blog", "Blog"),
]

LOGO = '<strong>MMAK</strong> Coaching'


def icon(name):
    """Phosphor icon, inlined from icons/<name>.svg at build time."""
    return f'<i class="ph ph-{name}"></i>'


def logo(href="index.html", cls="logo"):
    return f'<a class="{cls}" href="{href}" aria-label="{SITE}, naar home">{LOGO}</a>'


def btn(label, href, cls="btn-gold", ic="arrow-right", ext=False):
    tail = ' target="_blank" rel="noopener"' if ext else ""
    return f'<a class="btn {cls}" href="{href}"{tail}>{label}{icon(ic) if ic else ""}</a>'


def img(slug, alt, cls="", w=1600, h=2000, lazy=True, sizes="100vw", pos=""):
    """Picture with the -800 variant in srcset; width/height keep the layout stable."""
    bits = [f'src="img/{slug}.webp"',
            f'srcset="img/{slug}-800.webp 800w, img/{slug}.webp 1600w"',
            f'sizes="{sizes}"', f'alt="{alt}"', f'width="{w}"', f'height="{h}"']
    if cls:
        bits.append(f'class="{cls}"')
    bits.append('loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"')
    if pos:
        bits.append(f'style="object-position:{pos}"')
    return "<img " + " ".join(bits) + ">"


def stars(n):
    full = icon("star-fill") * n
    return f'<span class="stars" role="img" aria-label="{n} van de 5 sterren">{full}</span>'


def section(inner, cls="sec", sid=""):
    at = f' id="{sid}"' if sid else ""
    return f'<section class="{cls}"{at}><div class="wrap">{inner}</div></section>'


def phead(eyebrow, h1, lead, photo, alt):
    """Dark page header for the inner pages."""
    return f"""<section class="phead" data-dark><div class="phead-bg">{img(photo, alt, lazy=False, w=1600, h=1067)}</div>
<div class="wrap phead-in"><p class="eyebrow">{eyebrow}</p><h1>{h1}</h1><p class="lead">{lead}</p></div></section>"""


# ---------------------------------------------------------------- page shell

def nav_html(slug):
    links = "".join(
        f'<a href="{s}.html"{" aria-current=page" if s == slug else ""}>{t}</a>' for s, t in NAV)
    return f"""<header class="nav"><div class="wrap bar">{logo()}
<nav class="nav-links" id="menu" aria-label="Hoofdmenu">{links}</nav>
<div class="nav-r">{btn("Kennismaken", "kennismaken.html", "btn-gold", "arrow-up-right")}
<button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="menu"><i></i></button></div></div></header>"""


def foot_html():
    pages = "".join(f'<a href="{s}.html">{t}</a>' for s, t in NAV)
    return f"""<footer class="site-foot" data-dark>
<div class="wrap foot-cta"><div><h2 class="h2">Waar wil jij <em>aan werken?</em></h2>
<p class="sub">Stuur me een bericht via WhatsApp. We bespreken je doel en kijken of coaching bij je past.</p></div>
{btn("Kennismaken via WhatsApp", WA, "btn-gold", "whatsapp-logo", ext=True)}</div>
<div class="wrap foot-grid">
<div class="foot-brand">{logo()}<p>Online coaching met Mitchell Mak. Persoonlijke begeleiding bij training en voeding, met check-ins in de Everfit app.</p>
<div class="soc"><a href="{IG_URL}" target="_blank" rel="noopener" aria-label="Instagram">{icon('instagram-logo')}</a>
<a href="{YT_URL}" target="_blank" rel="noopener" aria-label="YouTube">{icon('youtube-logo')}</a>
<a href="{WA}" target="_blank" rel="noopener" aria-label="WhatsApp">{icon('whatsapp-logo')}</a></div></div>
<nav aria-label="Pagina's"><p class="fh">Pagina's</p>{pages}<a href="calculator.html">Calculator</a></nav>
<div class="foot-col"><p class="fh">Contact</p><a href="{WA}" target="_blank" rel="noopener">WhatsApp {TEL_TXT}</a>
<a href="tel:{TEL}">Bellen {TEL_TXT}</a><a href="{IG_URL}" target="_blank" rel="noopener">Instagram @mitchellmakk</a>
<a href="{REVIEW_URL}" target="_blank" rel="noopener">Schrijf een Google-review</a><span>Personal training in Den Haag op aanvraag</span></div>
</div>
<div class="wrap foot-bar"><span>&copy; {YEAR} {SITE}</span>
<nav aria-label="Juridisch"><a href="privacy.html">Privacy</a></nav>
<a class="powered" href="https://funnelbricks.com" target="_blank" rel="noopener">Powered by <img src="img/funnelbricks.svg" alt="" width="17" height="17"><b>Funnelbricks</b></a></div></footer>"""


LD = '<script type="application/ld+json">' + __import__("json").dumps({
    "@context": "https://schema.org", "@type": "ProfessionalService", "name": SITE,
    "description": "Online coaching met Mitchell Mak: persoonlijk trainingsschema, voedingsplan en check-ins in de Everfit app.",
    "url": BASE, "image": BASE + "img/og.jpg", "telephone": TEL, "areaServed": "NL",
    "priceRange": "", "sameAs": [IG_URL, YT_URL],
    "founder": {"@type": "Person", "name": "Mitchell Mak", "jobTitle": "Online coach", "sameAs": [IG_URL, YT_URL]},
    "aggregateRating": {"@type": "AggregateRating", "ratingValue": "4.7", "reviewCount": "3", "bestRating": "5"},
}, ensure_ascii=False) + "</script>"


def page(slug, title, desc, body, prefix=""):
    url = BASE if slug == "index" else f"{BASE}{slug}.html"
    robots = "" if LIVE else '<meta name="robots" content="noindex">'
    html = f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}">{robots}
<meta name="color-scheme" content="only light"><meta name="theme-color" content="#211e19">
<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE}"><meta property="og:locale" content="nl_NL">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fonts/dm-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/barlow-condensed-800.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>{LD if slug == "index" else ""}
<script>document.documentElement.classList.add('js')</script></head><body>
<span id="sentinel" aria-hidden="true"></span>
{nav_html(slug if "/" not in slug else "blog")}
<main>{body}</main>
{foot_html()}
<script src="js/site.js?v={VER}" defer></script></body></html>"""
    if prefix:
        html = re.sub(r'\b(href|src)="(?!https?:|mailto:|tel:|data:|#|/)', rf'\1="{prefix}', html)
        html = re.sub(r'srcset="([^"]+)"', lambda m: 'srcset="' + re.sub(r'(^|,\s*)(?!https?:)', rf'\g<1>{prefix}', m[1]) + '"', html)
        html = html.replace("url(fonts/", f"url({prefix}fonts/")
    return html


# ---------------------------------------------------------------- content

HERO_LEAD = ("Wil je sterker worden, je gewicht veranderen of met meer vertrouwen de gym in? Met persoonlijke "
             "begeleiding bij training en voeding help ik je beter in je vel te zitten. We beginnen bij wie je nu bent.")

STATS = [
    ("4,7", "star-fill", "Gemiddeld op Google, uit 3 reviews"),
    ("~30 kg", "", "Afgevallen sinds ik meer dan 100 kilo woog"),
    ("Podium", "medal", "WNBF Nederland, oktober 2026"),
    ("Everfit", "device-mobile", "Training, voeding en check-ins in een app"),
]

HERO = f"""<section class="hero" data-dark><div class="wrap hero-in">
<div class="hero-txt"><p class="eyebrow">Online coaching met Mitchell Mak</p>
<h1>Sterker worden. <em>Op jouw manier.</em></h1>
<p class="lead">{HERO_LEAD}</p>
<div class="acts">{btn("Kennismaken", "kennismaken.html", "btn-gold", "arrow-up-right")}{btn("Mijn verhaal", "mijn-verhaal.html", "btn-line", "arrow-right")}</div></div>
<div class="hero-art" data-rv>
<figure class="hero-portrait">{img("zee-portret-1", "Mitchell Mak aan zee", lazy=False, w=1200, h=1500, sizes="(max-width:1020px) 86vw, 44vw", pos="50% 24%")}</figure>
<p class="hero-tag">{icon('medal')} WNBF 2026</p>
<div class="hero-vid"><video data-loop src="video/hoodie-loop.mp4" poster="video/hoodie-loop.webp" muted loop playsinline preload="none" width="270" height="480" aria-label="Mitchell in de gym"></video></div>
</div></div>
<div class="wrap stats">{"".join(f'<div data-rv style="--d:{i * .06}s"><span class="stat-n">{n}{icon(ic) if ic else ""}</span><p>{t}</p></div>' for i, (n, ic, t) in enumerate(STATS))}</div>
</section>"""

HOME = HERO

# Inner pages are filled in run 2; they already carry their own header and the closing CTA footer.
STUBS = {
    "mijn-verhaal": ("Mijn verhaal | " + SITE, "Van meer dan 100 kilo naar het podium van WNBF Nederland. Het verhaal achter MMAK Coaching.",
                     phead("Mijn verhaal", "Ik weet hoe het is <em>om te beginnen.</em>",
                           "Ik woog ooit meer dan 100 kilo. Inmiddels ben ik zo'n 30 kilo afgevallen en stond ik in oktober 2026 op mijn eerste natural bodybuildingwedstrijd.",
                           "podium-front", "Mitchell Mak op het podium van WNBF Nederland")),
    "coaching": ("Coaching | " + SITE, "Persoonlijk trainingsschema, voedingsplan en check-ins in de Everfit app. Beginners welkom.",
                 phead("Online coaching", "Weet waar je <em>aan werkt.</em>",
                       "Een trainingsschema dat past bij je doel en je dagen, een voedingsplan rond wat je graag eet, en check-ins waarin we samen bijsturen.",
                       "studio-donker", "Mitchell Mak in de studio")),
    "resultaten": ("Resultaten | " + SITE, "Google-reviews van mensen die ik begeleidde, en mijn eigen transformatie.",
                   phead("Resultaten", "Wat anderen <em>ervaren.</em>",
                         "Alle reviews hieronder staan op Google en zijn door de mensen zelf geschreven.",
                         "podium-vergelijking", "Mitchell Mak vergelijkt zijn pose met een andere atleet")),
    "videos": ("Video's | " + SITE, "Alle video's van het YouTube-kanaal van Mitchell Mak en zijn Instagram-posts.",
               phead("Video's", "Meekijken <em>in de praktijk.</em>",
                     "Trainingen, voeding en de weg naar mijn eerste wedstrijd. Nieuwe video's komen hier vanzelf bij.",
                     "backstage-coach", "Mitchell Mak backstage met zijn coach")),
    "blog": ("Blog | " + SITE, "Artikelen over afvallen, trainen en volhouden, in gewone taal.",
             phead("Blog", "Lezen over <em>trainen en voeding.</em>",
                   "Korte stukken over wat ik in de coaching het vaakst uitleg. Zonder hypes, wel praktisch.",
                   "zee-portret-2", "Mitchell Mak aan zee")),
    "calculator": ("Calorie- en eiwitcalculator | " + SITE, "Bereken een richtlijn voor je calorieen en eiwit per dag.",
                   phead("Gratis tool", "Calorie- en <em>eiwitcalculator.</em>",
                         "Een richtlijn voor je calorieen en eiwit per dag, op basis van je gegevens en je doel.",
                         "site-mitchell-zonsondergang", "Mitchell Mak bij zonsondergang")),
    "kennismaken": ("Kennismaken | " + SITE, "Stuur een bericht via WhatsApp. We bespreken je doel en kijken of coaching past.",
                    phead("Kennismaken", "Begin bij <em>een gesprek.</em>",
                          "Je stuurt me een bericht, we bespreken je doel en kijken of coaching bij je past. Daarna bepaal je zelf of je start.",
                          "zee-portret-2", "Mitchell Mak aan zee")),
    "privacy": ("Privacyverklaring | " + SITE, "Hoe MMAK Coaching omgaat met je gegevens.",
                phead("Privacy", "Privacy<em>verklaring.</em>", "Hoe ik omga met je gegevens.",
                      "site-mitchell-portret", "Portret van Mitchell Mak")),
}

PAGES = {
    "index": (f"{SITE} | Online coaching met Mitchell Mak",
              "Persoonlijke online coaching: trainingsschema, voedingsplan en check-ins in de Everfit app. We beginnen bij wie je nu bent.",
              HOME),
    **STUBS,
}


# ---------------------------------------------------------------- build

def check(slug, html, outdir):
    assert not re.search("[—–]", html), f"{slug}: em/en dash in output"
    heads = [int(m) for m in re.findall(r"<h([1-6])[ >]", html)]
    assert heads.count(1) == 1, f"{slug}: {heads.count(1)} h1 elements"
    for a, b in zip(heads, heads[1:]):
        assert b <= a + 1, f"{slug}: heading jump h{a} to h{b}"
    for ref in re.findall(r'(?:href|src)="([^"#:?]+\.(?:html|webp|css|js|svg|mp4|xml|txt))"', html):
        target = pathlib.Path(os.path.normpath(outdir / ref))
        assert target.exists() or (ref.endswith(".html") and ref[:-5].lstrip("./") in PAGES), f"{slug}: missing {ref}"


def build():
    out = []
    for slug, (title, desc, body) in PAGES.items():
        depth = slug.count("/")
        html = page(slug, title, desc, body, prefix="../" * depth)
        html = re.sub(r'<i class="ph ph-([a-z0-9-]+)"([^>]*)></i>',
                      lambda m: f'<i class="ph ph-{m[1]}"{m[2]}>{ICONS[m[1]]}</i>', html)
        dest = ROOT / f"{slug}.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        check(slug, html, dest.parent)
        dest.write_text(html, encoding="utf-8")
        out.append(slug)

    today = __import__("datetime").date.today().isoformat()
    nl = chr(10)
    urls = "".join(f"<url><loc>{BASE if s == 'index' else BASE + s + '.html'}</loc><lastmod>{today}</lastmod></url>{nl}" for s in PAGES)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>{nl}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{nl}{urls}</urlset>{nl}', encoding="utf-8")
    (ROOT / "robots.txt").write_text(nl.join(
        ["User-agent: *", "Allow: /" if LIVE else "Disallow: /", f"Sitemap: {BASE}sitemap.xml", ""]), encoding="utf-8")
    print(f"built {len(out)} pages, v {VER}")


if __name__ == "__main__":
    import hashlib
    CSS_SRC = (ROOT / "css/fonts.css").read_text(encoding="utf-8") + (ROOT / "css/site.css").read_text(encoding="utf-8")
    CSS = " ".join(l.strip() for l in CSS_SRC.splitlines() if l.strip() and not l.strip().startswith("/*"))
    VER = hashlib.md5((ROOT / "css/site.css").read_bytes() + (ROOT / "js/site.js").read_bytes()).hexdigest()[:8]
    ICONS = {f.stem: f.read_text(encoding="utf-8").strip().replace("<svg ", '<svg aria-hidden="true" focusable="false" ')
             for f in (ROOT / "icons").glob("*.svg")}
    build()
