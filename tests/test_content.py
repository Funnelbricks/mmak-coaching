"""Inhoudelijke regels: boekingsvak, reviews letterlijk, Instagram-selectie, JSON-LD, bouwcontrole."""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

# De drie Google-reviews, letterlijk. Deze strings staan los van build.py zodat een
# wijziging in de tekst hier opvalt (EU Omnibus: nooit herschrijven of aanvullen).
JOAS = ("Ik heb ongeveer 3 maanden coaching gevolgd bij Mitchell. In deze 3 maanden ben ik mega vooruit gegaan en "
        "serieuze progressie geboekt. Mitchell is een superfijne gozer, geeft goede coaching en heeft kennis van wat "
        "hij doet. Hij pusht je verder, checkt in en zit er bovenop. Hij is altijd bereikbaar, en staat altijd voor "
        "je klaar. Ik begon met als doel om droger te worden, vet eraf en spier erbij. Mitchell heeft hierbij "
        "ontzettend goed geholpen en het resultaat mag er zijn. Hij heeft me bewuster gemaakt qua voeding en waar je "
        "allemaal op moet letten. Samengevat een betrouwbare en fijne coach die je zeker verder helpt! Mitch, "
        "bedankt maatje!")
SYLVIA = ("Ik heb een begeleidingstraject bij Mitchel gevolgd, waarbij ik inzicht heb gekregen in voeding en de "
          "combinatie met sporten. Ik ben bewuster gaan eten en heb geleerd hoe voeding mijn trainingen kan "
          "ondersteunen. Dankzij zijn persoonlijke begeleiding en praktische tips kan ik nu betere keuzes maken en "
          "meer uit mijn trainingen halen. Zeker een aanrader!")
BEPPIE = ("Mitchell heb mijn weer laten zien dat ik ondanks mijn medicijnen toch kan afvallen. Hij geeft een goede "
          "begeleiding")


class Reviews(unittest.TestCase):
    def setUp(self):
        build.prepare()

    def test_precies_drie(self):
        self.assertEqual(len(build.REVIEWS), 3)

    def test_letterlijk(self):
        teksten = {n: t for n, _, t in build.REVIEWS}
        self.assertEqual(teksten["Joas"], JOAS)
        self.assertEqual(teksten["Sylvia Weyling"], SYLVIA)
        self.assertEqual(teksten["Beppie Jansen"], BEPPIE)

    def test_scores(self):
        self.assertEqual([s for _, s, _ in build.REVIEWS], [5, 4, 5])

    def test_kaart_toont_tekst_en_bron(self):
        for naam, score, tekst in build.REVIEWS:
            kaart = build.review_card(naam, score, tekst)
            self.assertIn(tekst, kaart)
            self.assertIn(naam, kaart)
            self.assertIn('aria-label="Google-review"', kaart)
            self.assertEqual(kaart.count('class="gs on"'), score)
            self.assertEqual(kaart.count('class="gs off"'), 5 - score)

    def test_badge_noemt_bron(self):
        badge = build.google_badge()
        self.assertIn("4,7", badge)
        self.assertIn("uit 3 reviews", badge)


class Boeking(unittest.TestCase):
    """Regel 1: zonder Calendly-link een nette WhatsApp-kaart, nooit een kapotte iframe."""

    def setUp(self):
        build.prepare()
        self.cal = build.CAL

    def tearDown(self):
        build.CAL = self.cal

    def test_leeg_toont_whatsapp(self):
        build.CAL = ""
        box = build.booking_box()
        self.assertIn(build.WA, box)
        self.assertIn("Plan je kennismaking via WhatsApp", box)
        self.assertNotIn("calendly", box.lower())
        self.assertNotIn("<iframe", box)
        self.assertNotIn("in te vullen", box)

    def test_gezet_toont_calendly(self):
        build.CAL = "https://calendly.com/mmakcoaching/kennismaken"
        box = build.booking_box()
        self.assertIn("calendly-inline-widget", box)
        self.assertIn("https://assets.calendly.com/assets/external/widget.js", box)
        self.assertNotIn(build.WA, box)

    def test_alleen_op_kennismaken(self):
        build.CAL = "https://calendly.com/mmakcoaching/kennismaken"
        P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())
        for slug, (_, _, body) in P.items():
            if slug != "kennismaken":
                self.assertNotIn("assets.calendly.com", body, slug)
        self.assertIn("assets.calendly.com", P["kennismaken"][2])


