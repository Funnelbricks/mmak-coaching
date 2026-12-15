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
KVK = ""  # KvK-nummer. Empty = the footer and the legal pages leave the line out, never a placeholder.
LIVE = False  # True at go-live: canonical to the own domain, robots open, noindex off.

BASE = "https://mmakcoaching.nl/" if LIVE else "https://funnelbricks.github.io/mmak-coaching/"
TEL, TEL_TXT = "+31649043895", "06 49 04 38 95"
WA = "https://wa.me/31649043895?text=Hey%20Mitchell%2C%20ik%20heb%20interesse%20in%20online%20coaching%20en%20wil%20graag%20kennismaken%21"
MAIL = "mitchellmakzakelijk@gmail.com"  # van de huidige site; ontvangt de aanmeldingen
FORM = f"https://formsubmit.co/ajax/{MAIL}"  # keyless AJAX, geen account nodig
FORM_SUBJECT = "Nieuwe aanmelding via mmakcoaching.nl"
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


def btn(label, href, cls="btn-red", ic="arrow-right", ext=False):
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


def phead(eyebrow, h1, lead, photo, alt, meta=""):
    """Dark page header for the inner pages."""
    m = f'<p class="phead-meta">{meta}</p>' if meta else ""
    return f"""<section class="phead" data-dark><div class="phead-bg">{img(photo, alt, lazy=False, sizes="100vw")}</div>
<div class="wrap phead-in"><p class="eyebrow">{eyebrow}</p><h1>{h1}</h1><p class="lead">{lead}</p>{m}</div></section>"""


# ---------------------------------------------------------------- page shell

def nav_html(slug):
    links = "".join(
        f'<a href="{s}.html"{" aria-current=page" if s == slug else ""}>{t}</a>' for s, t in NAV)
    return f"""<header class="nav"><div class="wrap bar">{logo()}
<nav class="nav-links" id="menu" aria-label="Hoofdmenu">{links}</nav>
<div class="nav-r">{btn("Kennismaken", "kennismaken.html", "btn-red", "arrow-up-right")}
<button class="burger" type="button" aria-label="Menu" aria-expanded="false" aria-controls="menu"><i></i></button></div></div></header>"""


def foot_html():
    pages = "".join(f'<a href="{s}.html">{t}</a>' for s, t in NAV)
    kvk = f" &middot; KvK {KVK}" if KVK else ""  # leeg = regel weglaten, nooit een plaatshouder tonen
    return f"""<footer class="site-foot" data-dark>
<div class="wrap foot-cta"><div><h2 class="h2">Waar wil jij <em>aan werken?</em></h2>
<p class="sub">Stuur me een bericht via WhatsApp. We bespreken je doel en kijken of coaching bij je past.</p></div>
<div class="foot-cta-r">{btn("Kennismaken via WhatsApp", WA, "btn-red", "whatsapp-logo", ext=True)}{PRIV_NOOT}</div></div>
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
<div class="wrap giant" aria-hidden="true" data-rv>MMAK Coaching</div>
<div class="wrap foot-bar"><span>&copy; {YEAR} {SITE}{kvk}</span>
<nav aria-label="Juridisch"><a href="privacy.html">Privacy</a><a href="cookies.html">Cookies</a>
<a href="algemene-voorwaarden.html">Voorwaarden</a><a href="disclaimer.html">Disclaimer</a>
<button class="foot-cc" type="button" data-cc="open">Cookie-instellingen</button></nav>
<a class="powered" href="https://funnelbricks.com" target="_blank" rel="noopener">Powered by <img src="img/funnelbricks.svg" alt="" width="17" height="17"><b>Funnelbricks</b></a></div></footer>"""


# ---------------------------------------------------------------- json-ld

ORG_ID, PERSON_ID = BASE + "#mmak", BASE + "#mitchell"
ORG_DESC = "Online coaching met Mitchell Mak: persoonlijk trainingsschema, voedingsplan en check-ins in de Everfit app."


def org_node(rating=False):
    """De praktijk zelf. De waardering alleen op de pagina's waar de reviews ook echt staan."""
    node = {"@type": "ProfessionalService", "@id": ORG_ID, "name": SITE, "description": ORG_DESC,
            "url": BASE, "image": BASE + "img/og.jpg", "telephone": TEL, "areaServed": "NL",
            "priceRange": "", "sameAs": [IG_URL, YT_URL], "founder": {"@id": PERSON_ID}}
    if rating:
        node["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": "4.7",
                                   "reviewCount": str(len(REVIEWS)), "bestRating": "5"}
    return node


def person_node():
    return {"@type": "Person", "@id": PERSON_ID, "name": "Mitchell Mak", "jobTitle": "Online coach",
            "url": BASE + "mijn-verhaal.html", "image": BASE + "img/og.jpg",
            "sameAs": [IG_URL, YT_URL], "worksFor": {"@id": ORG_ID}}


