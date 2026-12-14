"""MMAK Coaching site generator. Edit the content here, run `python build.py`, commit the HTML."""
import json
import os
import pathlib
import re
import struct
import urllib.request
import xml.etree.ElementTree as ET
from html import escape as esc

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

# ---------------------------------------------------------------- youtube feed

YT_CHANNEL = "UCG3KGDjSgFcJE02S2-rLQOg"
YT_FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={YT_CHANNEL}"
YT_CACHE = ROOT / "data" / "youtube.json"
NS = {"a": "http://www.w3.org/2005/Atom",
      "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
MONTHS = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]


def nl_date(iso):
    """2026-12-13 -> 13 dec 2026."""
    y, m, d = iso[:10].split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def parse_feed(xml):
    """YouTube Atom feed -> [{id, title, link, date, short}], newest first."""
    out = []
    for e in ET.fromstring(xml).findall("a:entry", NS):
        vid = (e.findtext("yt:videoId", "", NS) or "").strip()
        link = (e.find("a:link", NS).get("href") if e.find("a:link", NS) is not None else "") or ""
        # Titels komen van YouTube; een em/en-streepje erin zou de build-assert laten vallen.
        title = " ".join((e.findtext("a:title", "", NS) or "").replace("—", "-").replace("–", "-").split())
        pub = (e.findtext("a:published", "", NS) or "")[:10]
        if not vid:
            continue
        short = "/shorts/" in link or title.startswith("#") or "#shorts" in title.lower()
        out.append({"id": vid, "title": title, "link": link or f"https://www.youtube.com/watch?v={vid}",
                    "published": pub, "date": nl_date(pub) if pub else "", "short": short})
    out.sort(key=lambda v: v["published"], reverse=True)
    return out


def youtube_videos(offline=False):
    """Live feed when it is reachable, otherwise the committed cache. Writes the cache on success."""
    if not offline:
        try:
            with urllib.request.urlopen(YT_FEED, timeout=15) as r:
                items = parse_feed(r.read())
            if items:
                YT_CACHE.parent.mkdir(parents=True, exist_ok=True)
                YT_CACHE.write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                return items
        except Exception as e:  # geen net, rate limit, kapotte feed: val terug op de cache
            print(f"youtube: feed niet opgehaald ({e.__class__.__name__}), cache gebruikt")
    return json.loads(YT_CACHE.read_text(encoding="utf-8")) if YT_CACHE.exists() else []


# ---------------------------------------------------------------- instagram

IG_ALT = {
    "ig-mijn-verhaal": "Mitchell aan zee bij de post over waarom hij coach is geworden",
    "ig-podium": "Mitchell poseert op het podium van WNBF Nederland",
    "ig-voor-na": "Twee spiegelselfies naast elkaar, voor en na",
    "ig-check": "Mitchell staat voor een donkere achtergrond bij een check-in",
    "ig-gym-portret": "Mitchell in een blauw shirt bij de kluisjes in de gym",
    "ig-klant-joas": "Klantverhaal van Joas: zelfde gewicht, toch droger",
    "ig-reel-training": "Mitchell traint op een machine in de gym",
    "ig-reel-falen": "Mitchell op een machine bij de reel over trainen tot falen",
}


def instagram_posts():
    """Handmatige selectie uit img/ig/posts.tsv (slug, url). Thumbnail: img/ig/ig-<slug>.webp."""
    out = []
    for line in (ROOT / "img" / "ig" / "posts.tsv").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        slug, url = line.split("\t")[:2]
        out.append({"slug": slug.strip(), "url": url.strip(),
                    "img": f"img/ig/ig-{slug.strip()}.webp", "alt": IG_ALT[slug.strip()]})
    return out


def icon(name):
    """Phosphor icon, inlined from icons/<name>.svg at build time."""
    return f'<i class="ph ph-{name}"></i>'


def logo(href="index.html", cls="logo"):
    return f'<a class="{cls}" href="{href}" aria-label="{SITE}, naar home">{LOGO}</a>'


def btn(label, href, cls="btn-gold", ic="arrow-right", ext=False):
    tail = ' target="_blank" rel="noopener"' if ext else ""
    return f'<a class="btn {cls}" href="{href}"{tail}>{label}{icon(ic) if ic else ""}</a>'