class Instagram(unittest.TestCase):
    def test_selectie_compleet(self):
        posts = build.instagram_posts()
        self.assertEqual(len(posts), 8)
        for p in posts:
            self.assertTrue(p["url"].startswith("https://www.instagram.com/"))
            self.assertTrue((ROOT / p["img"]).exists(), p["img"])
            self.assertTrue(p["alt"])

    def test_tegel_opent_de_post(self):
        build.prepare()
        tegel = build.ig_tile(build.instagram_posts()[0])
        self.assertIn('target="_blank"', tegel)
        self.assertIn('rel="noopener"', tegel)
        self.assertNotIn("instagram.com/embed", tegel)


class JsonLd(unittest.TestCase):
    def setUp(self):
        build.prepare()
        self.P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())

    def types(self, slug):
        html = build.render(slug, *self.P[slug], self.P)
        blok = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(blok, slug)
        graaf = json.loads(blok[1].replace("<\\/", "</"))["@graph"]
        return {n["@type"]: n for n in graaf}

    def test_elke_pagina_heeft_geldige_json(self):
        for slug in self.P:
            t = self.types(slug)
            self.assertIn("ProfessionalService", t, slug)
            self.assertIn("Person", t, slug)

    def test_waardering_alleen_waar_de_reviews_staan(self):
        for slug in self.P:
            heeft = "aggregateRating" in self.types(slug)["ProfessionalService"]
            self.assertEqual(heeft, slug in ("index", "resultaten"), slug)

    def test_reviews_letterlijk_in_de_markup(self):
        html = build.render("resultaten", *self.P["resultaten"], self.P)
        graaf = json.loads(re.search(r'ld\+json">(.*?)</script>', html, re.S)[1].replace("<\\/", "</"))["@graph"]
        teksten = [n["reviewBody"] for n in graaf if n["@type"] == "Review"]
        self.assertEqual(teksten, [t for _, _, t in build.REVIEWS])

    def test_artikel_is_blogposting(self):
        t = self.types("blog/wat-een-check-in-je-oplevert")
        self.assertEqual(t["BlogPosting"]["datePublished"], "2026-12-08")
        self.assertTrue(t["BlogPosting"]["image"].startswith(build.BASE))

    def test_faq_alleen_op_coaching(self):
        self.assertIn("FAQPage", self.types("coaching"))
        self.assertNotIn("FAQPage", self.types("kennismaken"))


class Cookies(unittest.TestCase):
    """Deel A: banner op elke pagina, weigeren even makkelijk als accepteren, video's achter toestemming."""

    def setUp(self):
        build.prepare()
        self.P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())

    def test_banner_en_instellingen_op_elke_pagina(self):
        for slug in self.P:
            html = build.render(slug, *self.P[slug], self.P)
            self.assertIn('<aside class="cc"', html, slug)
            self.assertIn('id="cc-dlg"', html, slug)
            for label in ("Alles accepteren", "Alleen noodzakelijk", "Instellingen"):
                self.assertIn(f">{label}</button>", html, f"{slug}: {label}")
            self.assertIn('data-cc="open">Cookie-instellingen</button>', html, slug)

    def test_accepteren_en_weigeren_zelfde_gewicht(self):
        banner = build.consent_html().split('<div class="cc-acts">')[1].split("</div>")[0]
        klassen = re.findall(r'<button class="([^"]+)" type="button" data-cc="(all|need)"', banner)
        self.assertEqual(len(klassen), 2)
        self.assertEqual(klassen[0][0], klassen[1][0])

    def test_drie_categorieen_met_label(self):
        box = build.consent_html()
        for cat, label in [("noodzakelijk", "Noodzakelijk"), ("media", "Externe media"), ("marketing", "Marketing")]:
            self.assertIn(f'data-cat="{cat}"', box)
            self.assertIn(f"<b>{label}</b>", box)
        self.assertIn('data-cat="noodzakelijk" checked disabled', box)
        self.assertNotIn('data-cat="media" checked', box)
        self.assertNotIn('data-cat="marketing" checked', box)

    def test_geen_youtube_iframe_zonder_klik(self):
        for slug in self.P:
            html = build.render(slug, *self.P[slug], self.P)
            self.assertNotIn("youtube-nocookie.com/embed", html, slug)
            self.assertNotIn("<iframe", html, slug)

    def test_js_bewaart_de_keuze_en_vraagt_opnieuw(self):
        js = (ROOT / "js" / "site.js").read_text(encoding="utf-8")
        self.assertIn("'mmak_consent'", js)
        self.assertIn("365 * 864e5", js)  # 12 maanden
        self.assertIn("window.mmakConsent", js)
        self.assertIn("'mmak:consent'", js)
        self.assertIn("youtube-nocookie.com/embed", js)