def faq_node(items, url):
    return {"@type": "FAQPage", "@id": url + "#faq",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def post_node(p):
    url = f"{BASE}blog/{p['slug']}.html"
    return {"@type": "BlogPosting", "@id": url, "headline": p["title"], "description": p["lead"],
            "image": f"{BASE}img/{p['photo']}.webp", "datePublished": p["date"], "dateModified": p["date"],
            "inLanguage": "nl-NL", "author": {"@id": PERSON_ID}, "publisher": {"@id": ORG_ID},
            "mainEntityOfPage": url}


def ld_graph(slug, title, desc):
    """Per pagina het juiste schema. Organisatie en persoon staan er altijd in, zodat de ids kloppen."""
    url = BASE if slug == "index" else f"{BASE}{slug}.html"
    if slug == "index":
        return [org_node(rating=True), person_node()]
    if slug == "mijn-verhaal":
        return [org_node(), person_node(),
                {"@type": "AboutPage", "url": url, "name": title, "description": desc,
                 "mainEntity": {"@id": PERSON_ID}}]
    if slug == "coaching":
        return [org_node(), person_node(), faq_node(FAQ + FAQ_EXTRA, url),
                {"@type": "Service", "name": "Online coaching", "serviceType": "Online coaching",
                 "description": "Persoonlijk trainingsschema, voedingsplan en check-ins in de Everfit app.",
                 "provider": {"@id": ORG_ID}, "areaServed": {"@type": "Country", "name": "Nederland"},
                 "url": url}]
    if slug == "resultaten":
        return [org_node(rating=True), person_node()] + [
            {"@type": "Review", "itemReviewed": {"@id": ORG_ID}, "author": {"@type": "Person", "name": n},
             "reviewRating": {"@type": "Rating", "ratingValue": str(s), "bestRating": "5"},
             "reviewBody": t} for n, s, t in REVIEWS]
    if slug == "kennismaken":
        return [org_node(), person_node(), {"@type": "ContactPage", "url": url, "name": title,
                                            "description": desc, "mainEntity": {"@id": ORG_ID}}]
    if slug == "blog":
        return [org_node(), person_node(),
                {"@type": "Blog", "@id": url, "name": f"Blog | {SITE}", "description": desc,
                 "inLanguage": "nl-NL", "publisher": {"@id": ORG_ID},
                 "blogPost": [post_node(p) for p in POSTS]}]
    if slug.startswith("blog/"):
        p = next(q for q in POSTS if f"blog/{q['slug']}" == slug)
        return [org_node(), person_node(), post_node(p)]
    return [org_node(), person_node()]


def ld_script(slug, title, desc):
    data = {"@context": "https://schema.org", "@graph": ld_graph(slug, title, desc)}
    return ('<script type="application/ld+json">'
            + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>")


GEEN_POPUP = {"kennismaken", "privacy", "cookies", "algemene-voorwaarden", "disclaimer"}


def page(slug, title, desc, body, prefix=""):
    url = BASE if slug == "index" else f"{BASE}{slug}.html"
    robots = "" if LIVE else '<meta name="robots" content="noindex">'
    pop = "" if slug in GEEN_POPUP else popup_html()
    pop_js = f'<script src="js/popup.js?v={VER}" defer></script>' if pop else ""
    html = f"""<!doctype html><html lang="nl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}">{robots}
<meta name="color-scheme" content="only light"><meta name="theme-color" content="#080808">
<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE}"><meta property="og:locale" content="nl_NL">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fonts/dm-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/anton.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>{ld_script(slug, title, desc)}
<script>document.documentElement.classList.add('js')</script></head><body>
<span id="sentinel" aria-hidden="true"></span>
{nav_html(slug if "/" not in slug else "blog")}
<main>{body}</main>
{foot_html()}
{consent_html()}
{pop}
{pop_js}<script src="js/site.js?v={VER}" defer></script></body></html>"""
    if prefix:
        html = re.sub(r'\b(href|src)="(?!https?:|mailto:|tel:|data:|#|/)', rf'\1="{prefix}', html)
        html = re.sub(r'srcset="([^"]+)"', lambda m: 'srcset="' + re.sub(r'(^|,\s*)(?!https?:)', rf'\g<1>{prefix}', m[1]) + '"', html)
        html = re.sub(r"url\((fonts|img)/", rf"url({prefix}\1/", html)
    return html


# ---------------------------------------------------------------- content

HERO = f"""<section class="stage" data-dark>
<div class="stage-art">{img('', 'Mitchell Mak op het podium van WNBF Nederland', lazy=False, src='img/mitchell-stage.webp')}</div>
<div class="wrap stage-copy">
<p>Online coaching met Mitchell Mak</p>
<h1><span><b>Sterker.</b></span> <span><b>Op jouw manier.</b></span></h1>
<a class="kick" href="kennismaken.html"><span>Kennismaken</span>{icon('arrow-up-right')}</a>
</div>
<div class="wrap stage-proof">
<a href="resultaten.html"><span><b>4,7 {icon('star-fill')}</b>3 Google-reviews</span><span><b>~30 kg</b>Zelf afgevallen</span></a>
<a href="mijn-verhaal.html">{icon('medal')}<span><b>WNBF Nederland</b>Mijn podiumdebuut</span></a>
</div></section>"""


def showcase():
    links = [
        ('coaching', 'Training', 'Je persoonlijke schema', 'podium-dubbele-biceps'),
        ('mijn-verhaal', 'Mijn verhaal', 'Van 100+ kilo naar het podium', 'zee-portret-1'),
        ('resultaten', 'Resultaten', 'Ervaringen van klanten', 'medaille-met-coach'),
        ('calculator', 'Voeding', 'Bereken je calorieën en eiwit', 'ig-ig-check'),
        ('videos', 'In de gym', 'Bekijk mijn trainingen', 'backstage-pump'),
        ('kennismaken', 'Kennismaken', 'Bespreek je doel', 'site-mitchell-zonsondergang'),
    ]
    cards = []
    for slug, title, caption, photo in links:
        src = {'backstage-pump': 'video/backstage-pump.webp', 'ig-ig-check': 'img/ig/ig-ig-check.webp'}.get(photo)
        cards.append(f'<a href="{slug}.html" draggable="false">{img(photo, "", sizes="(max-width:700px) 74vw, 25vw", src=src)}'
                     f'{icon("arrow-up-right")}<span><b>{title}</b>{caption}</span></a>')
    head = row_head('', 'Jouw coaching', 'Een trainingsschema, voeding en persoonlijke check-ins. Samen kiezen we wat bij jouw week past.')
    return f"""<section class="showcase sec-blue" id="jouw-coaching">
<a class="dip" href="#jouw-coaching" aria-label="Bekijk de coaching">{icon('arrow-down')}</a>
{row(cards, 'Ontdek MMAK Coaching', head)}<span class="grip" aria-hidden="true">Sleep</span></section>"""


MEET = f"""<section class="meet" data-dark><div class="wrap" data-rv>
<div><h2>Wat wil jij <em>bereiken?</em></h2><p>Vertel me waar je nu staat. Dan kijken we samen hoe je verder komt.</p>
<a class="kick" href="kennismaken.html"><span>Kennismaken</span>{icon('arrow-up-right')}</a></div>
{img('site-mitchell-portret', 'Mitchell Mak', sizes='(max-width:700px) 100vw, 46vw')}</div></section>"""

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

# Profielregel en prijsbeoordeling zoals Google ze toont (stand 14-12-2026). Google zegt "x weken geleden";
# een statische site veroudert, dus de maand waarin de review geplaatst is.
REVIEW_META = {  # naam: (avatarkleur, profielregel, maand, prijsbeoordeling)
    "Joas": ("#e8710a", "2 reviews", "december 2026", ""),
    "Sylvia Weyling": ("#0097a7", "Local Guide · 14 reviews · 8 foto's", "november 2026", "Goede prijs"),
    "Beppie Jansen": ("#8e24aa", "1 review · 1 foto", "november 2026", "Goede prijs"),
}

# Het officiële vierkleurige Google-'G'-logo en een ster in Google-stijl.
G_LOGO = ('<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
          '<path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>'
          '<path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>'
          '<path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>'
          '<path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>')
G_STAR = ('<svg class="gs {}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
          '<path d="M12 17.27 18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z"/></svg>')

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
    """Ziet eruit als een review op Google zelf: avatar, profielregel, G-logo, gele sterren, datum."""
    kleur, profiel, wanneer, prijs = REVIEW_META[name]
    sterren = "".join(G_STAR.format("on" if i < score else "off") for i in range(5))
    prijs_html = f'<p class="grev-prijs"><b>Prijsbeoordeling</b>{prijs}</p>' if prijs else ""
    return (f'<article class="grev" data-rv><header class="grev-head">'
            f'<span class="grev-av" style="background:{kleur}" aria-hidden="true">{name[0]}</span>'
            f'<span class="grev-who"><b>{name}</b><span>{profiel}</span></span>'
            f'<span class="grev-g" role="img" aria-label="Google-review">{G_LOGO}</span></header>'
            f'<div class="grev-meta"><span class="grev-stars" role="img" aria-label="{score} van de 5 sterren">{sterren}</span>'
            f'<span class="grev-date">{wanneer}</span></div>'
            f'<p class="grev-txt">{text}</p>{prijs_html}</article>')


def google_badge():
    sterren = G_STAR.format("on") * 4 + f'<span class="gs-part">{G_STAR.format("off")}{G_STAR.format("on")}</span>'
    return (f'<a class="gsum" data-rv href="{REVIEW_URL}" target="_blank" rel="noopener">'
            f'<span class="gsum-g">{G_LOGO}</span><span class="gsum-body">'
            f'<span class="gsum-name">Google-reviews</span>'
            f'<span class="gsum-top"><b>4,7</b><span class="grev-stars" role="img" aria-label="4,7 van de 5 sterren">{sterren}</span></span>'
            f'<span class="gsum-n">Gemiddeld op Google, uit 3 reviews</span></span></a>')


def video_card(v, vertical=False):
    """Klik-om-te-laden facade. De knop ligt over de thumbnail, zodat de toestemmingsvraag er los in past."""
    t = esc(v["title"])
    badge = '<span class="yt-badge">Short</span>' if v["short"] else ""
    cls = "yt yt-v" if vertical and v["short"] else "yt"
    return (f'<div class="{cls}">'
            f'<div class="yt-th"><img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy" decoding="async">{badge}'
            f'<button class="yt-go" type="button" data-yt="{v["id"]}" data-title="{t}" data-link="{v["link"]}" '
            f'aria-label="Video afspelen: {t}"><span class="yt-play">{icon("play-fill")}</span></button></div>'
            f'<div class="yt-meta"><b>{t}</b><span>{v["date"]}</span></div></div>')


IG_POS = {"ig-klant-joas": "50% 12%"}  # vierkante uitsnede: kop van de post in beeld houden


def ig_tile(p):
    return (f'<a class="ig" href="{p["url"]}" target="_blank" rel="noopener" data-rv>'
            f'{img("", p["alt"], src=p["img"], pos=IG_POS.get(p["slug"], ""))}{icon("instagram-logo")}</a>')


def figure(slug, alt, cls="mf", sizes="(max-width:1020px) 100vw, 46vw", cap="", pos=""):
    """Foto in een afgeronde lijst, eventueel met bijschrift over de onderkant."""
    c = f'<figcaption class="mf-cap">{cap}</figcaption>' if cap else ""
    return f'<figure class="{cls}">{img(slug, alt, sizes=sizes, pos=pos)}{c}</figure>'


def loop_video(slug, label, cls="mf mf-sq"):
    """Stille loop met webp-poster; js/site.js speelt hem alleen af als hij in beeld staat."""
    w, h = dim(f"video/{slug}.webp")
    return (f'<figure class="{cls}"><video data-loop src="video/{slug}.mp4" poster="video/{slug}.webp" muted loop '
            f'playsinline preload="none" width="{w}" height="{h}" aria-label="{label}"></video></figure>')


def ba_block(cap="Mijn eigen voor en na. Sleep de knop om te vergelijken."):
    """Voor/na-schuifbalk met zijn eigen twee foto's van de huidige site."""
    return (f'<div class="ba" data-ba style="--p:50%">'
            f'{img("site-transformatie-toen", "Mitchell voor zijn transformatie, spiegelselfie", cls="ba-img", sizes="(max-width:1020px) 100vw, 44vw")}'
            f'<div class="ba-after">{img("site-transformatie-later", "Mitchell na zijn transformatie, spiegelselfie", cls="ba-img", sizes="(max-width:1020px) 100vw, 44vw")}</div>'
            f'<input class="ba-range" type="range" min="0" max="100" value="50" step="any" aria-label="Vergelijk toen en later">'
            f'<span class="ba-line"></span><span class="ba-knob">{icon("arrows-left-right")}</span>'
            f'<span class="ba-tag l">Toen</span><span class="ba-tag r">Later</span></div>'
            f'<p class="ba-cap">{cap}</p>')


def cta_band(title, text, acts, eyebrow="Volgende stap", cls="sec"):
    """Afgeronde band met een kop en knoppen. Licht, zodat hij niet botst met de donkere footer-CTA."""
    return section(f'<div class="band band-alt" data-rv><div><p class="eyebrow">{eyebrow}</p>'
                   f'<h2 class="h2">{title}</h2><p>{text}</p></div>'
                   f'<div class="band-acts">{acts}</div></div>', cls)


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


PRIV_NOOT = ('<p class="priv-noot">Door contact op te nemen ga je akkoord met de '
             '<a href="privacy.html">privacyverklaring</a>.</p>')


BOOK_STAPPEN = [
    ("Stuur een bericht", "Via WhatsApp, met een paar woorden over waar je nu staat."),
    ("We bespreken je doel", "Wat je wilt bereiken, je ervaring en hoeveel dagen je kunt trainen."),
    ("Jij beslist", "Past coaching bij je, dan start je. Zo niet, dan hoor je dat gewoon."),
]


def booking_box():
    """Rule 1: no Calendly link yet -> a clean WhatsApp card, never a broken iframe."""
    head = (f'<div class="book-h"><img class="book-av" src="img/site-mitchell-portret-800.webp" alt="" width="56" height="56">'
            '<span><b>Plan je kennismaking</b><small>Met Mitchell Mak, online coach</small></span></div>')
    if not CAL:
        stappen = "".join(f'<li><span class="book-i">{i}</span><span><b>{t}</b>{d}</span></li>'
                          for i, (t, d) in enumerate(BOOK_STAPPEN, 1))
        return (f'<div class="book" id="plannen">{head}<div class="book-body">'
                f'<ol class="book-steps">{stappen}</ol>'
                f'{btn("Kennismaken via WhatsApp", WA, "btn-red book-cta", "whatsapp-logo", ext=True)}'
                f'<div class="book-or"><span>of</span></div>'
                f'<a class="book-alt" href="tel:{TEL}">{icon("phone")}<span><b>Liever bellen?</b>{TEL_TXT}</span>{icon("arrow-up-right")}</a>'
                f'{PRIV_NOOT}</div></div>')
    return (f'<div class="book" id="plannen">{head}'
            f'<div class="calendly-inline-widget" data-url="{CAL}?hide_gdpr_banner=1" style="min-width:280px;height:680px"></div>'
            f'<script src="https://assets.calendly.com/assets/external/widget.js" async></script></div>')


MAIL_TITEL = "Gratis tips <em>in je mail.</em>"
MAIL_TEKST = ("Af en toe een mail met wat ik in de coaching het vaakst uitleg: trainen, voeding en volhouden. "
              "Plus een seintje als er een nieuw artikel staat. Afmelden kan altijd.")
MAIL_AKKOORD = ("Ik wil e-mails ontvangen van MMAK Coaching met tips en nieuws. Afmelden kan altijd. Hoe ik met je "
                "gegevens omga staat in de <a href=\"privacy.html\">privacyverklaring</a>.")


def mail_form(bron, knop="Stuur mij de tips", extra=""):
    """Aanmeldformulier. js/site.js post dit als JSON naar FormSubmit; bron zegt waar het vandaan komt."""
    return f"""<form class="mform" data-mail="{FORM}" data-bron="{bron}" data-subject="{FORM_SUBJECT}"{extra}>
<div class="mform-b"><div class="mform-row">
<label class="mform-f"><span>Voornaam</span><input type="text" name="naam" autocomplete="given-name" required></label>
<label class="mform-f"><span>E-mailadres</span><input type="email" name="email" autocomplete="email" required></label></div>
<label class="mform-hp" aria-hidden="true" tabindex="-1"><span>Laat dit veld leeg</span>
<input type="text" name="_honey" tabindex="-1" autocomplete="off"></label>
<label class="mform-akk"><input type="checkbox" name="akkoord" required><span>{MAIL_AKKOORD}</span></label>
<button class="btn btn-red" type="submit">{knop}</button></div>
<div class="mform-msg" role="status" aria-live="polite">
<p class="mform-ok" hidden>{icon('check')}<span><b>Top, je staat erop!</b> Je krijgt mijn tips vanzelf in je mail.</span></p>
<p class="mform-err" hidden>{icon('whatsapp-logo')}<span>Het versturen lukte niet. Probeer het zo nog eens of stuur
me een bericht via <a href="{WA}" target="_blank" rel="noopener">WhatsApp</a>.</span></p></div></form>"""


def mail_block(bron, level=2, titel=MAIL_TITEL, tekst=MAIL_TEKST, knop="Stuur mij de tips"):
    return (f'<div class="mailbox" data-rv><div><p class="eyebrow">Nieuwsbrief</p>'
            f'<h{level} class="h3 mailbox-h">{titel}</h{level}><p>{tekst}</p></div>'
            f'{mail_form(bron, knop)}</div>')


def popup_html():
    """Eenmalige uitnodiging. js/popup.js bepaalt wanneer hij mag verschijnen."""
    return f"""<div class="pop" id="pop" hidden><div class="pop-bd" data-pop="close"></div>
<div class="pop-card" role="dialog" aria-modal="true" aria-labelledby="pop-t">
<button class="pop-x" type="button" data-pop="close" aria-label="Sluiten">{icon('x')}</button>
<p class="eyebrow">Nieuwsbrief</p><h2 class="h3 mailbox-h" id="pop-t">{MAIL_TITEL}</h2>
<p class="pop-lead">{MAIL_TEKST}</p>{mail_form("popup")}</div></div>"""


def consent_html():
    """Cookiebanner plus instellingenvenster. Staat op elke pagina, js/site.js toont hem bij een eerste bezoek."""
    rijen = [
        ("noodzakelijk", "Noodzakelijk", "Nodig om de site te laten werken en om jouw keuze te onthouden. Deze kun "
                         "je niet uitzetten.", True),
        ("media", "Externe media", "Video's van YouTube. Accepteer je dit, dan laadt een video pas als je er zelf op "
                  "klikt, via youtube-nocookie.com.", False),
        ("marketing", "Marketing", "Op dit moment gebruik ik hier niets voor. Komt er later een advertentiepixel, "
                      "dan geldt de keuze die je hier maakt.", False),
    ]
    toggles = "".join(
        f'<label class="cc-row"><span class="cc-row-t"><b>{t}</b>{d}</span>'
        f'<span class="cc-sw"><input type="checkbox" data-cat="{k}"{" checked disabled" if vast else ""}>'
        f'<i aria-hidden="true"></i></span></label>' for k, t, d, vast in rijen)
    acts = "".join(f'<button class="btn btn-cc" type="button" data-cc="{k}">{t}</button>'
                   for k, t in [("all", "Alles accepteren"), ("need", "Alleen noodzakelijk"), ("open", "Instellingen")])
    return f"""<aside class="cc" id="cc" hidden aria-label="Cookiemelding">
<div class="cc-card" data-dark><p class="cc-h">Cookies op deze site</p>
<p class="cc-t">Noodzakelijke opslag houdt de site werkend en onthoudt je keuze. Video's van YouTube laden alleen als
je externe media accepteert. Meer lezen? Dat staat in de <a href="cookies.html">cookieverklaring</a>.</p>
<div class="cc-acts">{acts}</div></div></aside>
<div class="cc-dlg" id="cc-dlg" hidden><div class="cc-bd" data-cc="close"></div>
<div class="cc-box" data-dark role="dialog" aria-modal="true" aria-labelledby="cc-dlg-t">
<div class="cc-box-h"><p class="h3" id="cc-dlg-t">Cookie-instellingen</p>
<button class="cc-x" type="button" data-cc="close" aria-label="Instellingen sluiten">{icon('x')}</button></div>
<div class="cc-box-b">{toggles}</div>
<div class="cc-box-f"><button class="btn btn-cc" type="button" data-cc="save">Keuze opslaan</button>
<button class="btn btn-cc" type="button" data-cc="all">Alles accepteren</button></div></div></div>"""


def faq_block(items, eyebrow="Vragen", title="Goed om te <em>weten.</em>", aside=True):
    side = (f'<div class="faq-side"><p><b>Staat je vraag er niet bij?</b> Stuur me gerust een bericht. Dan bespreken '
            f'we je doel en kijken we of coaching bij je past.</p>'
            f'{btn("Zo werkt kennismaken", "kennismaken.html", "btn-line", "arrow-right")}</div>') if aside else ""
    lst = "".join(f'<details class="faq-i"><summary>{q}{icon("plus")}</summary><p>{a}</p></details>' for q, a in items)
    return (f'<div class="faq"><div data-rv><p class="eyebrow">{eyebrow}</p><h2 class="h2">{title}</h2>{side}</div>'
            f'<div class="faq-list" data-rv>{lst}</div></div>')


# ---------------------------------------------------------------- blog

POSTS = [
    {
        "slug": "wat-een-check-in-je-oplevert",
        "title": "Wat een check-in je oplevert",
        "date": "2026-12-08",
        "photo": "site-mitchell-zonsondergang",
        "alt": "Mitchell Mak bij zonsondergang op de pier",
        "lead": "Een check-in is geen rapportcijfer. Het is het moment waarop we kijken wat er echt gebeurde, en waar je je de komende week op richt.",
        "body": [
            ("p", "Als mensen aan coaching denken, denken ze meestal aan het schema. Logisch: dat is het tastbare "
                  "deel. Maar het onderdeel waar je op de lange termijn het meeste aan hebt, is de check-in. Dat is "
                  "het moment waarop we samen terugkijken op je week en bepalen wat er daarna gebeurt."),
            ("p", "Een check-in is geen rapportcijfer. Ik kijk niet of je het goed of fout hebt gedaan. Ik kijk wat "
                  "er in jouw week gebeurde, en wat dat betekent voor de week die komt."),
            ("h2", "Wat ging er goed"),
            ("p", "We beginnen bij wat wel lukte. Niet om het gesprek leuk te houden, maar omdat daar de informatie "
                  "zit. Als je drie keer hebt getraind terwijl je er twee had ingepland, wil ik weten hoe dat kwam. "
                  "Als je op een drukke dag toch een maaltijd met eiwit hebt gehaald, wil ik weten wat je toen deed."),
            ("p", "Dat klinkt klein, maar dit is precies wat we later gaan herhalen. Wat een keer lukte onder "
                  "moeilijke omstandigheden, kan de volgende keer je standaard worden."),
            ("h2", "Waar liep je vast"),
            ("p", "Daarna kijken we naar wat niet liep. En hier is het belangrijk dat je eerlijk bent, ook als dat "
                  "ongemakkelijk voelt. Ik heb niets aan een week die er op papier mooi uitziet. Ik heb wat aan de "
                  "week zoals die echt was."),
            ("p", "Meestal zit het vastlopen niet in motivatie, maar in de omstandigheden. Je schema stond op drie "
                  "dagen terwijl je er maar twee hebt. Je avondmaaltijd stond vast terwijl je drie keer per week "
                  "ergens anders eet. Dat soort dingen los je niet op met meer discipline, maar met een plan dat "
                  "beter past."),
            ("h2", "Waar je je de komende week op richt"),
            ("p", "Een check-in eindigt altijd met iets concreets. Niet met tien punten, maar met een of twee dingen "
                  "waar je je op richt. Soms is dat een aanpassing in je schema. Soms is het alleen dat je deze week "
                  "je gewichten noteert, zodat we de week daarna kunnen zien of je zwaarder bent gaan tillen."),
            ("p", "Dat is ook waarom ik check-ins doe en niet alleen schema's stuur. Een schema is een momentopname. "
                  "Jouw week verandert, je werk verandert, je herstel verandert. De check-in is het moment waarop het "
                  "plan meebeweegt met je leven."),
            ("h2", "Waarom het in de app staat"),
            ("p", "Alles komt samen in de Everfit app. Je trainingen staan erin met sets, herhalingen en gewichten. "
                  "Je voedingsafspraken staan erin. Je voortgang staat erin. En de check-ins blijven staan, zodat je "
                  "ze kunt teruglezen."),
            ("p", "Dat teruglezen onderschatten veel mensen. Als je midden in een week zit waarin het tegenzit, is "
                  "het lastig om te zien dat er iets verandert. Als je dan teruggaat naar een check-in van twee "
                  "maanden geleden, lees je hoe je er toen in stond. Dat geeft vaak meer rust dan welk getal op de "
                  "weegschaal ook."),
            ("h2", "Wat je eruit haalt"),
            ("p", "Na een paar check-ins gebeurt er iets: je gaat zelf anders naar je week kijken. Je merkt eerder "
                  "waar het misgaat en je weet beter wat je eraan kunt doen. Dat is uiteindelijk het doel. Niet dat "
                  "je mij nodig blijft hebben, maar dat je zelf weet waar je aan werkt."),
        ],
    },
    {
        "slug": "je-eerste-weken-in-de-gym",
        "title": "Je eerste weken in de gym",
        "date": "2026-12-01",
        "photo": "studio-donker",
        "alt": "Mitchell Mak in een donkere studio",
        "lead": "De eerste weken gaan niet over zwaar tillen. Ze gaan over een schema dat bij je dagen past, de oefeningen leren en opschrijven wat je doet.",
        "body": [
            ("p", "De eerste keer in een gym is voor bijna iedereen ongemakkelijk. Je weet niet goed waar je moet "
                  "beginnen, je hebt het gevoel dat iedereen ziet dat je nieuw bent, en de apparaten zien eruit "
                  "alsof je er iets mee fout kunt doen. Dat gevoel gaat over, maar niet vanzelf. Het gaat over "
                  "doordat je een paar weken komt opdagen en merkt dat het went."),
            ("p", "Ik woog zelf ooit meer dan 100 kilo. Ik weet hoe het is om te beginnen zonder dat je al weet wat "
                  "je doet. Daarom begin ik met beginners nooit bij het zwaarste deel."),
            ("h2", "Kies het aantal dagen dat je echt hebt"),
            ("p", "De grootste fout in de eerste weken is een schema kiezen voor het leven dat je zou willen hebben. "
                  "Vijf dagen trainen klinkt serieus, maar als je er drie hebt, mislukt dat schema. En dan heb je "
                  "niet alleen twee trainingen gemist, je hebt ook het gevoel dat je het niet volhoudt."),
            ("p", "Kies het aantal dagen dat je in een gewone week echt haalt. Niet in je beste week. In een gewone "
                  "week, met werk, afspraken en een avond waarop je moe bent. Twee of drie goede trainingen per week "
                  "die je maanden volhoudt, doen meer dan vijf die je drie weken volhoudt."),
            ("h2", "Leer eerst de oefening, dan het gewicht"),
            ("p", "In de eerste weken is je doel niet om zwaar te tillen. Je doel is om de beweging te leren. Dat "
                  "betekent rustige herhalingen, een gewicht waarmee je de hele set netjes kunt uitvoeren, en "
                  "stoppen voordat je techniek wegzakt."),
            ("p", "Dat voelt soms te makkelijk. Toch is dit het deel dat later alles bepaalt. Als je een oefening "
                  "goed hebt geleerd, kun je er jarenlang zwaarder in worden. Als je hem verkeerd hebt geleerd, loop "
                  "je over een paar maanden vast en weet je niet waarom."),
            ("h2", "Schrijf op wat je doet"),
            ("p", "Noteer per oefening je sets, je herhalingen en je gewicht. In de app doe je dat tijdens je "
                  "training, dus het kost je niets extra. Zonder die gegevens train je elke week opnieuw op gevoel, "
                  "en gevoel is in de gym een slechte boekhouder."),
            ("p", "Het mooie is wat er daarna gebeurt. Na een paar weken zie je zwart op wit dat je bij dezelfde "
                  "oefening meer herhalingen haalt of een stap zwaarder bent gegaan. Dat is vaak het eerste moment "
                  "waarop het echt gaat leven."),
            ("h2", "Vertrouwen komt van herhaling"),
            ("p", "Mensen denken dat ze eerst zelfvertrouwen moeten hebben om de gym in te durven. In de praktijk "
                  "werkt het andersom. Je gaat, je doet je oefeningen, je gaat weer naar huis. En de week daarna "
                  "weet je waar je spullen liggen, welk apparaat je nodig hebt en wat je gaat doen."),
            ("p", "Dat is ook waarom ik je schema zo opbouw dat je in het begin dezelfde oefeningen herhaalt. Niet "
                  "omdat afwisseling slecht is, maar omdat herhaling je sneller op je gemak stelt dan variatie."),
            ("h2", "Wat je in week vier merkt"),
            ("p", "De meeste mensen merken in de eerste weken nog weinig aan de spiegel. Wat ze wel merken is dat de "
                  "drempel lager wordt. Je hoeft minder na te denken over of je gaat. Je weet wat je gaat doen als "
                  "je er bent. Dat is precies het fundament waar de rest op gebouwd wordt."),
        ],
    },
    {
        "slug": "afvallen-zonder-alles-te-schrappen",
        "title": "Afvallen zonder alles te schrappen",
        "date": "2026-11-24",
        "photo": "zee-portret-2",
        "alt": "Mitchell Mak aan zee",
        "lead": "Alles tegelijk schrappen houdt bijna niemand vol. Een plan dat rekening houdt met wat je graag eet en met je drukke dagen wel.",
        "body": [
            ("p", "Bijna iedereen begint met afvallen op dezelfde manier: alles eruit. Geen brood, geen snacks, geen "
                  "avondje bestellen. De eerste twee weken gaat dat prima. Daarna komt er een week waarin het leven "
                  "gewoon doorgaat: een verjaardag, een late werkdag, een avond waarop je te moe bent om te koken."),
            ("p", "En dan voelt het alsof jij gefaald hebt. Terwijl je vooral een plan had dat niet bij je leven "
                  "paste."),
            ("h2", "Begin bij de week die je nu hebt"),
            ("p", "Voordat je iets verandert, is het handig om te weten hoe je week er echt uitziet. Hoe vaak eet je "
                  "buiten de deur? Op welke dagen heb je geen tijd om te koken? Wanneer eet je uit gewoonte en "
                  "wanneer uit honger?"),
            ("p", "Dat klinkt saai, maar het scheelt je maanden. De meeste mensen hebben niet twintig dingen nodig "
                  "die anders moeten. Ze hebben er twee of drie, en die zitten bijna altijd in dezelfde momenten van "
                  "de week."),
            ("h2", "Houd wat je lekker vindt"),
            ("p", "Als je favoriete eten volledig uit je plan verdwijnt, heb je geen plan maar een proefperiode. "
                  "Daarom bouw ik een voedingsplan liever rondom wat je graag eet. Dat betekent niet dat alles kan. "
                  "Het betekent dat we de dingen die je echt lekker vindt inplannen in plaats van verbieden."),
            ("p", "Wat daarbij helpt is eiwit. Een maaltijd met voldoende eiwit houdt je langer vol en maakt het "
                  "makkelijker om de rest van de dag normaal te eten. Dat is vaak het eerste wat we samen aanpassen, "
                  "nog voordat we naar de rest kijken."),
            ("h2", "Maak een plan voor je drukke dagen"),
            ("p", "Je plan wordt niet getest op de rustige zondag. Het wordt getest op de dinsdag waarop je om zeven "
                  "uur thuiskomt. Daarom spreken we voor die dagen iets korters af: een vaste maaltijd die je zonder "
                  "nadenken kunt maken, of een keuze die je onderweg kunt halen."),
            ("p", "Zodra je voor je drukke dagen een antwoord hebt, verdwijnt het grootste deel van het gedoe. Niet "
                  "omdat die dagen makkelijker worden, maar omdat je er niet meer elke keer opnieuw over hoeft te "
                  "beslissen."),
            ("h2", "Consistentie wint van perfectie"),
            ("p", "Een week waarin je het grootste deel van de tijd je afspraken haalt, is meer waard dan een week "
                  "die perfect begon en na vier dagen omviel. Dat klinkt als een dooddoener, maar het verandert wel "
                  "hoe je naar een mindere dag kijkt."),
            ("p", "Een avond waarop het anders liep is geen reden om de week af te schrijven. Het is een avond. De "
                  "volgende maaltijd is gewoon weer een maaltijd volgens plan."),
            ("h2", "Wat je hiermee wint"),
            ("p", "Rust, vooral. Als je vooraf weet wanneer je traint en wat je ongeveer eet, hoef je er de rest van "
                  "de dag niet meer over na te denken. Dat scheelt een hoop energie, en het maakt de kans veel groter "
                  "dat je over een half jaar nog steeds bezig bent."),
            ("p", "En dat is uiteindelijk wat het verschil maakt. Niet de strengste week, maar de week die je nog "
                  "twintig keer kunt herhalen."),
        ],
    },
]

POST_CTA = ("Wil je dit samen aanpakken?",
            "Stuur me een bericht via WhatsApp. We bespreken je doel en kijken of coaching bij je past.")


def post_card(p, level=3):
    return (f'<a class="post" href="blog/{p["slug"]}.html" data-rv>'
            f'{img(p["photo"], "", sizes="(max-width:860px) 100vw, 32vw")}'
            f'<span class="post-in"><span class="post-date">{nl_date(p["date"])}</span>'
            f'<h{level}>{p["title"]}</h{level}>'
            f'<span class="post-more">Lees verder {icon("arrow-right")}</span></span></a>')


def post_body(p):
    out = []
    for kind, val in p["body"]:
        if kind == "h2":
            out.append(f"<h2>{val}</h2>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in val) + "</ul>")
        else:
            out.append(f"<p>{val}</p>")
    return "".join(out)


def read_time(p):
    words = len(" ".join(v if isinstance(v, str) else " ".join(v) for _, v in p["body"]).split())
    return max(2, round(words / 200))


def article(p):
    others = [q for q in POSTS if q["slug"] != p["slug"]][:2]
    return (phead("Blog", p["title"], p["lead"], p["photo"], p["alt"],
                  meta=f'{nl_date(p["date"])} &middot; {read_time(p)} min lezen')
            + section(f"""<p class="art-back" data-rv><a class="arrow" href="blog.html">{icon('arrow-left')} Alle artikelen</a></p>
<div class="art"><div class="art-body">{post_body(p)}{mail_block(f"blog-{p['slug']}")}</div>
<aside class="art-side"><div class="art-cta"><h2>{POST_CTA[0]}</h2><p>{POST_CTA[1]}</p>
{btn("Kennismaken via WhatsApp", WA, "btn-red", "whatsapp-logo", ext=True)}
<p class="art-note">Beginners zijn welkom. Personal training in Den Haag kan op aanvraag.</p></div></aside></div>""")
            + section(f'<div class="sec-h" data-rv><h2 class="h2">Meer <em>artikelen.</em></h2></div>'
                      f'<div class="posts posts-2">{"".join(post_card(q) for q in others)}</div>', "sec sec-blue"))


BLOG_PAGE = (phead("Blog", "Lezen over <em>trainen en voeding.</em>",
                   "Korte stukken over wat ik in de coaching het vaakst uitleg. Zonder hypes, wel praktisch.",
                   "zee-portret-2", "Mitchell Mak aan zee")
             + section(f'<div class="sec-h" data-rv><h2 class="h2">Alle <em>artikelen.</em></h2>'
                       f'<p class="sub">Nieuwe stukken komen hier vanzelf bij.</p></div>'
                       f'<div class="posts">{"".join(post_card(p) for p in POSTS)}</div>', "sec sec-blue"))


# ---------------------------------------------------------------- home sections

STORY = section(f"""<div class="story">
<div class="story-txt" data-rv><p class="eyebrow">Mijn transformatie</p>
<h2 class="h2">Ik weet hoe het voelt <em>om te beginnen.</em></h2>
<p>Ik woog ooit meer dan 100 kilo. Inmiddels ben ik zo'n 30 kilo afgevallen en stond ik in oktober 2026 voor het
eerst op een bodybuildingpodium. Niet omdat ik altijd wist wat ik deed, maar omdat ik ben blijven beginnen.</p>
<p>Misschien wil je afvallen, aankomen of sterker worden. Misschien wil je vooral beter in je vel zitten en met
meer vertrouwen de gym in. Dat zijn allemaal goede redenen. We beginnen bij wie je nu bent, niet bij wie je had
moeten zijn.</p>
<p class="acts">{btn("Lees mijn verhaal", "mijn-verhaal.html", "btn-line", "arrow-right")}</p></div>
<div data-rv>{ba_block()}</div>
</div>""")

AANPAK = [
    ("barbell", "Training", "Je krijgt een schema dat past bij je doel, je ervaring en de dagen waarop je echt tijd hebt om te trainen."),
    ("fork-knife", "Voeding", "We kijken naar wat je graag eet en hoe je dagen eruitzien. Daar maken we een plan omheen dat ook op een drukke dag te volgen is."),
    ("chat-circle-dots", "Check-ins", "We bespreken je voortgang, wat goed gaat en waar je vastloopt. Daarna weet je waar je je de komende week op richt."),
]

AANPAK_SEC = section(f"""<div class="sec-h split" data-rv><div><p class="eyebrow">Online coaching</p>
<h2 class="h2">Weet waar je <em>aan werkt.</em></h2></div>
<p class="sub">Hoe vaak kan ik trainen? Wat eet ik op een drukke dag? En wanneer moet ik iets aanpassen? Dat zijn
de vragen waar we samen mee aan de slag gaan.</p></div>
<div class="cards3">{"".join(f'<article class="card" data-rv style="--d:{i * .08}s"><span class="n">0{i + 1}</span><span class="ic">{icon(ic)}</span><h3>{t}</h3><p>{d}</p></article>' for i, (ic, t, d) in enumerate(AANPAK))}</div>
<p class="acts" data-rv>{btn("Zo werkt de coaching", "coaching.html", "btn-line", "arrow-right")}</p>""", "sec sec-blue")

EVERFIT = [
    ("Training", "barbell", "Wat train je vandaag?",
     "Open je schema in de gym. Per oefening zie je het aantal sets en herhalingen. Vul je gewicht in, dan weet je de volgende keer precies waar je bent gebleven.",
     "Bovenlichaam", "Maandag", [("Bankdrukken", "3 × 8"), ("Lat pulldown", "3 × 10"), ("Biceps curl", "3 × 12")],
     "Lukt de laatste set nog niet? Dan houden we hetzelfde gewicht aan."),
    ("Voeding", "fork-knife", "Wat eet je op een drukke dag?",
     "Ik maak je voedingsplan rond wat je graag eet. Werk je tot laat, dan bedenken we samen een snelle maaltijd. Je kunt MyFitnessPal aan Everfit koppelen.",
     "Mijn maaltijden", "Woensdag", [("Ontbijt", "Kwark met fruit"), ("Lunch", "Wrap met kip"), ("Na je dienst", "Omelet met brood")],
     "Leg de wraps vanavond al klaar. Dan kun je ze morgen zo meenemen."),
    ("Voortgang", "trend-up", "Word je sterker?",
     "Vergelijk je trainingen over meerdere weken. Eén herhaling extra met hetzelfde gewicht telt ook. Ik kijk met je mee en bepaal samen met jou wanneer het zwaarder kan.",
     "Bankdrukken", "Laatste set bij 40 kg", [("Week 1", "6 reps"), ("Week 2", "7 reps"), ("Week 3", "8 reps")],
     "Je haalt nu alle acht herhalingen. Hoe voelde de laatste?"),
    ("Check-in", "chat-circle-dots", "Past je schema nog?",
     "Bij je check-in vertel je wat lukte en waar je vastliep. Heb je volgende week minder tijd? Dan pas ik je schema aan en zie je in Everfit wat er verandert.",
     "Mijn check-in", "Zondag", [("Trainingen", "2 van 3"), ("Herstel", "Goed"), ("Volgende week", "2 avonden vrij")],
     "Ik verdeel je oefeningen over twee dagen. Dinsdag en vrijdag train je je hele lichaam."),
]


def everfit_sec(coaching=False):
    controls, screens = [], []
    for i, (name, ic, title, copy, heading, day, rows, tip) in enumerate(EVERFIT):
        controls.append(f'<label><input type="radio" name="ef-view"{" checked" if not i else ""}>'
                        f'<span>{icon(ic)}{name}</span></label>')
        items = "".join(f'<div><span>{key}</span><b>{value}</b></div>' for key, value in rows)
        art = ('<svg class="ef-plot" viewBox="0 0 240 80" aria-hidden="true">'
               '<path d="M8 70 L120 42 L232 10" fill="none" stroke="currentColor" stroke-width="4"/>'
               '<circle cx="8" cy="70" r="6"/><circle cx="120" cy="42" r="6"/><circle cx="232" cy="10" r="6"/></svg>'
               if i == 2 else icon(ic))
        screens.append(f'<div class="ef-slide"><div class="ef-info"><h3>{title}</h3><p>{copy}</p></div>'
                       f'<div class="ef-device"><div class="ef-top">Everfit <small>{name}</small></div>'
                       f'<div class="ef-cover">{art}<small>{day}</small><strong>{heading}</strong></div>'
                       f'<div class="ef-data">{items}</div><div class="ef-tip">'
                       f'{img("site-mitchell-portret", "", sizes="40px")}<b>Mitchell Mak</b><p>{tip}</p></div></div></div>')
    action = (btn("Plan je kennismaking", "kennismaken.html", "btn-red", "arrow-up-right") if coaching
              else btn("Bekijk een voorbeeldweek", "coaching.html#voorbeeldweek"))
    return f"""<section class="ef" data-dark id="everfit" aria-labelledby="ef-title">
<div class="wrap ef-inner" data-rv>
<div class="ef-intro"><p class="eyebrow">Online coaching met Everfit</p>
<h2 id="ef-title">Jouw coach <br><em>in je zak.</em></h2>
<p>Ik zet je plan klaar in Everfit. Jij houdt bij hoe het gaat. Samen bepalen we wat je volgende stap wordt.</p></div>
<div class="ef-pick" role="radiogroup" aria-label="Bekijk een onderdeel van Everfit">{''.join(controls)}</div>
<div class="ef-art" aria-hidden="true"></div>{''.join(screens)}
<div class="ef-action">{action}</div><small class="ef-note">Voorbeeld van je coaching, geen echte appschermen.</small>
</div></section>"""


WEEK = section(f"""<div class="sec-h split" data-rv><div><p class="eyebrow">Voorbeeldweek</p>
<h2 class="h2">Van drie trainingen <em>naar twee.</em></h2></div>
<p class="sub">Stel dat je volgende week een extra avonddienst hebt. Zo passen we je plan in Everfit aan.</p></div>
<ol class="steps ef-week">
<li class="step"><span class="step-n">01</span><h3>Maandag</h3><p>Je noteert bij het bankdrukken 40 kilo. In de laatste set haal je acht herhalingen. Vorige week waren dat er zeven.</p></li>
<li class="step"><span class="step-n">02</span><h3>Woensdag</h3><p>Je werkt laat. We kiezen een lunch die je vooraf kunt maken en een snelle maaltijd voor als je thuiskomt.</p></li>
<li class="step"><span class="step-n">03</span><h3>Zondag</h3><p>Bij je check-in geef je aan dat je straks alleen dinsdag en vrijdag kunt trainen. Ik bekijk welke oefeningen je deze week hebt gedaan.</p></li>
<li class="step"><span class="step-n">04</span><h3>Nieuwe week</h3><p>In Everfit staan nu twee trainingen voor je hele lichaam. Je ziet meteen welke oefeningen je op dinsdag doet en met welk gewicht je begint.</p></li>
</ol>""", sid="voorbeeldweek")


def reviews_sec():
    cards = "".join(review_card(n, s, t) for n, s, t in REVIEWS)
    return section(f"""<div class="rev-top"><div data-rv><p class="eyebrow">Reviews</p>
<h2 class="h2">Wat anderen <em>ervaren.</em></h2>
<p class="sub">Deze reviews staan op Google en zijn geschreven door de mensen zelf.</p></div>{google_badge()}</div>
<div class="revs">{cards}</div>
<div class="rev-foot" data-rv><a class="arrow" href="{REVIEW_URL}" target="_blank" rel="noopener">Schrijf een review {icon('arrow-up-right')}</a>
<a class="arrow" href="resultaten.html">Bekijk alle resultaten {icon('arrow-right')}</a></div>""", "sec sec-blue")


def videos_sec(vids):
    head = row_head("YouTube", "Laatste <em>video's.</em>",
                    f'<a class="arrow" href="videos.html">Alle video\'s {icon("arrow-right")}</a>')
    return section(row([video_card(v) for v in vids[:8]], "Laatste video's", head))


def instagram_sec(igs):
    tiles = "".join(ig_tile(p) for p in igs[:6])
    return section(f"""<div class="sec-h split" data-rv><div><p class="eyebrow">Instagram</p>
<h2 class="h2">Kijk mee <em>in de week.</em></h2></div>
<div class="sec-h-r"><p class="sub">Trainingen, check-ins en de weg naar mijn eerste wedstrijd.</p>
{btn("Volg @mitchellmakk", IG_URL, "btn-line", "instagram-logo", ext=True)}</div></div>
<div class="ig-row">{tiles}</div>
<div class="calc-band" data-rv>
<div><p class="eyebrow">Gratis tool</p><h2 class="h2">Bereken je <em>calorieën en eiwit.</em></h2>
<p>Een richtlijn op basis van je lengte, gewicht, leeftijd, hoe actief je bent en je doel. Richtlijn, geen medisch
advies, maar wel een goed startpunt voor een gesprek.</p>
<p class="acts">{btn("Start de berekening", "calculator.html", "btn-red", "calculator")}</p></div>
<div class="calc-vis">
<div class="calc-pill"><span>Calorieën per dag</span><b>kcal</b></div>
<div class="calc-pill"><span>Eiwit per dag</span><b>gram</b></div>
<div class="calc-pill"><span>Jouw doel</span><b>afvallen, onderhouden of aankomen</b></div>
</div></div>""")


def blog_sec():
    head = (f'<div class="sec-h split" data-rv><div><p class="eyebrow">Blog</p>'
            f'<h2 class="h2">Lezen over <em>trainen en voeding.</em></h2></div>'
            f'<div class="sec-h-r"><p class="sub">Korte stukken over wat ik in de coaching het vaakst uitleg.</p>'
            f'<a class="arrow" href="blog.html">Alle artikelen {icon("arrow-right")}</a></div></div>')
    return section(head + f'<div class="posts">{"".join(post_card(p) for p in POSTS[:3])}</div>'
                   + mail_block("home"), "sec sec-blue")


def home(vids=(), igs=()):
    return (HERO + showcase() + STORY + AANPAK_SEC + everfit_sec() + reviews_sec() + videos_sec(vids) + instagram_sec(igs)
            + blog_sec() + MEET + section(faq_block(FAQ)))


# ---------------------------------------------------------------- mijn verhaal

CHAPTERS = [
    ("01", "Meer dan 100 kilo",
     ["Ik woog ooit meer dan 100 kilo. Deze spiegelselfies komen uit die tijd.",
      "Ik laat ze zien omdat ze erbij horen. Ik ben niet begonnen als iemand die wist wat hij deed. Ik begon als "
      "iemand die zich niet prettig voelde in zijn eigen lijf en niet goed wist waar hij moest beginnen.",
      "Sta jij nu op dat punt? Dan is dat geen slechte plek om te beginnen. Het is gewoon het begin."],
     lambda: (figure("spiegel-voor-1", "Mitchell maakt een spiegelselfie toen hij meer dan 100 kilo woog",
                     cls="mf mf-tall", sizes="(max-width:1020px) 50vw, 24vw")
              + figure("spiegel-voor-2", "Spiegelselfie van Mitchell voor zijn transformatie",
                       cls="mf mf-sq", sizes="(max-width:1020px) 50vw, 24vw")
              + loop_video("spiegel-voor", "Mitchell voor de spiegel voor zijn transformatie"))),
    ("02", "De eerste stap",
     ["De eerste stap was kleiner dan je zou denken. Ik ging naar de gym, leerde de oefeningen en ging me verdiepen "
      "in voeding.",
      "In het begin deed ik vooral veel na. Daarna ging ik begrijpen waarom iets werkt: waarom eiwit je helpt, waarom "
      "je je gewichten noteert, en waarom een schema dat bij je week past meer oplevert dan een schema dat alleen op "
      "papier mooi is.",
      "Dat is precies de kennis die ik nu gebruik als ik met jou een plan maak."],
     lambda: figure("site-mitchell-portret", "Portret van Mitchell Mak", cls="mf mf-nat")),
    ("03", "30 kilo verder",
     ["Inmiddels ben ik zo'n 30 kilo afgevallen.",
      "Het ging niet in een rechte lijn. Er waren weken waarin het liep en weken waarin het niet liep. Wat het "
      "verschil maakte, is dat ik bleef beginnen. Niet de strengste week, maar de week die ik nog twintig keer kon "
      "herhalen.",
      "Daarom werk ik met jou ook niet toe naar een perfecte week. We zoeken naar een manier van trainen en eten die "
      "je over een half jaar nog steeds volhoudt."],
     lambda: figure("voor-na-collage", "Twee foto's van Mitchell naast elkaar, links later en rechts toen",
                    cls="mf mf-nat", cap="Links later, rechts toen.")),
    ("04", "Het podium",
     ["In oktober 2026 stond ik voor het eerst op een bodybuildingpodium: de natural wedstrijd van WNBF Nederland. "
      "Ik ging naar huis met een medaille.",
      "Backstage stond mijn eigen coach naast me. Ik weet dus ook hoe het is om aan de andere kant te staan: om "
      "iemand te hebben die meekijkt, bijstuurt en je eraan herinnert waar je mee bezig bent.",
      "Een wedstrijd hoeft helemaal niet jouw doel te zijn. Voor mij was het een manier om te zien hoe ver ik kon "
      "komen met een plan en een hoop geduld."],
     lambda: (figure("podium-vuist", "Mitchell balt zijn vuist op het podium", cls="mf mf-tall",
                     sizes="(max-width:1020px) 50vw, 24vw")
              + figure("medaille-met-coach", "Mitchell met zijn medaille naast zijn coach", cls="mf mf-sq",
                       sizes="(max-width:1020px) 50vw, 24vw")
              + loop_video("medaille-close", "Close-up van de medaille"))),
]

MEENEEM = [
    ("calendar-blank", "Rust",
     "Vooraf weten wanneer je traint en wat je eet scheelt je een hoop beslissingen. En een hoop energie."),
    ("handshake", "Acceptatie",
     "We beginnen bij wie je nu bent, niet bij wie je had moeten zijn. Eerst lekker in je vel, dan resultaat."),
    ("trend-up", "Consistentie",
     "Mindset en consistentie doen meer dan een perfecte week. Een mindere dag is een dag, geen reden om te stoppen."),
]

GALERIJ = [
    ("podium-pose", "Mitchell poseert op het podium"),
    ("podium-kniel", "Mitchell poseert geknield op het podium"),
    ("podium-vergelijking", "Mitchell vergelijkt zijn pose met een andere atleet"),
    ("backstage-coach", "Mitchell wordt backstage klaargemaakt door zijn coach"),
    ("podium-dubbele-biceps", "Mitchell doet een dubbele biceps pose"),
    ("podium-publiek", "Mitchell op het podium met publiek op de achtergrond"),
    ("podium-zij", "Mitchell poseert van opzij"),
    ("podium-lineup", "De line-up van de wedstrijd op het podium"),
]


def chapter(num, title, paras, media):
    body = "".join(f"<p>{t}</p>" for t in paras)
    kind = "m-one" if "mf-nat" in media else "m-trio"
    return (f'<li class="chap" data-rv><div class="chap-txt"><span class="chap-n">{num}</span>'
            f'<h2 class="h2">{title}</h2>{body}</div>'
            f'<div class="chap-media {kind}">{media}</div></li>')


def verhaal_page():
    chaps = "".join(chapter(n, t, p, m()) for n, t, p, m in CHAPTERS)
    cards = "".join(f'<article class="card" data-rv style="--d:{i * .08}s"><span class="ic">{icon(ic)}</span>'
                    f'<h3>{t}</h3><p>{d}</p></article>' for i, (ic, t, d) in enumerate(MEENEEM))
    gal = "".join(figure(s, a, cls="mf mf-nat", sizes="(max-width:860px) 50vw, 30vw") for s, a in GALERIJ)
    return (phead("Mijn verhaal", "Ik weet hoe het is <em>om te beginnen.</em>",
                  "Ik woog ooit meer dan 100 kilo. Inmiddels ben ik zo'n 30 kilo afgevallen en stond ik in oktober "
                  "2026 op mijn eerste natural bodybuildingwedstrijd.",
                  "podium-front", "Mitchell Mak op het podium van WNBF Nederland",
                  meta="Van spiegelselfie naar podium")
            + section(f'<ol class="chaps">{chaps}</ol>')
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Wat ik meeneem</p>'
                      f'<h2 class="h2">Wat ik daarvan meeneem <em>in jouw coaching.</em></h2></div>'
                      f'<p class="sub">Ik heb niet de makkelijkste route gelopen. Juist daardoor weet ik welke '
                      f'dingen het verschil maken als je begint.</p></div>'
                      f'<div class="cards3">{cards}</div>', "sec sec-blue")
            + section(f'<div class="sec-h" data-rv><p class="eyebrow">In beeld</p>'
                      f'<h2 class="h2">WNBF Nederland, <em>oktober 2026.</em></h2>'
                      f'<p class="sub">De dag zelf, backstage en op het podium.</p></div>'
                      f'<div class="mason">{gal}</div>', "sec sec-blue")
            + cta_band("Zo ziet de <em>coaching eruit.</em>",
                       "Een trainingsschema dat bij je dagen past, een voedingsplan rond wat je graag eet en "
                       "check-ins waarin we samen bijsturen.",
                       btn("Bekijk de coaching", "coaching.html", "btn-solid", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap", cls="sec sec-blue"))


# ---------------------------------------------------------------- coaching

STAPPEN = [
    ("01", "Kennismaken",
     "Je stuurt me een bericht via WhatsApp. We bespreken je doel en kijken samen of coaching bij je past. Daarna "
     "bepaal je zelf of je start."),
    ("02", "Jouw plan",
     "Je trainingsschema bouw ik op rond je doel, je ervaring en de dagen waarop je echt kunt trainen. Je "
     "voedingsplan maken we rond wat je graag eet en rond je drukke dagen."),
    ("03", "In de app",
     "Alles komt samen in Everfit: je trainingen met sets, herhalingen en gewichten, je voedingsafspraken en je "
     "voortgang. MyFitnessPal kun je eraan koppelen."),
    ("04", "Check-ins",
     "We bespreken je voortgang: wat goed gaat, waar je vastloopt en waar je je de komende week op richt. Zo "
     "beweegt het plan mee met je leven."),
]

KRIJGT = [
    ("barbell", "Een persoonlijk trainingsschema",
     "Opgebouwd rond je doel, je ervaring en de dagen die je in een gewone week echt hebt."),
    ("fork-knife", "Een voedingsplan dat past",
     "Rond wat je graag eet en rond de dagen waarop je weinig tijd hebt om te koken."),
    ("chat-circle-dots", "Check-ins over je voortgang",
     "We kijken terug op je week en bepalen samen waar je je daarna op richt."),
    ("device-mobile", "Alles in de Everfit app",
     "Je trainingen, je voedingsafspraken en je voortgang op een plek. Check-ins kun je teruglezen."),
    ("seal-check", "Beginners zijn welkom",
     "We beginnen bij wie je nu bent. Je hoeft geen ervaring te hebben om te starten."),
    ("map-pin", "Personal training in Den Haag",
     "Samen in de gym staan kan op aanvraag. Stuur me een bericht, dan kijken we wat er mogelijk is."),
]

VOOR_WIE = [
    "Je wilt afvallen",
    "Je wilt aankomen",
    "Je wilt sterker worden",
    "Je wilt met meer vertrouwen de gym in",
    "Je begint net en weet nog niet waar je moet beginnen",
]

FAQ_EXTRA = [
    ("Wat gebeurt er in een check-in?",
     "We kijken terug op je week: wat ging goed, waar liep je vast en wat betekent dat voor de week die komt. Je "
     "eindigt met een of twee dingen waar je je op richt. De check-ins blijven in de app staan, dus je kunt ze "
     "teruglezen."),
    ("Kan ik MyFitnessPal blijven gebruiken?",
     "Ja. MyFitnessPal kun je aan Everfit koppelen, zodat je voedingsafspraken en wat je eet bij elkaar staan."),
    ("Wat als mijn week anders loopt dan gepland?",
     "Dan bespreken we dat in de check-in. Een plan dat niet bij je week past, passen we aan. Daar zijn de "
     "check-ins voor."),
    ("Hoe vaak moet ik trainen?",
     "Je schema past bij het aantal dagen dat je in een gewone week echt haalt. Dat bespreken we bij het maken van "
     "je plan."),
]


def coaching_page():
    stappen = "".join(f'<li class="step" data-rv style="--d:{i * .07}s"><span class="step-n">{n}</span>'
                      f'<h3>{t}</h3><p>{d}</p></li>' for i, (n, t, d) in enumerate(STAPPEN))
    krijgt = "".join(f'<li class="get">{icon(ic)}<span><b>{t}</b>{d}</span></li>' for ic, t, d in KRIJGT)
    wie = "".join(f'<li>{icon("check")}<span>{w}</span></li>' for w in VOOR_WIE)
    return (phead("Online coaching met Mitchell Mak", "Een plan dat <em>met je meebeweegt.</em>",
                  "Ik maak je schema voor de dagen waarop je kunt trainen. In Everfit volg ik je voortgang en "
                  "na je check-in passen we je training en voeding aan waar dat nodig is.",
                  "studio-donker", "Mitchell Mak in de studio", meta="Persoonlijke begeleiding via Everfit")
            + everfit_sec(coaching=True)
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Hoe het werkt</p>'
                      f'<h2 class="h2">Van bericht <em>naar plan.</em></h2></div>'
                      f'<p class="sub">Vier stappen. Je zit nergens aan vast voordat we elkaar hebben gesproken.</p>'
                      f'</div><ol class="steps">{stappen}</ol>')
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Wat je krijgt</p>'
                      f'<h2 class="h2">Eén traject, <em>helemaal op jou.</em></h2></div>'
                      f'<p class="sub">Geen pakketten om uit te kiezen. We maken een plan dat bij jouw week past en '
                      f'sturen het onderweg bij.</p></div>'
                      f'<ul class="gets">{krijgt}</ul>', "sec sec-blue")
            + WEEK
            + section(f'<div class="split-img"><div data-rv><p class="eyebrow">Voor wie</p>'
                      f'<h2 class="h2">Voor wie dit <em>bedoeld is.</em></h2>'
                      f'<p class="sub">Je hoeft geen doel te hebben dat op een podium eindigt. De meeste mensen die '
                      f'ik begeleid willen vooral beter in hun vel zitten en weten waar ze aan werken.</p>'
                      f'<ul class="ticks">{wie}</ul>'
                      f'<p class="acts">{btn("Kennismaken", "kennismaken.html", "btn-solid", "arrow-up-right")}</p></div>'
                      f'<div data-rv>{figure("zee-portret-2", "Mitchell Mak aan zee", cls="mf mf-nat")}</div></div>',
                      "sec sec-blue")
            + section(f'<div class="panel" data-rv><span class="ic">{icon("map-pin")}</span>'
                      f'<div><h2 class="h3">Personal training in Den Haag</h2>'
                      f'<p>Liever samen in de gym staan? Personal training in Den Haag kan op aanvraag. Stuur me een '
                      f'bericht, dan kijken we wat er mogelijk is.</p></div>'
                      f'{btn("Vraag het via WhatsApp", WA, "btn-line", "whatsapp-logo", ext=True)}</div>'
                      + faq_block(FAQ + FAQ_EXTRA, title="Alles wat je <em>wilt weten.</em>")))
    # Geen eigen CTA-band meer: die zei hetzelfde als de CTA-rij in de footer.


# ---------------------------------------------------------------- resultaten

def resultaten_page(igs):
    cards = "".join(review_card(n, s, t) for n, s, t in REVIEWS)
    joas = next((p for p in igs if p["slug"] == "ig-klant-joas"), None)
    tile = f'<div class="ig-one">{ig_tile(joas)}</div>' if joas else ""
    return (phead("Resultaten", "Wat anderen <em>ervaren.</em>",
                  "Alle reviews hieronder staan op Google en zijn door de mensen zelf geschreven.",
                  "podium-vergelijking", "Mitchell Mak vergelijkt zijn pose met een andere atleet",
                  meta="4,7 gemiddeld, uit 3 reviews")
            + section(f'<div class="rev-top"><div data-rv><p class="eyebrow">Google-reviews</p>'
                      f'<h2 class="h2">Letterlijk zoals ze <em>geschreven zijn.</em></h2>'
                      f'<p class="sub">Ik plaats ze onbewerkt en voeg er niets aan toe. Wil je ze zelf nalezen of er '
                      f'een achterlaten? Dat kan op Google.</p></div>{google_badge()}</div>'
                      f'<div class="revs">{cards}</div>'
                      f'<div class="rev-foot" data-rv><a class="arrow" href="{REVIEW_URL}" target="_blank" '
                      f'rel="noopener">Schrijf een review {icon("arrow-up-right")}</a></div>', "sec sec-blue")
            + section(f'<div class="story"><div class="story-txt" data-rv><p class="eyebrow">Mijn eigen resultaat</p>'
                      f'<h2 class="h2">Zo begon ik <em>zelf.</em></h2>'
                      f'<p>Ik woog ooit meer dan 100 kilo. Inmiddels ben ik zo\'n 30 kilo afgevallen en stond ik in '
                      f'oktober 2026 op het podium van WNBF Nederland.</p>'
                      f'<p>Het duurde jaren en het ging niet in een rechte lijn. Juist daarom weet ik hoe het is om '
                      f'te beginnen, en waarom een plan dat bij je leven past meer oplevert dan de strengste week.</p>'
                      f'<p class="acts">{btn("Lees mijn verhaal", "mijn-verhaal.html", "btn-line", "arrow-right")}</p>'
                      f'</div><div data-rv>{ba_block()}</div></div>')
            + section(f'<div class="split-img"><div data-rv><p class="eyebrow">Op Instagram</p>'
                      f'<h2 class="h2">Zelfde gewicht. <em>Toch droger.</em></h2>'
                      f'<p class="sub">Deze post staat op mijn eigen Instagram: het resultaat van drie maanden '
                      f'online coaching, bij hetzelfde gewicht op de weegschaal. De weegschaal vertelt dus niet het '
                      f'hele verhaal.</p>'
                      f'<p class="acts">{btn("Volg @mitchellmakk", IG_URL, "btn-solid", "instagram-logo", ext=True)}</p>'
                      f'</div>{tile}</div>', "sec sec-blue")
            + cta_band("Zelf ervaren <em>hoe dit werkt?</em>",
                       "In de coaching maken we een trainingsschema en een voedingsplan die bij jouw week passen, en "
                       "sturen we in de check-ins samen bij.",
                       btn("Bekijk de coaching", "coaching.html", "btn-solid", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap"))


# ---------------------------------------------------------------- video's

def shorts_sec(shorts):
    """Shorts staan in een eigen rij met 9:16-tegels, zodat het 16:9-raster heel blijft."""
    if not shorts:
        return ""
    head = row_head("Shorts", "Korte <em>video's.</em>", nav=len(shorts) > 2)
    return section(row([video_card(v, vertical=True) for v in shorts], "Shorts", head), "sec sec-blue")


def videos_page(vids, igs):
    lang = [v for v in vids if not v["short"]]
    kort = [v for v in vids if v["short"]]
    cards = "".join(video_card(v) for v in lang)
    tiles = "".join(ig_tile(p) for p in igs)
    telling = f"{len(vids)} video's" + (f", waarvan {len(kort)} short" + ("s" if len(kort) > 1 else "") if kort else "")
    return (phead("Video's", "Meekijken <em>in de praktijk.</em>",
                  "Trainingen, voeding en de weg naar mijn eerste wedstrijd. Nieuwe video's komen hier vanzelf bij.",
                  "backstage-coach", "Mitchell Mak backstage met zijn coach", meta=telling)
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">YouTube</p>'
                      f'<h2 class="h2">Alles van <em>het kanaal.</em></h2></div>'
                      f'<div class="sec-h-r"><p class="sub">Deze lijst komt rechtstreeks uit mijn YouTube-kanaal en '
                      f'ververst zichzelf. Klik op een video om hem hier af te spelen.</p>'
                      f'{btn("Abonneer op YouTube", YT_URL, "btn-line", "youtube-logo", ext=True)}</div></div>'
                      f'<div class="vids">{cards}</div>')
            + shorts_sec(kort)
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Instagram</p>'
                      f'<h2 class="h2">Kijk mee <em>in de week.</em></h2></div>'
                      f'<div class="sec-h-r"><p class="sub">Een selectie van mijn posts. Elke tegel opent de post op '
                      f'Instagram.</p>'
                      f'{btn("Volg @mitchellmakk", IG_URL, "btn-line", "instagram-logo", ext=True)}</div></div>'
                      f'<div class="ig-row ig-row-4">{tiles}</div>')
            + cta_band("Liever een plan <em>dan losse tips?</em>",
                       "In de coaching maken we een trainingsschema en een voedingsplan die bij jouw week passen.",
                       btn("Bekijk de coaching", "coaching.html", "btn-solid", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap", cls="sec sec-blue"))


# ---------------------------------------------------------------- calculator

# Zelfde sleutels en labels als in js/calc.js. De berekening zelf staat alleen daar.
ACTIVITEIT = [
    ("zittend", "Weinig beweging, zittend werk"),
    ("licht", "1 tot 2 keer per week sporten"),
    ("matig", "3 tot 4 keer per week sporten"),
    ("actief", "5 tot 6 keer per week sporten"),
    ("zeer-actief", "Elke dag sporten of zwaar werk"),
]
DOELEN = [("afvallen", "Afvallen"), ("onderhouden", "Op gewicht blijven"), ("aankomen", "Aankomen")]


def seg(name, items, checked, label):
    opts = "".join(f'<label class="seg-i"><input type="radio" name="{name}" value="{v}"'
                   f'{" checked" if v == checked else ""}><span>{t}</span></label>' for v, t in items)
    return (f'<fieldset class="cf"><legend class="cf-l">{label}</legend>'
            f'<div class="seg">{opts}</div></fieldset>')


def num_field(name, label, value, lo, hi, unit):
    return (f'<label class="cf"><span class="cf-l">{label}</span>'
            f'<span class="cf-in"><input type="number" id="cf-{name}" name="{name}" value="{value}" min="{lo}" '
            f'max="{hi}" step="1" inputmode="numeric" required><em>{unit}</em></span></label>')


def calculator_page():
    acts = "".join(f'<option value="{v}"{" selected" if v == "matig" else ""}>{t}</option>' for v, t in ACTIVITEIT)
    form = f"""<div class="calc">
<form class="calc-fields" id="calc-form" data-rv novalidate>
{seg("geslacht", [("man", "Man"), ("vrouw", "Vrouw")], "man", "Geslacht")}
<div class="cf-row">{num_field("leeftijd", "Leeftijd", 30, 14, 90, "jaar")}
{num_field("lengte", "Lengte", 180, 120, 230, "cm")}
{num_field("gewicht", "Gewicht", 80, 35, 250, "kg")}</div>
<label class="cf"><span class="cf-l">Hoe actief ben je?</span>
<span class="cf-in cf-sel"><select id="cf-activiteit" name="activiteit">{acts}</select>{icon("arrow-down")}</span></label>
{seg("doel", DOELEN, "afvallen", "Wat is je doel?")}
<p class="cf-note">{icon("check")} Je gegevens blijven in je eigen browser. De berekening wordt niet verstuurd of opgeslagen.</p>
</form>
<div class="calc-out" data-rv><div class="res">
<p class="eyebrow">Jouw richtlijn</p>
<div class="res-n"><b data-out="kcal">...</b><span>kcal per dag</span></div>
<div class="res-n res-n2"><b data-out="eiwit">...</b><span>gram eiwit per dag</span></div>
<ul class="res-rows">
<li><span>Ruststofwisseling</span><b data-out="bmr">...</b></li>
<li><span>Onderhoudsniveau</span><b data-out="onderhoud">...</b></li>
<li><span>Jouw doel</span><b data-out="doel">...</b></li>
</ul>
<p class="res-note" data-out="melding">Richtlijn, geen medisch advies.</p>
{btn("Bespreek dit in een kennismaking", "kennismaken.html", "btn-red", "arrow-up-right")}
<div class="res-mail"><p class="res-mail-t">Stuur mij tips om dit vol te houden</p>
{mail_form("calculator", "Stuur mij tips", extra=' data-calc')}</div>
</div></div></div>
<script src="js/calc.js?v={VER}" defer></script>"""
    uitleg = [
        ("Ruststofwisseling", "Wat je lichaam in rust verbruikt. Berekend met de formule van Mifflin-St Jeor, op "
                              "basis van je geslacht, leeftijd, lengte en gewicht."),
        ("Activiteit", "Je ruststofwisseling maal een factor die bij je week past, van weinig beweging (1,2) tot "
                       "elke dag sporten of zwaar werk (1,9)."),
        ("Je doel", "Afvallen rekent met 20 procent eronder, aankomen met 10 procent erboven. Op gewicht blijven "
                    "laat het onderhoudsniveau staan."),
        ("Eiwit", "1,6 tot 2,2 gram per kilo lichaamsgewicht. Daarom zie je een bereik en geen vast getal."),
    ]
    rijen = "".join(f'<li class="get">{icon("check")}<span><b>{t}</b>{d}</span></li>' for t, d in uitleg)
    return (phead("Gratis tool", "Calorie- en <em>eiwitcalculator.</em>",
                  "Een richtlijn voor je calorieën en eiwit per dag, op basis van je gegevens en je doel.",
                  "site-mitchell-zonsondergang", "Mitchell Mak bij zonsondergang",
                  meta="Richtlijn, geen medisch advies")
            + section(form)
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Hoe het werkt</p>'
                      f'<h2 class="h2">Waar deze getallen <em>vandaan komen.</em></h2></div>'
                      f'<p class="sub">Een calculator kent jouw week niet. Zie de uitkomst als een startpunt dat we '
                      f'samen bijstellen aan de hand van wat de weegschaal en je trainingen laten zien.</p></div>'
                      f'<ul class="gets">{rijen}</ul>', "sec sec-blue")
            + cta_band("Wat betekent dit <em>voor jou?</em>",
                       "Een getal is een startpunt, geen plan. In de coaching bouwen we er een voedingsplan omheen "
                       "dat past bij wat je graag eet en bij je drukke dagen.",
                       btn("Bekijk de coaching", "coaching.html", "btn-solid", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap"))


# ---------------------------------------------------------------- kennismaken

PROOF = [
    ("4,7", "star-fill", "Gemiddeld op Google, uit 3 reviews"),
    ("~30 kg", "", "Afgevallen sinds ik meer dan 100 kilo woog"),
    ("Podium", "medal", "WNBF Nederland, oktober 2026"),
    ("Everfit", "device-mobile", "Training, voeding en check-ins in een app"),
]

VERWACHTEN = [
    ("whatsapp-logo", "Je stuurt een bericht",
     "Via WhatsApp, in je eigen woorden. Je hoeft niets voorbereid te hebben."),
    ("chat-circle-dots", "We bespreken je doel",
     "Wat wil je bereiken en hoe ziet je week eruit? Daarna kijken we samen of coaching bij je past."),
    ("seal-check", "Jij bepaalt",
     "Past het, dan maken we een plan. Past het niet, dan zeg ik dat ook. Je bepaalt zelf of je start."),
]

KANALEN = [
    ("whatsapp-logo", "WhatsApp", TEL_TXT, "Stuur een bericht", WA, True),
    ("phone", "Bellen", TEL_TXT, "Bel me", f"tel:{TEL}", False),
    ("instagram-logo", "Instagram", "@mitchellmakk", "Bekijk mijn profiel", IG_URL, True),
]


def kennismaken_page():
    proofs = "".join(f'<li><span class="proof-n">{n}{icon(ic) if ic else ""}</span><span>{t}</span></li>'
                     for n, ic, t in PROOF)
    cards = "".join(f'<article class="card" data-rv style="--d:{i * .08}s"><span class="ic">{icon(ic)}</span>'
                    f'<h3>{t}</h3><p>{d}</p></article>' for i, (ic, t, d) in enumerate(VERWACHTEN))
    kanalen = "".join(f'<article class="chan" data-rv><span class="ic">{icon(ic)}</span><h3>{t}</h3>'
                      f'<p>{v}</p><a class="arrow" href="{href}"'
                      f'{" target=_blank rel=noopener" if ext else ""}>{lab} {icon("arrow-up-right")}</a></article>'
                      for ic, t, v, lab, href, ext in KANALEN)
    return (phead("Kennismaken", "Begin bij <em>een gesprek.</em>",
                  "Je stuurt me een bericht, we bespreken je doel en kijken of coaching bij je past. Daarna bepaal "
                  "je zelf of je start.",
                  "zee-portret-2", "Mitchell Mak aan zee", meta="Beginners zijn welkom")
            + section(f'<div class="meet"><div data-rv>{booking_box()}</div>'
                      f'<div data-rv><p class="eyebrow">Goed om te weten</p>'
                      f'<h2 class="h2">Met wie je <em>aan tafel zit.</em></h2>'
                      f'<p class="sub">Ik ben Mitchell Mak, online coach. Ik woog ooit meer dan 100 kilo en weet hoe '
                      f'het is om te beginnen zonder dat je al weet wat je doet.</p>'
                      f'<ul class="proofs">{proofs}</ul></div></div>')
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Wat kun je verwachten</p>'
                      f'<h2 class="h2">Een gesprek, <em>geen verkooppraatje.</em></h2></div>'
                      f'<p class="sub">We kijken of ik je verder kan helpen. Zo niet, dan hoor je dat gewoon.</p>'
                      f'</div><div class="cards3">{cards}</div>', "sec sec-blue")
            + section(f'<div class="sec-h" data-rv><p class="eyebrow">Contact</p>'
                      f'<h2 class="h2">Waar je me <em>bereikt.</em></h2>'
                      f'<p class="sub">Personal training in Den Haag kan op aanvraag. Stel die vraag gerust via '
                      f'hetzelfde kanaal.</p></div><div class="chans">{kanalen}</div>')
            + section(faq_block(FAQ, title="Nog even <em>dit.</em>", aside=False), "sec sec-blue"))


# ---------------------------------------------------------------- juridische pagina's

LEGAL_DATUM = "14 december 2026"
MAIL_LINK = f'<a href="mailto:{MAIL}">{MAIL}</a>'
WA_LINK = f'<a href="{WA}" target="_blank" rel="noopener">WhatsApp</a>'
AVG_LINK = ('<a href="https://www.autoriteitpersoonsgegevens.nl" target="_blank" rel="noopener">Autoriteit '
            "Persoonsgegevens</a>")


def legal_id(kop):
    """Kop naar een anker voor de zijnavigatie."""
    t = re.sub(r"<[^>]+>", "", kop).lower()
    for a, b in [("ë", "e"), ("é", "e"), ("è", "e"), ("ï", "i"), ("ö", "o"), ("ü", "u"), ("á", "a"), ("ó", "o")]:
        t = t.replace(a, b)
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t)).strip("-")


def legal_body(blokken):
    """[(kop, [tekst of ('ul', [...])])] naar de inhoud plus de bijbehorende zijnavigatie."""
    inhoud, nav = [], []
    for kop, delen in blokken:
        an = legal_id(kop)
        nav.append(f'<li><a href="#{an}">{kop}</a></li>')
        inhoud.append(f'<h2 id="{an}">{kop}</h2>')
        for d in delen:
            if isinstance(d, tuple):
                inhoud.append("<ul>" + "".join(f"<li>{i}</li>" for i in d[1]) + "</ul>")
            else:
                inhoud.append(f"<p>{d}</p>")
    return "".join(inhoud), "".join(nav)


def legal_page(eyebrow, h1, lead, photo, alt, blokken):
    inhoud, nav = legal_body(blokken)
    return (phead(eyebrow, h1, lead, photo, alt, meta=f"Laatst bijgewerkt: {LEGAL_DATUM}")
            + section(f'<div class="legal-wrap"><nav class="legal-nav" aria-label="Op deze pagina">'
                      f'<p class="legal-nav-t">Op deze pagina</p><ol>{nav}</ol></nav>'
                      f'<div class="legal" data-rv><p class="legal-upd">Laatst bijgewerkt: {LEGAL_DATUM}</p>'
                      f"{inhoud}</div></div>"))


def verwerkers():
    """De diensten die ik inschakel. Calendly staat er alleen in als die link ook echt gezet is."""
    lijst = [
        "<b>Everfit.</b> De coachingsapp waarin je trainingsschema, je voedingsafspraken, je voortgang en je "
        "check-ins staan. Ga je coachen, dan staan die gegevens daar.",
        "<b>FormSubmit.</b> Meld je je aan voor mijn mails, dan stuurt deze dienst jouw voornaam en e-mailadres door "
        "naar mijn mailbox.",
        "<b>WhatsApp (Meta).</b> Stuur je me een bericht via WhatsApp, dan loopt dat gesprek via WhatsApp.",
        "<b>Instagram (Meta).</b> Stuur je me een bericht op Instagram, dan loopt dat gesprek daar.",
        "<b>YouTube (Google).</b> Video's op deze site laden alleen als je externe media accepteert en er daarna zelf "
        "op klikt. Dan gaat dat via youtube-nocookie.com. Doe je dat niet, dan wordt er geen contact met YouTube "
        "gemaakt.",
        "<b>GitHub Pages.</b> Deze website staat bij deze hostingpartij. Bij het opvragen van een pagina verwerkt zij "
        "technische gegevens, zoals je IP-adres.",
        "<b>Google (e-mail).</b> Mijn mailbox draait bij Google. Mail die je me stuurt, komt daar binnen.",
    ]
    if CAL:
        lijst.append("<b>Calendly.</b> Plan je een kennismaking via de agenda op deze site, dan verwerkt Calendly de "
                     "gegevens die je daarbij invult.")
    return lijst


def privacy_blokken():
    return [
        ("Wie je gegevens verwerkt", [
            "MMAK Coaching (Mitchell Mak) is verwerkingsverantwoordelijke voor de persoonsgegevens die via deze "
            "website en via de coaching binnenkomen. Ik ben een eenmanszaak en doe de coaching zelf.",
            f"Je bereikt me per e-mail op {MAIL_LINK}, via {WA_LINK} of telefonisch op {TEL_TXT}.",
        ] + ([f"MMAK Coaching staat ingeschreven bij de Kamer van Koophandel onder nummer {KVK}."] if KVK else []) + [
            "In deze verklaring lees je welke gegevens ik verwerk, waarom ik dat doe, hoe lang ik ze bewaar en welke "
            "rechten je hebt.",
        ]),
        ("Welke gegevens ik verwerk", [
            "Dat hangt af van hoe je met me in contact komt.", ("ul", [
                "<b>Contact.</b> Je naam, je telefoonnummer, je e-mailadres of je Instagram-account, en de inhoud "
                "van je bericht.",
                "<b>Aanmelding voor mijn mails.</b> Je voornaam, je e-mailadres en de plek op de site waar je je "
                "aanmeldde. Meld je je aan vanaf de calculator, dan gaat de uitkomst van die berekening mee.",
                "<b>Intake en coaching.</b> Je leeftijd, lengte, gewicht, je doel, je ervaring met trainen, de dagen "
                "waarop je kunt trainen en wat je graag eet.",
                "<b>Gezondheidsgegevens.</b> Blessures, klachten, medicijngebruik en andere dingen die van belang "
                "zijn voor je schema. Dit zijn bijzondere persoonsgegevens en die verwerk ik alleen met jouw "
                "uitdrukkelijke toestemming.",
                "<b>Voortgang.</b> Je gewicht en metingen, je getrainde sets, herhalingen en gewichten, en de "
                "voortgangsfoto's die je zelf deelt.",
                "<b>Check-ins.</b> Wat we bespreken over je week en waar je je daarna op richt.",
                "<b>Administratie.</b> De gegevens die bij een factuur en mijn boekhouding horen.",
                "<b>Technische gegevens.</b> Bij het opvragen van een pagina verwerkt de hostingpartij onder meer je "
                "IP-adres. Ik gebruik geen bezoekersstatistieken.",
            ]),
        ]),
        ("Waarom ik ze verwerk en op welke grondslag", [
            "Ik verwerk niet meer dan nodig is, en altijd met een van deze redenen:", ("ul", [
                "<b>Uitvoering van de overeenkomst.</b> Je plan maken, bijsturen en de check-ins doen. Ook het "
                "beantwoorden van je vragen voordat we starten valt hieronder.",
                "<b>Toestemming.</b> Voor je gezondheidsgegevens, voor voortgangsfoto's, voor mijn mails en voor het "
                "laden van externe media op deze site. Toestemming kun je altijd intrekken.",
                "<b>Gerechtvaardigd belang.</b> Mijn eigen bedrijfsvoering, zoals contact onderhouden en de site "
                "veilig en werkend houden.",
                "<b>Wettelijke plicht.</b> Mijn administratie en de belastingaangifte.",
            ]),
        ]),
        ("Gezondheidsgegevens", [
            "Om een schema en een voedingsplan te maken dat bij je past, kan ik gegevens over je gezondheid nodig "
            "hebben. Die vraag ik alleen als het nodig is en verwerk ik alleen met jouw uitdrukkelijke toestemming.",
            "Ik gebruik ze uitsluitend voor je coaching en deel ze niet met anderen. Trek je je toestemming in, dan "
            "stop ik met het verwerken ervan. Dat kan betekenen dat ik je niet meer verantwoord kan begeleiden.",
            "Ik ben geen arts of diëtist en stel geen diagnoses. Heb je klachten of gebruik je medicijnen, overleg "
            "dan eerst met je arts.",
        ]),
        ("Voortgangsfoto's", [
            "Voortgangsfoto's deel je zelf en ze blijven van jou. Ik gebruik ze alleen om je voortgang te beoordelen.",
            "Ik plaats ze nooit op social media of op deze site zonder dat je daar apart toestemming voor geeft. Vraag "
            "je me ze te verwijderen, dan doe ik dat.",
        ]),
        ("Hoe lang ik gegevens bewaar", [
            "Niet langer dan nodig:", ("ul", [
                "Berichten van mensen die uiteindelijk geen klant worden: niet langer dan nodig om de vraag af te "
                "handelen.",
                "Gegevens uit de coaching: zolang we samenwerken en daarna zo lang als nodig is om vragen over het "
                "traject te kunnen beantwoorden.",
                "Aanmeldingen voor mijn mails: totdat je je afmeldt.",
                "Administratie: de wettelijke bewaartermijn voor de belastingdienst, die voor de meeste gegevens "
                "zeven jaar is.",
            ]),
        ]),
        ("Diensten van anderen", [
            "Ik schakel een paar diensten in. Zij verwerken alleen wat nodig is voor hun deel en mogen jouw gegevens "
            "niet voor zichzelf gebruiken:", ("ul", verwerkers()),
            "Verder verkoop ik je gegevens niet en deel ik ze niet met anderen, behalve als ik daar wettelijk toe "
            "verplicht ben.",
        ]),
        ("Doorgifte buiten de Europese Economische Ruimte", [
            "Een deel van deze diensten staat in de Verenigde Staten of verwerkt gegevens daar. Die doorgifte berust "
            "op het EU-US Data Privacy Framework of op de modelcontractbepalingen van de Europese Commissie, "
            "afhankelijk van de partij.",
            "Wil je weten welke afspraken er voor een bepaalde dienst gelden, stuur me dan een bericht.",
        ]),
        ("Beveiliging", [
            "Ik beveilig je gegevens met de maatregelen die ik redelijkerwijs kan nemen: apparaten met een "
            "schermvergrendeling, sterke wachtwoorden, waar mogelijk tweestapsverificatie en diensten die verkeer "
            "versleutelen.",
            "Deze website wordt via https aangeboden. Denk je dat er iets niet klopt met de beveiliging van je "
            "gegevens? Laat het me weten, dan pak ik het op.",
        ]),
        ("Mijn mails en afmelden", [
            "Meld je je aan voor mijn mails, dan krijg je tips over training, voeding en volhouden, en een seintje "
            "als er een nieuw artikel staat. Die toestemming geef je zelf met het vinkje bij het formulier.",
            f"Afmelden kan altijd via de afmeldlink in de mail of door me een bericht te sturen op {MAIL_LINK}. Na je "
            "afmelding gebruik ik je adres niet meer voor mails.",
        ]),
        ("Cookies en vergelijkbare technieken", [
            'Deze site gebruikt geen trackingcookies en geen bezoekersstatistieken. Wel sla ik je cookiekeuze op in '
            'de lokale opslag van je browser. Welke dat precies zijn, staat in de <a href="cookies.html">'
            "cookieverklaring</a>.",
            "De calculator rekent in je eigen browser. Wat je daar invult, wordt niet verstuurd en niet opgeslagen, "
            "tenzij je het formulier eronder zelf verstuurt.",
        ]),
        ("Je rechten", [
            "Je hebt het recht om:", ("ul", [
                "je gegevens in te zien;",
                "ze te laten corrigeren als ze niet kloppen;",
                "ze te laten verwijderen;",
                "de verwerking te laten beperken;",
                "je gegevens in een gangbaar bestand te ontvangen of te laten overdragen;",
                "bezwaar te maken tegen de verwerking;",
                "een eerder gegeven toestemming in te trekken, zonder dat dit iets afdoet aan wat daarvoor gebeurde.",
            ]),
            f"Stuur je verzoek naar {MAIL_LINK} of via {WA_LINK}. Ik reageer zo snel als ik kan en in elk geval "
            "binnen de wettelijke termijn van een maand. Om te voorkomen dat ik gegevens aan de verkeerde persoon "
            "geef, kan ik je vragen je verzoek te bevestigen vanaf het adres of nummer dat ik van je heb.",
        ]),
        ("Klacht indienen", [
            f"Kom je er met mij niet uit, dan kun je een klacht indienen bij de {AVG_LINK}. Dat is de "
            "toezichthouder op privacy in Nederland.",
        ]),
        ("Wijzigingen", [
            f"Deze privacyverklaring is voor het laatst bijgewerkt op {LEGAL_DATUM}. Verandert er iets aan de manier "
            "waarop ik met gegevens omga, dan pas ik deze tekst aan. De actuele versie staat altijd op deze pagina.",
        ]),
    ]


def cookie_blokken():
    opslag = [
        "<b>mmak_consent.</b> Onthoudt welke categorieën je hebt geaccepteerd of geweigerd, zodat ik het niet elk "
        "bezoek opnieuw hoef te vragen. Deze keuze vervalt na twaalf maanden, daarna vraag ik het opnieuw.",
        "<b>mmak_popup.</b> Onthoudt dat je de uitnodiging voor mijn mails hebt gezien, zodat die hooguit eens per "
        "dertig dagen verschijnt.",
    ]
    extern = [
        "<b>YouTube.</b> Klik je op een video nadat je externe media hebt geaccepteerd, dan laadt die video via "
        "youtube-nocookie.com. YouTube kan dan gegevens over het bekijken verwerken en opslag op je apparaat "
        "plaatsen. Accepteer je externe media niet, dan gebeurt dat niet en zie je alleen een afbeelding.",
    ]
    if CAL:
        extern.append("<b>Calendly.</b> Plan je een kennismaking via de agenda op deze site, dan plaatst Calendly "
                      "opslag die nodig is om die agenda te laten werken.")
    return [
        ("Wat cookies en lokale opslag zijn", [
            "Een cookie is een klein bestand dat een website op je apparaat zet. Lokale opslag werkt vergelijkbaar: "
            "je browser bewaart dan iets voor de site, maar stuurt het niet bij elk bezoek mee naar een server.",
            "Deze site plaatst zelf geen cookies. Ik gebruik alleen de lokale opslag van je browser om je keuze te "
            "onthouden. Externe video's kunnen wel cookies plaatsen, maar alleen als jij daar toestemming voor "
            "geeft en er zelf op klikt.",
        ]),
        ("Wat deze site opslaat", [
            "Dit bewaart de site in de lokale opslag van je browser:", ("ul", opslag),
            "Er zit geen persoonsgegeven in deze opslag waarmee ik je kan herkennen. Hij blijft op je eigen apparaat.",
        ]),
        ("De categorieën in de melding", [
            "In de cookiemelding kies je zelf wat er mag:", ("ul", [
                "<b>Noodzakelijk.</b> Nodig om de site te laten werken en om je keuze te onthouden. Deze kun je niet "
                "uitzetten, omdat de site zonder deze opslag je keuze telkens opnieuw zou vragen.",
                "<b>Externe media.</b> Video's van YouTube. Zet je dit uit, dan blijven video's een afbeelding met "
                "een afspeelknop en wordt er geen verbinding met YouTube gemaakt.",
                "<b>Marketing.</b> Hier gebruik ik op dit moment niets voor. Er staat geen advertentiepixel op deze "
                "site. Komt die er later, dan plaats ik die alleen als je deze categorie hebt geaccepteerd.",
            ]),
            "Weigeren is net zo makkelijk als accepteren: beide knoppen staan naast elkaar in de melding.",
        ]),
        ("Externe media", [
            "Accepteer je externe media, dan gebeurt er het volgende:", ("ul", extern),
        ]),
        ("Wat deze site niet doet", [
            "Om misverstanden te voorkomen:", ("ul", [
                "geen bezoekersstatistieken en geen analytics;",
                "geen advertentiecookies en geen pixels van sociale netwerken;",
                "de lettertypen staan op de server van de site zelf, er wordt niets bij een lettertypedienst "
                "opgehaald;",
                "de Instagram-tegels zijn gewone links naar Instagram, er laadt geen Instagram-script mee;",
                "de calculator rekent in je eigen browser en stuurt niets door.",
            ]),
        ]),
        ("Je keuze wijzigen of intrekken", [
            "Je kunt je keuze op elk moment aanpassen. Dat verandert alleen wat er vanaf dat moment gebeurt.",
            '<button class="btn btn-solid" type="button" data-cc="open">Cookie-instellingen openen</button>',
            "Onderaan elke pagina staat dezelfde knop, bij <b>Cookie-instellingen</b>.",
        ]),
        ("Opslag wissen in je browser", [
            "Wil je alles wissen wat deze site heeft opgeslagen, dan kan dat via de instellingen van je browser. "
            "Zoek daar naar het onderdeel over cookies en sitegegevens. Daarna vraag ik je keuze bij je volgende "
            "bezoek opnieuw.",
        ]),
        ("Wijzigingen", [
            f"Deze cookieverklaring is voor het laatst bijgewerkt op {LEGAL_DATUM}. Zet ik later iets nieuws in, dan "
            'pas ik deze tekst aan. Hoe ik met persoonsgegevens omga staat in de <a href="privacy.html">'
            "privacyverklaring</a>.",
        ]),
    ]


def av_blokken():
    return [
        ("Definities", [
            "In deze voorwaarden bedoel ik met:", ("ul", [
                "<b>Coach.</b> MMAK Coaching (Mitchell Mak), de gebruiker van deze voorwaarden"
                + (f", ingeschreven bij de Kamer van Koophandel onder nummer {KVK}." if KVK else "."),
                "<b>Client.</b> De persoon die een overeenkomst met de coach aangaat.",
                "<b>Overeenkomst.</b> De afspraak tussen coach en client over online coaching of personal training.",
                "<b>Diensten.</b> Online coaching met een trainingsschema, een voedingsplan en check-ins, en waar "
                "afgesproken personal training.",
                "<b>App.</b> De Everfit app waarin het schema, de voedingsafspraken, de voortgang en de check-ins "
                "staan.",
            ]),
        ]),
        ("Toepasselijkheid", [
            "Deze voorwaarden gelden voor elk aanbod en elke overeenkomst tussen de coach en de client, en voor alles "
            "wat daaruit volgt.",
            "Afwijkende afspraken gelden alleen als we ze samen hebben vastgelegd. Eigen inkoopvoorwaarden van de "
            "client wijs ik hierbij van de hand.",
            "Is een deel van deze voorwaarden ongeldig, dan blijven de overige delen gewoon gelden. Voor het "
            "ongeldige deel geldt een regeling die er qua strekking zo dicht mogelijk bij komt.",
        ]),
        ("Aanbod en totstandkoming", [
            "Een aanbod is een voorstel voor de inhoud, de duur en de prijs van de begeleiding. Je ontvangt dat "
            "aanbod per bericht of per e-mail.",
            "De overeenkomst komt tot stand zodra je het aanbod schriftelijk of per bericht aanvaardt, of zodra ik "
            "met jouw instemming begin met de uitvoering.",
            "Staat er een kennelijke vergissing of verschrijving in een aanbod, dan ben ik daar niet aan gebonden.",
        ]),
        ("Uitvoering van de coaching", [
            "De begeleiding is online, tenzij we iets anders afspreken. Je schema, je voedingsafspraken, je voortgang "
            "en je check-ins staan in de app.",
            "Ik stel je plan op aan de hand van de informatie die je me geeft: je doel, je ervaring, de dagen waarop "
            "je kunt trainen, je voorkeuren en wat je over je gezondheid vertelt. Tijdens het traject sturen we bij "
            "op basis van je voortgang.",
            "Ik voer de overeenkomst uit naar beste inzicht en vermogen. Het gaat om een inspanningsverplichting: ik "
            "zeg geen bepaald resultaat toe, omdat je uitkomst van veel dingen afhangt die ik niet in de hand heb, "
            "zoals je eigen inzet, je herstel, je gezondheid en je omstandigheden.",
            "Ik mag de uitvoering deels door iemand anders laten doen als dat voor een goede uitvoering nodig is. De "
            "afspraken met jou blijven dan gewoon bij mij liggen.",
        ]),
        ("Wat ik van de client verwacht", [
            "Voor een plan dat klopt, heb ik eerlijke en volledige informatie nodig. Daarom spreken we af dat je:",
            ("ul", [
                "juiste en volledige gegevens aanlevert, ook over je gezondheid, blessures en medicijngebruik;",
                "wijzigingen daarin zo snel mogelijk doorgeeft;",
                "bij twijfel over je gezondheid eerst een arts raadpleegt, en zeker bij klachten, een aandoening, "
                "zwangerschap of medicijngebruik;",
                "zelf stopt met een oefening zodra je pijn of ongemak voelt, en dat bij mij meldt;",
                "de oefeningen uitvoert zoals besproken en je eigen grenzen bewaakt;",
                "zelf verantwoordelijk blijft voor de keuzes die je maakt in training en voeding.",
            ]),
            "De coach is geen arts, fysiotherapeut of diëtist en stelt geen diagnoses. Advies van een behandelaar "
            "gaat altijd voor op het schema of het voedingsplan.",
        ]),
        ("Betaling", [
            "Je betaalt het bedrag dat in het aanbod of op de factuur staat, op de manier en binnen de termijn die "
            "daarin is vermeld. Staat er geen termijn, dan geldt een betaaltermijn van veertien dagen na de "
            "factuurdatum.",
            "Betaal je niet op tijd, dan stuur ik je eerst een herinnering met een redelijke termijn om alsnog te "
            "betalen. Daarna mag ik de wettelijke rente en de buitengerechtelijke incassokosten in rekening brengen "
            "volgens de wettelijke regeling.",
            "Bij een betalingsachterstand mag ik de begeleiding opschorten totdat je hebt betaald. Je blijft het "
            "afgesproken bedrag dan gewoon verschuldigd.",
        ]),
        ("Duur, opzegging en beëindiging", [
            "De overeenkomst loopt voor de periode die we samen hebben afgesproken en die in het aanbod of op de "
            "factuur staat.",
            "Opzeggen doe je schriftelijk of per bericht, tegen het einde van die periode. Is er geen periode "
            "afgesproken, dan kunnen we allebei opzeggen met een opzegtermijn van een kalendermaand.",
            "Beëindig je tussentijds, dan blijft de vergoeding voor de afgesproken periode verschuldigd, tenzij we "
            "iets anders afspreken. Al geleverde begeleiding wordt niet terugbetaald.",
            "Ik mag de overeenkomst beëindigen als je je ondanks een herinnering niet aan deze voorwaarden houdt, als "
            "je informatie hebt achtergehouden die voor de begeleiding van belang is, of als ik je op grond van wat "
            "ik weet niet verantwoord kan begeleiden. Ik laat dat weten met een toelichting.",
        ]),
        ("Herroepingsrecht voor consumenten", [
            "Ben je consument en kwam de overeenkomst op afstand tot stand, bijvoorbeeld via WhatsApp, e-mail of deze "
            "website, dan heb je veertien dagen bedenktijd. Binnen die termijn mag je de overeenkomst ontbinden "
            "zonder reden.",
            "Dat meld je me per e-mail of bericht. Je mag daarvoor het modelformulier voor herroeping gebruiken, maar "
            "dat hoeft niet.",
            "Wil je dat ik al tijdens de bedenktijd begin, dan vraag ik je daar uitdrukkelijk om te verzoeken. "
            "Herroep je daarna alsnog, dan betaal je een bedrag dat evenredig is aan wat ik op dat moment al heb "
            "geleverd.",
            "Is de begeleiding met jouw uitdrukkelijke instemming binnen de bedenktijd volledig uitgevoerd, dan "
            "vervalt je herroepingsrecht. Je verklaart daarmee afstand te doen van dat recht.",
            "Na een geldige herroeping betaal ik het eventueel te veel betaalde terug binnen veertien dagen.",
        ]),
        ("Afspraken voor personal training", [
            "Spreken we af voor personal training, dan geldt de afspraak voor het afgesproken tijdstip en de "
            "afgesproken locatie.",
            "Je kunt een afspraak tot vierentwintig uur van tevoren kosteloos verzetten of annuleren. Doe je dat "
            "later, dan is de afspraak verschuldigd. Kun je door ziekte of overmacht niet komen, laat het dan zo snel "
            "mogelijk weten, dan zoeken we samen naar een oplossing.",
            "Ben je te laat, dan loopt de afspraak gewoon door tot het afgesproken eindtijdstip.",
            "Moet ik een afspraak verzetten, dan laat ik dat zo snel mogelijk weten en plannen we een nieuw moment.",
        ]),
        ("Aansprakelijkheid", [
            "Trainen en het aanpassen van je voeding brengen altijd een risico met zich mee. Je traint op eigen "
            "verantwoordelijkheid en volgt het plan in je eigen tempo.",
            "Ik ben alleen aansprakelijk voor schade die het directe gevolg is van een toerekenbare tekortkoming van "
            "mijn kant. Die aansprakelijkheid is beperkt tot het bedrag dat je voor de betreffende overeenkomst hebt "
            "betaald.",
            "Ik ben niet aansprakelijk voor indirecte schade, zoals gederfde inkomsten, en niet voor schade die het "
            "gevolg is van onjuiste of onvolledige informatie van jouw kant, van het negeren van advies van een arts, "
            "of van het afwijken van het schema.",
            "Deze beperkingen gelden niet bij opzet of bewuste roekeloosheid van mijn kant, en niet als de wet iets "
            "anders voorschrijft.",
            "Je meldt schade zo snel mogelijk, uiterlijk binnen twee maanden nadat je die hebt ontdekt.",
        ]),
        ("Overmacht", [
            "Kan ik mijn afspraken tijdelijk niet nakomen door overmacht, zoals ziekte, uitval van diensten van "
            "anderen of een storing, dan schuiven de verplichtingen op zolang die situatie duurt.",
            "Duurt de overmacht langer dan twee maanden, dan mogen we allebei de overeenkomst beëindigen voor het "
            "deel dat nog niet is uitgevoerd, zonder dat er een vergoeding verschuldigd is.",
        ]),
        ("Intellectueel eigendom", [
            "De schema's, voedingsplannen, teksten, video's en andere materialen die je van mij krijgt, blijven van "
            "mij. Je mag ze gebruiken voor jezelf, zolang de overeenkomst loopt en daarna voor je eigen training.",
            "Delen, doorverkopen, publiceren of commercieel gebruiken mag niet zonder mijn schriftelijke toestemming.",
        ]),
        ("Privacy", [
            'Hoe ik met je persoonsgegevens omga, staat in de <a href="privacy.html">privacyverklaring</a>. Daar lees '
            "je ook hoe ik met gezondheidsgegevens en voortgangsfoto's omga en welke rechten je hebt.",
        ]),
        ("Klachten", [
            f"Ben je ergens niet tevreden over, laat het me dan weten via {MAIL_LINK} of {WA_LINK}. Doe dat zo snel "
            "mogelijk nadat je het hebt gemerkt, zodat we het nog kunnen oplossen.",
            "Ik reageer op je klacht en we proberen er samen uit te komen. Lukt dat niet, dan staat de weg naar de "
            "rechter open.",
        ]),
        ("Toepasselijk recht", [
            "Op deze voorwaarden en op elke overeenkomst is Nederlands recht van toepassing.",
            "Geschillen leggen we voor aan de bevoegde rechter in Nederland. Ben je consument, dan mag je binnen een "
            "maand nadat ik me op deze bepaling beroep kiezen voor de rechter die volgens de wet bevoegd is.",
        ]),
        ("Wijzigingen", [
            f"Deze voorwaarden zijn voor het laatst bijgewerkt op {LEGAL_DATUM}. Ik mag ze wijzigen voor nieuwe "
            "overeenkomsten. Voor een lopende overeenkomst gelden de voorwaarden zoals die bij het sluiten ervan "
            "golden, tenzij we samen iets anders afspreken.",
        ]),
    ]


def disclaimer_blokken():
    return [
        ("Waar deze site voor is", [
            "Op deze website deel ik algemene informatie over trainen, voeding en volhouden: in de teksten op de "
            "pagina's, in de blogartikelen, in de calculator en in de video's.",
            "Die informatie is algemeen van aard. Ze is niet afgestemd op jouw situatie, je gezondheid of je "
            "voorgeschiedenis. In de coaching kijk ik wel naar jouw situatie, maar dat is iets anders dan wat je hier "
            "leest.",
        ]),
        ("Geen medisch of dieetadvies", [
            "Ik ben geen arts, fysiotherapeut of diëtist. Wat je hier leest en ziet is geen medisch advies, geen "
            "dieetadvies en geen vervanging van een consult bij een behandelaar.",
            "Heb je klachten, een aandoening, een blessure, gebruik je medicijnen of ben je zwanger? Overleg dan "
            "eerst met je arts voordat je je training of je voeding aanpast. Advies van een behandelaar gaat altijd "
            "voor.",
            "Voel je tijdens het trainen pijn of ongemak, stop dan en zoek zo nodig hulp.",
        ]),
        ("De calculator", [
            "De calculator geeft een richtlijn voor je calorieën en je eiwit per dag. Hij rekent met de formule van "
            "Mifflin-St Jeor, een activiteitsfactor en een correctie voor je doel.",
            "Zo'n formule is een schatting op basis van gemiddelden. Je eigen verbruik kan hoger of lager liggen. "
            "Gebruik de uitkomst als startpunt en niet als voorschrift, en stuur bij op wat je in de praktijk ziet.",
            "De berekening gebeurt in je eigen browser. Er wordt niets verstuurd en niets opgeslagen.",
        ]),
        ("Resultaten verschillen per persoon", [
            "De voorbeelden op deze site, waaronder mijn eigen transformatie en mijn deelname aan een wedstrijd, "
            "laten zien wat er bij die personen gebeurde. Dat zegt niets over wat jij gaat bereiken.",
            "Je uitkomst hangt af van je startpunt, je inzet, je gezondheid, je herstel, je slaap, je werk en je "
            "omstandigheden. Ik zeg geen bepaald resultaat toe.",
        ]),
        ("Reviews", [
            "De reviews op deze site zijn echte Google-reviews die door de mensen zelf zijn geschreven. Ik neem ze "
            "letterlijk over en pas ze niet aan. Ik plaats geen reviews die ik zelf heb geschreven of laten "
            "schrijven, en ik betaal er niet voor.",
            f'Je kunt ze nalezen en zelf een review achterlaten op <a href="{REVIEW_URL}" target="_blank" '
            'rel="noopener">mijn Google-profiel</a>. Het gemiddelde cijfer op deze site komt uit die reviews.',
        ]),
        ("Foto's, video's en voorbeelden", [
            "De foto's en video's op deze site zijn van mij of van mijn eigen kanalen, tenzij anders vermeld.",
            "De schermen van de app op de homepage zijn een illustratie. Ze staan er om te laten zien hoe de app "
            "werkt en bevatten voorbeeldoefeningen, geen echte gegevens van een client.",
        ]),
        ("Links naar andere websites", [
            "Op deze site staan links naar andere websites en naar sociale netwerken, zoals Instagram, YouTube en "
            "Google.",
            "Ik heb geen invloed op wat daar staat of op hoe die partijen met je gegevens omgaan. Voor die websites "
            "gelden hun eigen voorwaarden en privacyverklaring.",
        ]),
        ("Intellectueel eigendom", [
            "De teksten, foto's, video's en vormgeving op deze site zijn van MMAK Coaching, tenzij anders vermeld. "
            "Overnemen of publiceren mag alleen met mijn schriftelijke toestemming.",
            "Een korte aanhaling met bronvermelding en een link naar de pagina mag altijd.",
        ]),
        ("Juistheid en wijzigingen", [
            "Ik stel deze site met zorg samen. Toch kan er iets verouderd of onvolledig zijn. Aan de informatie op "
            "deze site kun je geen rechten ontlenen.",
            f"Zie je een fout? Laat het me weten via {MAIL_LINK}. Deze disclaimer is voor het laatst bijgewerkt op "
            f"{LEGAL_DATUM}.",
        ]),
    ]


def privacy_page():
    return legal_page("Privacy", "Privacy<em>verklaring.</em>",
                      "Welke gegevens ik verwerk, waarom ik dat doe en welke rechten je hebt.",
                      "site-mitchell-portret", "Portret van Mitchell Mak", privacy_blokken())


def cookies_page():
    return legal_page("Cookies", "Cookie<em>verklaring.</em>",
                      "Wat deze site in je browser opslaat, waarom dat gebeurt en hoe je je keuze aanpast.",
                      "zee-portret-2", "Mitchell Mak aan zee", cookie_blokken())


def voorwaarden_page():
    return legal_page("Voorwaarden", "Algemene <em>voorwaarden.</em>",
                      "De afspraken die gelden bij online coaching en personal training van MMAK Coaching.",
                      "studio-donker", "Mitchell Mak in de studio", av_blokken())


def disclaimer_page():
    return legal_page("Disclaimer", "Dis<em>claimer.</em>",
                      "Hoe je de informatie op deze site, in de blog, in de calculator en in de video's moet lezen.",
                      "site-mitchell-zonsondergang", "Mitchell Mak bij zonsondergang", disclaimer_blokken())


def pages(vids=(), igs=()):
    """slug -> (title, description, body). Built on demand so the feed is only fetched once."""
    P = {
        "index": (f"{SITE} | Online coaching met Mitchell Mak",
                  "Persoonlijke online coaching: trainingsschema, voedingsplan en check-ins in de Everfit app. We beginnen bij wie je nu bent.",
                  home(vids, igs)),
        "mijn-verhaal": ("Mijn verhaal | " + SITE,
                         "Van meer dan 100 kilo naar het podium van WNBF Nederland. Het verhaal achter MMAK Coaching.",
                         verhaal_page()),
        "coaching": ("Coaching | " + SITE,
                     "Persoonlijk trainingsschema, voedingsplan en check-ins in de Everfit app. Beginners welkom.",
                     coaching_page()),
        "resultaten": ("Resultaten | " + SITE,
                       "Google-reviews van mensen die ik begeleidde, en mijn eigen transformatie.",
                       resultaten_page(igs)),
        "videos": ("Video's | " + SITE,
                   "Alle video's van het YouTube-kanaal van Mitchell Mak en zijn Instagram-posts.",
                   videos_page(vids, igs)),
        "blog": ("Blog | " + SITE, "Artikelen over afvallen, trainen en volhouden, in gewone taal.", BLOG_PAGE),
        "calculator": ("Calorie- en eiwitcalculator | " + SITE,
                       "Bereken een richtlijn voor je calorieën en eiwit per dag.",
                       calculator_page()),
        "kennismaken": ("Kennismaken | " + SITE,
                        "Stuur een bericht via WhatsApp. We bespreken je doel en kijken of coaching past.",
                        kennismaken_page()),
        "privacy": ("Privacyverklaring | " + SITE, "Hoe MMAK Coaching omgaat met je gegevens.",
                    privacy_page()),
        "cookies": ("Cookieverklaring | " + SITE,
                    "Wat deze site in je browser opslaat en hoe je je keuze aanpast.", cookies_page()),
        "algemene-voorwaarden": ("Algemene voorwaarden | " + SITE,
                                 "De afspraken bij online coaching en personal training van MMAK Coaching.",
                                 voorwaarden_page()),
        "disclaimer": ("Disclaimer | " + SITE,
                       "Hoe je de informatie op deze site, in de blog en in de calculator moet lezen.",
                       disclaimer_page()),
        **{f"blog/{p['slug']}": (f"{p['title']} | {SITE}", p["lead"], article(p)) for p in POSTS},
    }
    return P


# ---------------------------------------------------------------- palet

PALET = {"black": "#080808", "blue": "#59cbf4", "white": "#ffffff"}

# Resten van het oude goud/creme/bruin-palet. Komt er een terug, dan valt de build om.
OUD_PALET = ("#faf8f4", "#efe8dc", "#d3c6b5", "#231f1a", "#655b50", "#211e19", "#e5c187", "#8a6a2f",
             "#f5f0e8", "#a99d8d", "#3b342b", "#2a2219", "#15130f", "#1a1713", "#262219", "#332c23",
             "#2b2620", "#f0d3a3", "#3a332b", "229,193,135", "245,240,232", "250,248,244", "20,17,13",
             "27,24,20", "26,23,19", "33,30,25", "138,106,47", "35,31,26", "18,16,13")


def _kanaal(waarde):
    c = waarde / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def helderheid(kleur, onder=None, alpha=1.0):
    """Relatieve helderheid (WCAG). Een doorzichtige kleur wordt eerst over `onder` gelegd."""
    h = kleur.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if onder is not None and alpha < 1:
        o = onder.lstrip("#")
        rgb = [alpha * v + (1 - alpha) * int(o[i:i + 2], 16) for v, i in zip(rgb, (0, 2, 4))]
    return 0.2126 * _kanaal(rgb[0]) + 0.7152 * _kanaal(rgb[1]) + 0.0722 * _kanaal(rgb[2])


def contrast(voor, achter, alpha=1.0):
    a, b = helderheid(voor, achter, alpha), helderheid(achter)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


# (naam, voorgrond, achtergrond, alpha, eis) - 4.5 voor gewone tekst, 3 voor grote tekst, iconen en randen
PALET_PAREN = [
    ("witte tekst op zwart", PALET["white"], PALET["black"], 1.0, 4.5),
    ("witte bijtekst 72% op zwart", PALET["white"], PALET["black"], 0.72, 4.5),
    ("zwarte tekst op blauw", PALET["black"], PALET["blue"], 1.0, 4.5),
    ("zwarte bijtekst 75% op blauw", PALET["black"], PALET["blue"], 0.75, 4.5),
    ("zwarte tekst op blauwe knop", PALET["black"], PALET["blue"], 1.0, 4.5),
    ("blauwe koppen en iconen op zwart", PALET["blue"], PALET["black"], 1.0, 3.0),
    ("zwarte tekst op wit", PALET["black"], PALET["white"], 1.0, 4.5),
    ("knoprand wit 50% op zwart", PALET["white"], PALET["black"], 0.5, 3.0),
    ("knoprand zwart 50% op blauw", PALET["black"], PALET["blue"], 0.5, 3.0),
]


def check_palet(css=""):
    """Elke tokencombinatie die de site gebruikt haalt de WCAG AA-eis, en het oude palet is weg."""
    for naam, voor, achter, alpha, eis in PALET_PAREN:
        got = contrast(voor, achter, alpha)
        assert got >= eis, f"contrast {naam}: {got:.2f} < {eis}"
    for kleur in OUD_PALET:
        assert kleur not in css.lower(), f"oude kleur {kleur} staat nog in de css"


# ---------------------------------------------------------------- build

def prepare():
    """Fill the globals the page shell needs: inlined CSS, inlined icons, version hash."""
    import hashlib
    global CSS, ICONS, VER
    CSS_SRC = "\n".join((ROOT / "css" / name).read_text(encoding="utf-8")
                        for name in ("fonts.css", "site.css", "showcase.css", "editorial.css"))
    CSS = " ".join(l.strip() for l in CSS_SRC.splitlines() if l.strip() and not l.strip().startswith("/*"))
    check_palet(CSS)
    bron = b"".join((ROOT / f).read_bytes().replace(b"\r\n", b"\n") for f in ["css/site.css", "js/site.js", "js/popup.js", "js/calc.js"])  # same hash on Windows (CRLF) and the Linux Action
    VER = hashlib.md5(bron).hexdigest()[:8]
    ICONS = {f.stem: f.read_text(encoding="utf-8").strip().replace("<svg ", '<svg aria-hidden="true" focusable="false" ')
             for f in (ROOT / "icons").glob("*.svg")}


def render(slug, title, desc, body, slugs):
    html = page(slug, title, desc, body, prefix="../" * slug.count("/"))
    return re.sub(r'<i class="ph ph-([a-z0-9-]+)"([^>]*)></i>',
                  lambda m: f'<i class="ph ph-{m[1]}"{m[2]}>{ICONS[m[1]]}</i>', html)


LEGAL = ("privacy", "cookies", "algemene-voorwaarden", "disclaimer")


def check(slug, html, outdir, slugs):
    assert not re.search("[—–]", html), f"{slug}: em/en dash in output"
    laag = html.lower()
    for kleur in OUD_PALET:
        assert kleur not in laag, f"{slug}: oude kleur {kleur} staat nog in de pagina"
    if slug in LEGAL:
        assert f"Laatst bijgewerkt: {LEGAL_DATUM}" in html, f"{slug}: geen datum 'laatst bijgewerkt'"
        koppen = re.findall(r'<h2 id="([a-z0-9-]+)">', html)
        links = re.findall(r'<li><a href="#([a-z0-9-]+)">', html)
        assert koppen and links == koppen, f"{slug}: zijnavigatie dekt de h2-koppen niet"
    assert "KvK" not in html or KVK, f"{slug}: KvK genoemd zonder nummer"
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

    nl = chr(10)  # no <lastmod>: a daily date would make the YouTube Action commit every day
    urls = "".join(f"<url><loc>{BASE if s == 'index' else BASE + s + '.html'}</loc></url>{nl}" for s in P)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>{nl}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{nl}{urls}</urlset>{nl}', encoding="utf-8")
    (ROOT / "robots.txt").write_text(nl.join(
        ["User-agent: *", "Allow: /" if LIVE else "Disallow: /", f"Sitemap: {BASE}sitemap.xml", ""]), encoding="utf-8")
    print(f"built {len(P)} pages, v {VER}")


if __name__ == "__main__":
    build()