def webp_size(path):
    """Width/height straight from the webp header, so every img gets correct dimensions."""
    b = path.read_bytes()[:40]
    tag = b[12:16]
    if tag == b"VP8X":
        return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
    if tag == b"VP8L":
        n = int.from_bytes(b[21:25], "little")
        return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
    w, h = struct.unpack("<HH", b[26:30])
    return w & 0x3FFF, h & 0x3FFF


_DIM = {}


def dim(rel):
    if rel not in _DIM:
        _DIM[rel] = webp_size(ROOT / rel)
    return _DIM[rel]


def img(slug, alt, cls="", lazy=True, sizes="100vw", pos="", src=None):
    """Picture with the -800 variant in srcset; width/height keep the layout stable."""
    rel = src or f"img/{slug}.webp"
    w, h = dim(rel)
    bits = [f'src="{rel}"', f'alt="{alt}"', f'width="{w}"', f'height="{h}"']
    if not src:
        bits.insert(1, f'srcset="img/{slug}-800.webp 800w, img/{slug}.webp {w}w"')
        bits.insert(2, f'sizes="{sizes}"')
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
    return f"""<section class="phead" data-dark><div class="phead-bg">{img(photo, alt, lazy=False, sizes="100vw")}</div>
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
<figure class="hero-portrait">{img("zee-portret-1", "Mitchell Mak aan zee", lazy=False, sizes="(max-width:1020px) 86vw, 44vw", pos="50% 24%")}</figure>
<p class="hero-tag">{icon('medal')} WNBF 2026</p>
<div class="hero-vid"><video data-loop src="video/hoodie-loop.mp4" poster="video/hoodie-loop.webp" muted loop playsinline preload="none" width="270" height="480" aria-label="Mitchell in de gym"></video></div>
</div></div>
<div class="wrap stats">{"".join(f'<div data-rv style="--d:{i * .06}s"><span class="stat-n">{n}{icon(ic) if ic else ""}</span><p>{t}</p></div>' for i, (n, ic, t) in enumerate(STATS))}</div>
</section>"""

REVIEWS = [  # letterlijk zoals ze op Google staan, nooit aanpassen of aanvullen
    ("Joas", 5,
     "Ik heb ongeveer 3 maanden coaching gevolgd bij Mitchell. In deze 3 maanden ben ik mega vooruit gegaan en "
     "serieuze progressie geboekt. Mitchell is een superfijne gozer, geeft goede coaching en heeft kennis van wat hij "
     "doet. Hij pusht je verder, checkt in en zit er bovenop. Hij is altijd bereikbaar, en staat altijd voor je klaar. "
     "Ik begon met als doel om droger te worden, vet eraf en spier erbij. Mitchell heeft hierbij ontzettend goed "
     "geholpen en het resultaat mag er zijn. Hij heeft me bewuster gemaakt qua voeding en waar je allemaal op moet "
     "letten. Samengevat een betrouwbare en fijne coach die je zeker verder helpt! Mitch, bedankt maatje!"),
    ("Sylvia Weyling", 4,
     "Ik heb een begeleidingstraject bij Mitchel gevolgd, waarbij ik inzicht heb gekregen in voeding en de combinatie "
     "met sporten. Ik ben bewuster gaan eten en heb geleerd hoe voeding mijn trainingen kan ondersteunen. Dankzij zijn "
     "persoonlijke begeleiding en praktische tips kan ik nu betere keuzes maken en meer uit mijn trainingen halen. "
     "Zeker een aanrader!"),
    ("Beppie Jansen", 5,
     "Mitchell heb mijn weer laten zien dat ik ondanks mijn medicijnen toch kan afvallen. Hij geeft een goede begeleiding"),
]