class Mail(unittest.TestCase):
    """Deel B: elk formulier post naar FormSubmit en vraagt om toestemming, met honeypot."""

    def setUp(self):
        build.prepare()
        self.P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())

    def formulieren(self, html):
        return re.findall(r"<form class=\"mform\".*?</form>", html, re.S)

    def test_adres_en_eindpunt(self):
        self.assertEqual(build.MAIL, "mitchellmakzakelijk@gmail.com")
        self.assertEqual(build.FORM, "https://formsubmit.co/ajax/mitchellmakzakelijk@gmail.com")

    def test_elk_formulier_is_compleet(self):
        totaal = 0
        for slug in self.P:
            html = build.render(slug, *self.P[slug], self.P)
            for f in self.formulieren(html):
                totaal += 1
                self.assertIn(f'data-mail="{build.FORM}"', f, slug)
                self.assertRegex(f, r'data-bron="[a-z0-9-]+"')
                self.assertIn(f'data-subject="{build.FORM_SUBJECT}"', f, slug)
                self.assertIn('<input type="checkbox" name="akkoord" required>', f, slug)
                self.assertIn("Afmelden kan altijd", f, slug)
                self.assertIn('href="privacy.html"', f.replace("../", ""), slug)
                self.assertIn('name="_honey"', f, slug)
                self.assertIn('class="mform-hp"', f, slug)
                self.assertIn('type="email" name="email"', f, slug)
                self.assertIn('name="naam"', f, slug)
                self.assertIn("Top, je staat erop!", f, slug)
                self.assertIn(build.WA, f, slug)  # terugvalpad als het versturen mislukt
        self.assertGreater(totaal, 0)

    def test_plaatsingen_met_eigen_bron(self):
        bronnen = {}
        for slug in self.P:
            html = build.render(slug, *self.P[slug], self.P)
            bronnen[slug] = re.findall(r'data-bron="([^"]+)"', html)
        self.assertIn("home", bronnen["index"])
        self.assertIn("calculator", bronnen["calculator"])
        self.assertIn("blog-je-eerste-weken-in-de-gym", bronnen["blog/je-eerste-weken-in-de-gym"])
        for slug, lijst in bronnen.items():
            if slug not in build.GEEN_POPUP:
                self.assertIn("popup", lijst, slug)
            self.assertEqual(len(lijst), len(set(lijst)), f"{slug}: dubbele bron")

    def test_geen_popup_op_contact_en_juridisch(self):
        for slug in build.GEEN_POPUP:
            if slug not in self.P:
                continue
            html = build.render(slug, *self.P[slug], self.P)
            self.assertNotIn('id="pop"', html, slug)
            self.assertNotIn("js/popup.js", html, slug)

    def test_popuptekst_belooft_niets(self):
        html = build.render("index", *self.P["index"], self.P)
        for woord in ["e-book", "ebook", "gratis schema", "cadeau", "korting"]:
            self.assertNotIn(woord, html.lower(), woord)

    def test_js_verstuurt_de_afgesproken_velden(self):
        js = (ROOT / "js" / "site.js").read_text(encoding="utf-8")
        for stuk in ["_template: 'table'", "_captcha: 'false'", "_honey: ''", "Accept: 'application/json'",
                     "data-mail", "bron:"]:
            self.assertIn(stuk, js, stuk)
        self.assertNotIn("formsubmit.co", js)  # het adres komt uit de markup, niet uit de js


