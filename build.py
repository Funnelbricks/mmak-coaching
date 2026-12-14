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
<nav aria-label="Juridisch"><a href="privacy.html">Privacy</a>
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
<meta name="color-scheme" content="only light"><meta name="theme-color" content="#211e19">
<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE}"><meta property="og:locale" content="nl_NL">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fonts/dm-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/barlow-condensed-800.woff2" as="font" type="font/woff2" crossorigin>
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
            f'<input class="ba-range" type="range" min="0" max="100" value="50" step="1" aria-label="Vergelijk toen en later">'
            f'<span class="ba-line"></span><span class="ba-knob">{icon("arrows-left-right")}</span>'
            f'<span class="ba-tag l">Toen</span><span class="ba-tag r">Later</span></div>'
            f'<p class="ba-cap">{cap}</p>')


def cta_band(title, text, acts, eyebrow="Volgende stap", cls="sec"):
    """Donkere afgeronde band met een kop en knoppen. Sluit de inhoudelijke pagina's af."""
    return section(f'<div class="band" data-dark data-rv><div><p class="eyebrow">{eyebrow}</p>'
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
<button class="btn btn-gold" type="submit">{knop}</button></div>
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
je externe media accepteert. Meer lezen? Dat staat in de <a href="privacy.html">privacyverklaring</a>.</p>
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
{btn("Kennismaken via WhatsApp", WA, "btn-gold", "whatsapp-logo", ext=True)}
<p class="art-note">Beginners zijn welkom. Personal training in Den Haag kan op aanvraag.</p></div></aside></div>""")
            + section(f'<div class="sec-h" data-rv><h2 class="h2">Meer <em>artikelen.</em></h2></div>'
                      f'<div class="posts posts-2">{"".join(post_card(q) for q in others)}</div>', "sec sec-sand"))


BLOG_PAGE = (phead("Blog", "Lezen over <em>trainen en voeding.</em>",
                   "Korte stukken over wat ik in de coaching het vaakst uitleg. Zonder hypes, wel praktisch.",
                   "zee-portret-2", "Mitchell Mak aan zee")
             + section(f'<div class="sec-h" data-rv><h2 class="h2">Alle <em>artikelen.</em></h2>'
                       f'<p class="sub">Nieuwe stukken komen hier vanzelf bij.</p></div>'
                       f'<div class="posts">{"".join(post_card(p) for p in POSTS)}</div>'))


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
<p class="acts" data-rv>{btn("Zo werkt de coaching", "coaching.html", "btn-line", "arrow-right")}</p>""", "sec sec-sand")

PHONES = f"""<div class="phones" data-rv>
<div class="phone"><div class="phone-s">
<div class="phone-top"><b>Je trainingen</b><span></span></div>
<div class="phone-row"><span><b>Bankdrukken</b>Borst</span><em>3 x 8</em></div>
<div class="phone-row"><span><b>Lat pulldown</b>Rug</span><em>3 x 10</em></div>
<div class="phone-row"><span><b>Beenpers</b>Benen</span><em>3 x 12</em></div>
<div class="phone-row"><span><b>Biceps curl</b>Armen</span><em>3 x 12</em></div>
<p class="phone-note">{icon('check')} Je gewichten log je per set</p></div></div>
<div class="phone"><div class="phone-s">
<div class="phone-top"><b>Je voeding</b><span></span></div>
<div class="phone-row"><span><b>Eiwit</b>Bij elke maaltijd</span><em>{icon('check')}</em></div>
<div class="phone-row"><span><b>Wat je graag eet</b>Blijft erin</span><em>{icon('check')}</em></div>
<div class="phone-row"><span><b>Drukke dag</b>Kortere variant</span><em>{icon('check')}</em></div>
<p class="phone-note">{icon('check')} MyFitnessPal koppel je eraan</p></div></div>
<div class="phone"><div class="phone-s">
<div class="phone-top"><b>Je voortgang</b><span></span></div>
<div class="phone-row"><span><b>Check-in</b>Deze week</span><em>{icon('trend-up')}</em></div>
<div class="phone-bars" aria-hidden="true"><i style="--h:34%"></i><i style="--h:52%"></i><i style="--h:44%"></i><i style="--h:66%"></i><i style="--h:58%"></i><i style="--h:80%"></i></div>
<p class="phone-note">{icon('check')} Terugkijken op eerdere check-ins</p></div></div>
</div>"""