FAQ = [
    ("Kan ik starten als beginner?",
     "Ja, beginners zijn welkom. We beginnen bij wie je nu bent. Je schema past bij je ervaring en bij de dagen die je "
     "hebt, en in de app zie je per oefening wat je doet."),
    ("Hoe werkt de begeleiding online?",
     "Alles loopt via de Everfit app. Daar staat je trainingsschema met sets, herhalingen en gewichten, staan je "
     "voedingsafspraken en zie je je voortgang. In de check-ins bespreken we wat goed gaat, waar je vastloopt en waar "
     "je je de komende week op richt."),
    ("Wat gebeurt er als ik je een bericht stuur?",
     "Dan bespreken we je doel en kijken we samen of coaching bij je past. Daarna bepaal je zelf of je start."),
    ("Kan ik ook personal training boeken?",
     "Personal training in Den Haag kan op aanvraag. Stuur me een bericht via WhatsApp, dan kijken we wat er mogelijk is."),
]


# ---------------------------------------------------------------- components

def review_card(name, score, text):
    return (f'<article class="rev" data-rv>{stars(score)}<p class="rev-txt">{text}</p>'
            f'<div class="rev-who"><span class="rev-ini" aria-hidden="true">{name[0]}</span>'
            f'<span class="rev-name"><b>{name}</b><span>Google-review</span></span></div></article>')


def google_badge():
    half = icon("star-fill") * 4 + icon("star-half-fill")
    return (f'<div class="gbadge" data-rv>{icon("google-logo-fill")}<div>'
            f'<span class="gbadge-top"><span class="gbadge-n">4,7</span>'
            f'<span class="stars" role="img" aria-label="4,7 van de 5 sterren">{half}</span></span>'
            f'<p>Gemiddeld op Google, uit 3 reviews</p></div></div>')


def video_card(v):
    t = esc(v["title"])
    badge = '<span class="yt-badge">Short</span>' if v["short"] else ""
    return (f'<button class="yt" type="button" data-yt="{v["id"]}" data-title="{t}" aria-label="Video afspelen: {t}">'
            f'<span class="yt-th"><img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy" decoding="async">'
            f'{badge}<span class="yt-play">{icon("play-fill")}</span></span>'
            f'<span class="yt-meta"><b>{t}</b><span>{v["date"]}</span></span></button>')


def ig_tile(p):
    return (f'<a class="ig" href="{p["url"]}" target="_blank" rel="noopener" data-rv>'
            f'{img("", p["alt"], src=p["img"])}{icon("instagram-logo")}</a>')


def row(items, label, head):
    """Horizontally scrolling track with arrow buttons."""
    return (f'<div class="row-wrap" data-row>{head}'
            f'<div class="row" role="list" aria-label="{label}">'
            + "".join(f'<div role="listitem">{i}</div>' for i in items) + "</div></div>")


def row_head(eyebrow, title, link=None, nav=True):
    right = ""
    if nav:
        right = (f'<div class="row-nav"><button class="rbtn" type="button" data-prev aria-label="Vorige">{icon("caret-left")}</button>'
                 f'<button class="rbtn" type="button" data-next aria-label="Volgende">{icon("caret-right")}</button></div>')
    more = f'<p class="row-more">{link}</p>' if link else ""
    return (f'<div class="row-head" data-rv><div><p class="eyebrow">{eyebrow}</p><h2 class="h2">{title}</h2>{more}</div>{right}</div>')


def booking_box():
    """Rule 1: no Calendly link yet -> a clean WhatsApp card, never a broken iframe."""
    head = ('<div class="book-h"><span><b>Plan je kennismaking</b>'
            '<small>Je doel bespreken en kijken of coaching past</small></span></div>')
    if not CAL:
        return (f'<div class="book" id="plannen">{head}'
                f'<div class="book-body"><p class="book-lead">Plan je kennismaking via WhatsApp. Stuur me een bericht, '
                f'dan bespreken we je doel en kijken we samen of coaching bij je past.</p>'
                f'{btn("Kennismaken via WhatsApp", WA, "btn-gold", "whatsapp-logo", ext=True)}'
                f'<p class="book-note">Liever bellen? {TEL_TXT}</p></div></div>')
    return (f'<div class="book" id="plannen">{head}'
            f'<div class="calendly-inline-widget" data-url="{CAL}?hide_gdpr_banner=1" style="min-width:280px;height:680px"></div>'
            f'<script src="https://assets.calendly.com/assets/external/widget.js" async></script></div>')