class Juridisch(unittest.TestCase):
    """Deel C: vier volledige documenten, zijnavigatie, datum en geen plaatshouders."""

    def setUp(self):
        build.prepare()
        self.P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())
        self.kvk = build.KVK

    def tearDown(self):
        build.KVK = self.kvk

    def html(self, slug):
        return build.render(slug, *self.P[slug], self.P)

    def test_alle_vier_bestaan(self):
        for slug in build.LEGAL:
            self.assertIn(slug, self.P, slug)

    def test_datum_en_zijnavigatie(self):
        for slug in build.LEGAL:
            html = self.html(slug)
            self.assertIn("Laatst bijgewerkt: 14 december 2026", html, slug)
            self.assertIn('class="legal-nav" aria-label="Op deze pagina"', html, slug)
            koppen = re.findall(r'<h2 id="([a-z0-9-]+)">([^<]+)</h2>', html)
            links = re.findall(r'<li><a href="#([a-z0-9-]+)">([^<]+)</a></li>', html)
            self.assertGreaterEqual(len(koppen), 8, slug)
            self.assertEqual(links, koppen, slug)

    def test_voettekst_verwijst_naar_alles(self):
        for slug in self.P:
            html = self.html(slug)
            for ref in ["privacy.html", "cookies.html", "algemene-voorwaarden.html", "disclaimer.html"]:
                self.assertIn(f'href="{"../" if "/" in slug else ""}{ref}"', html, f"{slug}: {ref}")
            self.assertIn('data-cc="open">Cookie-instellingen</button>', html, slug)

    def test_geen_kvk_zolang_het_nummer_leeg_is(self):
        self.assertEqual(build.KVK, "")
        for slug in self.P:
            self.assertNotIn("KvK", self.html(slug), slug)
            self.assertNotIn("Kamer van Koophandel", self.html(slug), slug)

    def test_kvk_verschijnt_zodra_het_gezet_is(self):
        build.KVK = "12345678"
        P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())
        for slug in ("privacy", "algemene-voorwaarden"):
            self.assertIn("12345678", build.render(slug, *P[slug], P), slug)
        self.assertIn("KvK 12345678", build.render("index", *P["index"], P))

    def test_geen_plaatshouders_of_adres(self):
        for slug in build.LEGAL:
            tekst = self.html(slug).lower()
            for woord in ["nog in te vullen", "lorem", "xxx", "[naam]", "straat", "postcode", "vul hier"]:
                self.assertNotIn(woord, tekst, f"{slug}: {woord}")

    def test_privacy_dekt_de_verplichte_onderdelen(self):
        html = self.html("privacy")
        for stuk in ["Everfit", "FormSubmit", "WhatsApp", "YouTube", "GitHub Pages", "bijzondere persoonsgegevens",
                     "uitdrukkelijke toestemming", "voortgangsfoto", "Data Privacy Framework",
                     "modelcontractbepalingen", "Autoriteit Persoonsgegevens", "Afmelden kan altijd",
                     "overdragen", "bezwaar", "intrekken", build.MAIL]:
            self.assertIn(stuk, html, stuk)
        self.assertEqual("Calendly" in html, bool(build.CAL))

    def test_cookies_noemt_precies_wat_er_opgeslagen_wordt(self):
        html = self.html("cookies")
        for stuk in ["mmak_consent", "mmak_popup", "youtube-nocookie.com", "Noodzakelijk", "Externe media",
                     "Marketing", "twaalf maanden", "dertig dagen"]:
            self.assertIn(stuk, html, stuk)
        self.assertIn('data-cc="open">Cookie-instellingen openen</button>', html)
        self.assertNotIn("analytics</b>", html)

    def test_voorwaarden_dekken_de_verplichte_onderdelen(self):
        html = self.html("algemene-voorwaarden")
        for stuk in ["Definities", "Toepasselijkheid", "inspanningsverplichting", "veertien dagen",
                     "herroep", "vierentwintig uur", "Overmacht", "Intellectueel eigendom",
                     "Nederlands recht", "arts"]:
            self.assertIn(stuk, html, stuk)

    def test_disclaimer_dekt_de_verplichte_onderdelen(self):
        html = self.html("disclaimer")
        for stuk in ["geen medisch advies", "Mifflin-St Jeor", "Resultaten verschillen per persoon",
                     "Google-reviews", "Links naar andere websites", "Intellectueel eigendom"]:
            self.assertIn(stuk, html, stuk)

    def test_contactblokken_wijzen_naar_de_privacyverklaring(self):
        noot = "Door contact op te nemen ga je akkoord met de"
        self.assertIn(noot, build.booking_box())
        for slug in self.P:
            self.assertIn(noot, self.html(slug), slug)


