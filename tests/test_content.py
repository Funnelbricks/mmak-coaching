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
            self.assertIn("Google-review", kaart)
            self.assertEqual(kaart.count("ph-star-fill"), score)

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