def faq_block(items, eyebrow="Vragen", title="Goed om te <em>weten.</em>", photo=None, alt=""):
    pic = f'<figure class="faq-pic" data-rv>{img(photo, alt, sizes="(max-width:1020px) 100vw, 38vw")}</figure>' if photo else ""
    lst = "".join(f'<details class="faq-i"><summary>{q}{icon("plus")}</summary><p>{a}</p></details>' for q, a in items)
    return (f'<div class="faq"><div data-rv><p class="eyebrow">{eyebrow}</p><h2 class="h2">{title}</h2>{pic}</div>'
            f'<div class="faq-list" data-rv>{lst}</div></div>')


def home(vids=(), igs=()):
    return HERO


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

def pages(vids=(), igs=()):
    """slug -> (title, description, body). Built on demand so the feed is only fetched once."""
    P = {
        "index": (f"{SITE} | Online coaching met Mitchell Mak",
                  "Persoonlijke online coaching: trainingsschema, voedingsplan en check-ins in de Everfit app. We beginnen bij wie je nu bent.",
                  home(vids, igs)),
        **STUBS,
    }
    t, d, b = P["kennismaken"]
    P["kennismaken"] = (t, d, b + section(booking_box(), "sec"))
    return P


# ---------------------------------------------------------------- build

def prepare():
    """Fill the globals the page shell needs: inlined CSS, inlined icons, version hash."""
    import hashlib
    global CSS, ICONS, VER
    CSS_SRC = (ROOT / "css/fonts.css").read_text(encoding="utf-8") + (ROOT / "css/site.css").read_text(encoding="utf-8")
    CSS = " ".join(l.strip() for l in CSS_SRC.splitlines() if l.strip() and not l.strip().startswith("/*"))
    VER = hashlib.md5((ROOT / "css/site.css").read_bytes() + (ROOT / "js/site.js").read_bytes()).hexdigest()[:8]
    ICONS = {f.stem: f.read_text(encoding="utf-8").strip().replace("<svg ", '<svg aria-hidden="true" focusable="false" ')
             for f in (ROOT / "icons").glob("*.svg")}


def render(slug, title, desc, body, slugs):
    html = page(slug, title, desc, body, prefix="../" * slug.count("/"))
    return re.sub(r'<i class="ph ph-([a-z0-9-]+)"([^>]*)></i>',
                  lambda m: f'<i class="ph ph-{m[1]}"{m[2]}>{ICONS[m[1]]}</i>', html)


def check(slug, html, outdir, slugs):
    assert not re.search("[—–]", html), f"{slug}: em/en dash in output"
    heads = [int(m) for m in re.findall(r"<h([1-6])[ >]", html)]
    assert heads.count(1) == 1, f"{slug}: {heads.count(1)} h1 elements"
    for a, b in zip(heads, heads[1:]):
        assert b <= a + 1, f"{slug}: heading jump h{a} to h{b}"
    for ref in re.findall(r'(?:href|src)="([^"#:?]+\.(?:html|webp|css|js|svg|mp4|xml|txt))"', html):
        target = pathlib.Path(os.path.normpath(outdir / ref))
        assert target.exists() or (ref.endswith(".html") and ref[:-5].lstrip("./") in slugs), f"{slug}: missing {ref}"


def build():
    prepare()
    P = pages(youtube_videos(), instagram_posts())
    for slug, (title, desc, body) in P.items():
        html = render(slug, title, desc, body, P)
        dest = ROOT / f"{slug}.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        check(slug, html, dest.parent, P)
        dest.write_text(html, encoding="utf-8")

    today = __import__("datetime").date.today().isoformat()
    nl = chr(10)
    urls = "".join(f"<url><loc>{BASE if s == 'index' else BASE + s + '.html'}</loc><lastmod>{today}</lastmod></url>{nl}" for s in P)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>{nl}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{nl}{urls}</urlset>{nl}', encoding="utf-8")
    (ROOT / "robots.txt").write_text(nl.join(
        ["User-agent: *", "Allow: /" if LIVE else "Disallow: /", f"Sitemap: {BASE}sitemap.xml", ""]), encoding="utf-8")
    print(f"built {len(P)} pages, v {VER}")


if __name__ == "__main__":
    build()