EVERFIT_LEAD = ("Open Everfit voor je volgende training, houd je voortgang bij en kijk terug op je check-ins. Zo weet "
                "je ook tussen onze gesprekken door precies waar je aan werkt.")


def everfit_sec(lead=EVERFIT_LEAD):
    return section(f"""<div class="app-in">
<div data-rv><p class="eyebrow">De coachingsapp</p>
<h2 class="h2">Alles in <em>één app.</em></h2>
<p class="lead">{lead}</p>
<ul class="app-list">
<li>{icon('barbell')}<span><b>Je trainingen.</b> Bekijk je oefeningen en houd per training je sets, herhalingen en gewichten bij.</span></li>
<li>{icon('fork-knife')}<span><b>Je voeding.</b> Je voedingsafspraken staan op een plek. MyFitnessPal kun je aan Everfit koppelen.</span></li>
<li>{icon('trend-up')}<span><b>Je voortgang.</b> Zie wat er verandert en kijk terug op wat we in eerdere check-ins bespraken.</span></li>
</ul></div>
<div>{PHONES}<p class="illu">Illustratie van de app, voorbeeldoefeningen</p></div>
</div>""", "sec sec-dark")


def reviews_sec():
    cards = "".join(review_card(n, s, t) for n, s, t in REVIEWS)
    return section(f"""<div class="rev-top"><div data-rv><p class="eyebrow">Reviews</p>
<h2 class="h2">Wat anderen <em>ervaren.</em></h2>
<p class="sub">Deze reviews staan op Google en zijn geschreven door de mensen zelf.</p></div>{google_badge()}</div>
<div class="revs">{cards}</div>
<div class="rev-foot" data-rv><a class="arrow" href="{REVIEW_URL}" target="_blank" rel="noopener">Schrijf een review {icon('arrow-up-right')}</a>
<a class="arrow" href="resultaten.html">Bekijk alle resultaten {icon('arrow-right')}</a></div>""")


def videos_sec(vids):
    head = row_head("YouTube", "Laatste <em>video's.</em>",
                    f'<a class="arrow" href="videos.html">Alle video\'s {icon("arrow-right")}</a>')
    return section(row([video_card(v) for v in vids[:8]], "Laatste video's", head), "sec sec-sand")


