"""Inhoudelijke regels: boekingsvak, reviews letterlijk, Instagram-selectie, bouwcontrole."""
import pathlib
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