class Opmaak(unittest.TestCase):
    """Deel D: een afsluitende donkere CTA per pagina, en shorts buiten het 16:9-raster."""

    def setUp(self):
        build.prepare()
        self.vids = build.youtube_videos(offline=True)
        self.P = build.pages(self.vids, build.instagram_posts())

    def test_maar_een_donkere_afsluiter(self):
        for slug in self.P:
            html = build.render(slug, *self.P[slug], self.P)
            self.assertNotIn('<div class="band" data-dark', html, slug)  # paginaband is licht
            self.assertEqual(html.count('class="wrap foot-cta"'), 1, slug)

    def test_coaching_eindigt_zonder_eigen_band(self):
        self.assertNotIn('class="band', self.P["coaching"][2])

    def test_shorts_in_een_eigen_rij(self):
        body = self.P["videos"][2]
        lang = [v for v in self.vids if not v["short"]]
        kort = [v for v in self.vids if v["short"]]
        raster = body.split('<div class="vids">')[1].split("<section")[0]
        self.assertNotIn("yt-v", raster)
        self.assertEqual(raster.count('<div class="yt">'), len(lang))
        self.assertEqual(body.count('<div class="yt yt-v">'), len(kort))
        if kort:
            self.assertIn('<p class="eyebrow">Shorts</p>', body)
            rij = body.split('<p class="eyebrow">Shorts</p>')[1]
            self.assertIn('<div class="row"', rij)
            self.assertEqual(rij.count("yt-v"), len(kort))

    def test_home_houdt_de_rij_met_laatste_videos(self):
        body = self.P["index"][2]
        self.assertIn('<div class="row"', body)
        self.assertNotIn("yt-v", body)  # op home geen staande tegels


class Bouw(unittest.TestCase):
    def setUp(self):
        build.prepare()
        self.P = build.pages(build.youtube_videos(offline=True), build.instagram_posts())

    def test_alle_paginas_doorstaan_de_controle(self):
        for slug, (titel, desc, body) in self.P.items():
            html = build.render(slug, titel, desc, body, self.P)
            build.check(slug, html, (ROOT / f"{slug}.html").parent, self.P)

    def test_noindex_zolang_niet_live(self):
        if not build.LIVE:
            html = build.render("index", *self.P["index"], self.P)
            self.assertIn('<meta name="robots" content="noindex">', html)

    def test_geen_prijzen_of_beloftes(self):
        verboden = ["€", "per maand", "garantie", "vrijblijvend", "binnen 24 uur"]
        for slug, (titel, desc, body) in self.P.items():
            for woord in verboden:
                self.assertNotIn(woord, body.lower() if woord.islower() else body, f"{slug}: {woord}")


if __name__ == "__main__":
    unittest.main()