def instagram_sec(igs):
    tiles = "".join(ig_tile(p) for p in igs[:6])
    return section(f"""<div class="sec-h split" data-rv><div><p class="eyebrow">Instagram</p>
<h2 class="h2">Kijk mee <em>in de week.</em></h2></div>
<div class="sec-h-r"><p class="sub">Trainingen, check-ins en de weg naar mijn eerste wedstrijd.</p>
{btn("Volg @mitchellmakk", IG_URL, "btn-line", "instagram-logo", ext=True)}</div></div>
<div class="ig-row">{tiles}</div>
<div class="calc-band" data-dark data-rv>
<div><p class="eyebrow">Gratis tool</p><h2 class="h2">Bereken je <em>calorieën en eiwit.</em></h2>
<p>Een richtlijn op basis van je lengte, gewicht, leeftijd, hoe actief je bent en je doel. Richtlijn, geen medisch
advies, maar wel een goed startpunt voor een gesprek.</p>
<p class="acts">{btn("Start de berekening", "calculator.html", "btn-gold", "calculator")}</p></div>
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
                   + mail_block("home"), "sec sec-sand")


def home(vids=(), igs=()):
    return (HERO + STORY + AANPAK_SEC + everfit_sec() + reviews_sec() + videos_sec(vids) + instagram_sec(igs)
            + blog_sec() + section(faq_block(FAQ)))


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
                      f'<div class="cards3">{cards}</div>', "sec sec-sand")
            + section(f'<div class="sec-h" data-rv><p class="eyebrow">In beeld</p>'
                      f'<h2 class="h2">WNBF Nederland, <em>oktober 2026.</em></h2>'
                      f'<p class="sub">De dag zelf, backstage en op het podium.</p></div>'
                      f'<div class="mason">{gal}</div>')
            + cta_band("Zo ziet de <em>coaching eruit.</em>",
                       "Een trainingsschema dat bij je dagen past, een voedingsplan rond wat je graag eet en "
                       "check-ins waarin we samen bijsturen.",
                       btn("Bekijk de coaching", "coaching.html", "btn-gold", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap", cls="sec sec-sand"))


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
    return (phead("Online coaching", "Weet waar je <em>aan werkt.</em>",
                  "Een trainingsschema dat past bij je doel en je dagen, een voedingsplan rond wat je graag eet, en "
                  "check-ins waarin we samen bijsturen.",
                  "studio-donker", "Mitchell Mak in de studio", meta="Een coachingstraject, geen pakketten")
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Hoe het werkt</p>'
                      f'<h2 class="h2">Van bericht <em>naar plan.</em></h2></div>'
                      f'<p class="sub">Vier stappen. Je zit nergens aan vast voordat we elkaar hebben gesproken.</p>'
                      f'</div><ol class="steps">{stappen}</ol>')
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Wat je krijgt</p>'
                      f'<h2 class="h2">Eén traject, <em>helemaal op jou.</em></h2></div>'
                      f'<p class="sub">Geen pakketten om uit te kiezen. We maken een plan dat bij jouw week past en '
                      f'sturen het onderweg bij.</p></div>'
                      f'<ul class="gets">{krijgt}</ul>', "sec sec-sand")
            + everfit_sec("Je plan staat niet in een pdf die je kwijtraakt. Open Everfit voor je volgende training, "
                          "houd je sets en gewichten bij en kijk terug op wat we in de check-ins bespraken.")
            + section(f'<div class="split-img"><div data-rv><p class="eyebrow">Voor wie</p>'
                      f'<h2 class="h2">Voor wie dit <em>bedoeld is.</em></h2>'
                      f'<p class="sub">Je hoeft geen doel te hebben dat op een podium eindigt. De meeste mensen die '
                      f'ik begeleid willen vooral beter in hun vel zitten en weten waar ze aan werken.</p>'
                      f'<ul class="ticks">{wie}</ul>'
                      f'<p class="acts">{btn("Kennismaken", "kennismaken.html", "btn-ink", "arrow-up-right")}</p></div>'
                      f'<div data-rv>{figure("zee-portret-2", "Mitchell Mak aan zee", cls="mf mf-nat")}</div></div>')
            + section(f'<div class="panel" data-rv><span class="ic">{icon("map-pin")}</span>'
                      f'<div><h2 class="h3">Personal training in Den Haag</h2>'
                      f'<p>Liever samen in de gym staan? Personal training in Den Haag kan op aanvraag. Stuur me een '
                      f'bericht, dan kijken we wat er mogelijk is.</p></div>'
                      f'{btn("Vraag het via WhatsApp", WA, "btn-line", "whatsapp-logo", ext=True)}</div>'
                      + faq_block(FAQ + FAQ_EXTRA, title="Alles wat je <em>wilt weten.</em>"), "sec sec-sand")
            + cta_band("Begin bij <em>een gesprek.</em>",
                       "We bespreken je doel en kijken of coaching bij je past. Daarna bepaal je zelf of je start.",
                       btn("Kennismaken", "kennismaken.html", "btn-gold", "arrow-up-right")
                       + btn("Bekijk de resultaten", "resultaten.html", "btn-line", "arrow-right"),
                       eyebrow="Volgende stap"))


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
                      f'rel="noopener">Schrijf een review {icon("arrow-up-right")}</a></div>')
            + section(f'<div class="story"><div class="story-txt" data-rv><p class="eyebrow">Mijn eigen resultaat</p>'
                      f'<h2 class="h2">Zo begon ik <em>zelf.</em></h2>'
                      f'<p>Ik woog ooit meer dan 100 kilo. Inmiddels ben ik zo\'n 30 kilo afgevallen en stond ik in '
                      f'oktober 2026 op het podium van WNBF Nederland.</p>'
                      f'<p>Het duurde jaren en het ging niet in een rechte lijn. Juist daarom weet ik hoe het is om '
                      f'te beginnen, en waarom een plan dat bij je leven past meer oplevert dan de strengste week.</p>'
                      f'<p class="acts">{btn("Lees mijn verhaal", "mijn-verhaal.html", "btn-line", "arrow-right")}</p>'
                      f'</div><div data-rv>{ba_block()}</div></div>', "sec sec-sand")
            + section(f'<div class="split-img"><div data-rv><p class="eyebrow">Op Instagram</p>'
                      f'<h2 class="h2">Zelfde gewicht. <em>Toch droger.</em></h2>'
                      f'<p class="sub">Deze post staat op mijn eigen Instagram: het resultaat van drie maanden '
                      f'online coaching, bij hetzelfde gewicht op de weegschaal. De weegschaal vertelt dus niet het '
                      f'hele verhaal.</p>'
                      f'<p class="acts">{btn("Volg @mitchellmakk", IG_URL, "btn-ink", "instagram-logo", ext=True)}</p>'
                      f'</div>{tile}</div>')
            + cta_band("Zelf ervaren <em>hoe dit werkt?</em>",
                       "Stuur me een bericht via WhatsApp. We bespreken je doel en kijken of coaching bij je past.",
                       btn("Kennismaken via WhatsApp", WA, "btn-gold", "whatsapp-logo", ext=True)
                       + btn("Bekijk de coaching", "coaching.html", "btn-line", "arrow-right"),
                       eyebrow="Volgende stap", cls="sec sec-sand"))


# ---------------------------------------------------------------- video's

def videos_page(vids, igs):
    cards = "".join(video_card(v, vertical=True) for v in vids)
    tiles = "".join(ig_tile(p) for p in igs)
    shorts = sum(1 for v in vids if v["short"])
    telling = f"{len(vids)} video's" + (f", waarvan {shorts} short" + ("s" if shorts > 1 else "") if shorts else "")
    return (phead("Video's", "Meekijken <em>in de praktijk.</em>",
                  "Trainingen, voeding en de weg naar mijn eerste wedstrijd. Nieuwe video's komen hier vanzelf bij.",
                  "backstage-coach", "Mitchell Mak backstage met zijn coach", meta=telling)
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">YouTube</p>'
                      f'<h2 class="h2">Alles van <em>het kanaal.</em></h2></div>'
                      f'<div class="sec-h-r"><p class="sub">Deze lijst komt rechtstreeks uit mijn YouTube-kanaal en '
                      f'ververst zichzelf. Klik op een video om hem hier af te spelen.</p>'
                      f'{btn("Abonneer op YouTube", YT_URL, "btn-line", "youtube-logo", ext=True)}</div></div>'
                      f'<div class="mason mason-v">{cards}</div>')
            + section(f'<div class="sec-h split" data-rv><div><p class="eyebrow">Instagram</p>'
                      f'<h2 class="h2">Kijk mee <em>in de week.</em></h2></div>'
                      f'<div class="sec-h-r"><p class="sub">Een selectie van mijn posts. Elke tegel opent de post op '
                      f'Instagram.</p>'
                      f'{btn("Volg @mitchellmakk", IG_URL, "btn-line", "instagram-logo", ext=True)}</div></div>'
                      f'<div class="ig-row ig-row-4">{tiles}</div>', "sec sec-sand")
            + cta_band("Liever een plan <em>dan losse tips?</em>",
                       "In de coaching maken we een trainingsschema en een voedingsplan die bij jouw week passen.",
                       btn("Bekijk de coaching", "coaching.html", "btn-gold", "arrow-right")
                       + btn("Kennismaken", "kennismaken.html", "btn-line", "arrow-up-right"),
                       eyebrow="Volgende stap"))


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
<div class="calc-out" data-rv><div class="res" data-dark>
<p class="eyebrow">Jouw richtlijn</p>
<div class="res-n"><b data-out="kcal">...</b><span>kcal per dag</span></div>
<div class="res-n res-n2"><b data-out="eiwit">...</b><span>gram eiwit per dag</span></div>
<ul class="res-rows">
<li><span>Ruststofwisseling</span><b data-out="bmr">...</b></li>
<li><span>Onderhoudsniveau</span><b data-out="onderhoud">...</b></li>
<li><span>Jouw doel</span><b data-out="doel">...</b></li>
</ul>
<p class="res-note" data-out="melding">Richtlijn, geen medisch advies.</p>
{btn("Bespreek dit in een kennismaking", "kennismaken.html", "btn-gold", "arrow-up-right")}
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
                      f'<ul class="gets">{rijen}</ul>', "sec sec-sand")
            + cta_band("Wat betekent dit <em>voor jou?</em>",
                       "Een getal is een startpunt, geen plan. In de coaching bouwen we er een voedingsplan omheen "
                       "dat past bij wat je graag eet en bij je drukke dagen.",
                       btn("Kennismaken via WhatsApp", WA, "btn-gold", "whatsapp-logo", ext=True)
                       + btn("Bekijk de coaching", "coaching.html", "btn-line", "arrow-right"),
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
                      f'</div><div class="cards3">{cards}</div>', "sec sec-sand")
            + section(f'<div class="sec-h" data-rv><p class="eyebrow">Contact</p>'
                      f'<h2 class="h2">Waar je me <em>bereikt.</em></h2>'
                      f'<p class="sub">Personal training in Den Haag kan op aanvraag. Stel die vraag gerust via '
                      f'hetzelfde kanaal.</p></div><div class="chans">{kanalen}</div>')
            + section(faq_block(FAQ, title="Nog even <em>dit.</em>", aside=False), "sec sec-sand"))


# ---------------------------------------------------------------- privacy

PRIVACY_BIJGEWERKT = "december 2026"


def privacy_blokken():
    """Korte verklaring voor een eenmanszaak. Calendly staat er alleen in als die ook echt gebruikt wordt."""
    diensten = [
        "<b>Everfit.</b> De coachingsapp waarin je trainingsschema, je voedingsafspraken, je voortgang en je "
        "check-ins staan. Werk je met mij samen, dan staan die gegevens daar.",
        "<b>WhatsApp.</b> Stuur je me een bericht via WhatsApp, dan loopt dat gesprek via WhatsApp (Meta).",
        "<b>YouTube.</b> Video's op deze site laden pas als je erop klikt, en dan via youtube-nocookie.com. Klik je "
        "niet, dan wordt er geen contact met YouTube gemaakt.",
        "<b>GitHub Pages.</b> Deze website wordt gehost op GitHub Pages. Bij het opvragen van een pagina verwerkt "
        "die hostingpartij technische gegevens, zoals je IP-adres.",
    ]
    if CAL:
        diensten.insert(2, "<b>Calendly.</b> Plan je een kennismaking in de agenda op deze site, dan verwerkt "
                           "Calendly de gegevens die je daarbij invult.")
    return [
        ("Wie verwerkt je gegevens", [
            "MMAK Coaching (Mitchell Mak) is verantwoordelijk voor de verwerking van persoonsgegevens die via deze "
            "website en via de coaching binnenkomen.",
            f"Je bereikt me via WhatsApp of telefoon op {TEL_TXT}, of via Instagram.",
        ]),
        ("Welke gegevens ik verwerk", [
            "Neem je contact op, dan gaat het om je naam, je telefoonnummer of je Instagram-account en de inhoud "
            "van je bericht.",
            "Ga je met me coachen, dan komen daar de gegevens bij die ik nodig heb om je plan te maken en bij te "
            "sturen: bijvoorbeeld je leeftijd, lengte, gewicht, je doel, je ervaring met trainen, de dagen waarop "
            "je kunt trainen en wat je graag eet. Daarnaast de voortgang die je bijhoudt en wat we in de check-ins "
            "bespreken.",
            "Voor mijn administratie verwerk ik de gegevens die ik daarvoor nodig heb.",
        ]),
        ("Waarom ik ze verwerk", [
            "Om je vraag te beantwoorden en te kijken of coaching bij je past, om je trainings- en voedingsplan te "
            "maken en bij te sturen, en om mijn administratie te voeren.",
        ]),
        ("Waar je gegevens terechtkomen", [
            "Ik gebruik een paar diensten van anderen. Die verwerken alleen wat nodig is voor hun deel:",
            ("ul", diensten),
            "Verder verkoop ik je gegevens niet en deel ik ze niet met anderen, behalve als ik daar wettelijk toe "
            "verplicht ben.",
        ]),
        ("Cookies en meten", [
            "Deze site gebruikt geen trackingcookies en geen bezoekersstatistieken. De lettertypen staan op de "
            "server van de site zelf.",
            "De calculator rekent in je eigen browser. Wat je daar invult, wordt niet verstuurd en niet opgeslagen.",
            "De Instagram-tegels zijn gewone links naar Instagram. Er laadt geen Instagram-script mee.",
        ]),
        ("Hoe lang ik ze bewaar", [
            "Niet langer dan nodig. Berichten van mensen die uiteindelijk geen klant worden, bewaar ik niet langer "
            "dan nodig om de vraag af te handelen. Voor gegevens die bij mijn administratie horen, geldt de "
            "wettelijke bewaartermijn.",
        ]),
        ("Je rechten", [
            "Je mag me altijd vragen welke gegevens ik van je heb, ze laten corrigeren of laten verwijderen. Ook "
            "kun je bezwaar maken tegen de verwerking of vragen om je gegevens over te dragen.",
            f"Stuur daarvoor een bericht via WhatsApp of bel {TEL_TXT}. Ben je het ergens niet mee eens, dan kun je "
            "een klacht indienen bij de Autoriteit Persoonsgegevens.",
        ]),
        ("Wijzigingen", [
            f"Deze verklaring is voor het laatst bijgewerkt in {PRIVACY_BIJGEWERKT}. Verandert er iets aan de manier "
            "waarop ik met gegevens omga, dan pas ik deze tekst aan.",
        ]),
    ]


def privacy_page():
    out = []
    for kop, delen in privacy_blokken():
        out.append(f"<h2>{kop}</h2>")
        for d in delen:
            if isinstance(d, tuple):
                out.append("<ul>" + "".join(f"<li>{i}</li>" for i in d[1]) + "</ul>")
            else:
                out.append(f"<p>{d}</p>")
    return (phead("Privacy", "Privacy<em>verklaring.</em>", "Hoe ik omga met je gegevens.",
                  "site-mitchell-portret", "Portret van Mitchell Mak",
                  meta=f"Bijgewerkt in {PRIVACY_BIJGEWERKT}")
            + section(f'<div class="legal" data-rv>{"".join(out)}</div>'))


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
        **{f"blog/{p['slug']}": (f"{p['title']} | {SITE}", p["lead"], article(p)) for p in POSTS},
    }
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
