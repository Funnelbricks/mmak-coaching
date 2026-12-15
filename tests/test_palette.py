"""Palet (run 4): contrast van elke tokencombinatie en geen resten van het oude palet."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

CSS = (ROOT / "css" / "site.css").read_text(encoding="utf-8")
PAGINAS = sorted(ROOT.glob("*.html")) + sorted((ROOT / "blog").glob("*.html"))


class Contrast(unittest.TestCase):
    def test_bekende_waarden(self):
        """IJkpunten, zodat een verschuiving in de formule zelf ook opvalt."""
        self.assertAlmostEqual(build.contrast("#ffffff", "#0b090a"), 19.85, delta=0.1)
        self.assertAlmostEqual(build.contrast("#ffffff", "#e60023"), 4.78, delta=0.05)
        self.assertAlmostEqual(build.contrast("#0b090a", "#b3e1f2"), 14.15, delta=0.1)

    def test_elke_tokencombinatie_haalt_de_eis(self):
        for naam, voor, achter, alpha, eis in build.PALET_PAREN:
            with self.subTest(naam):
                self.assertGreaterEqual(round(build.contrast(voor, achter, alpha), 2), eis)

    def test_rode_tekst_blijft_groot(self):
        """Rood haalt 4.5 nergens: daarom alleen grote tekst, iconen en knoppen met witte tekst."""
        self.assertLess(build.contrast("#e60023", "#0b090a"), 4.5)
        self.assertLess(build.contrast("#e60023", "#b3e1f2"), 4.5)
        self.assertGreaterEqual(build.contrast("#e60023", "#b3e1f2"), 3.0)


class OudPalet(unittest.TestCase):
    def test_css_is_schoon(self):
        build.check_palet(CSS)

    def test_paginas_zijn_schoon(self):
        self.assertTrue(PAGINAS, "geen gebouwde pagina's gevonden")
        for pad in PAGINAS:
            tekst = pad.read_text(encoding="utf-8").lower()
            for kleur in build.OUD_PALET:
                with self.subTest(pagina=pad.name, kleur=kleur):
                    self.assertNotIn(kleur, tekst)

    def test_theme_color_is_raven_black(self):
        for pad in PAGINAS:
            with self.subTest(pagina=pad.name):
                self.assertIn('<meta name="theme-color" content="#0b090a">',
                              pad.read_text(encoding="utf-8"))

    def test_kleur_schema_blijft_only_light(self):
        self.assertIn("color-scheme:only light", CSS)
        for pad in PAGINAS:
            with self.subTest(pagina=pad.name):
                self.assertIn('<meta name="color-scheme" content="only light">',
                              pad.read_text(encoding="utf-8"))


class Tokens(unittest.TestCase):
    def test_alleen_de_drie_kleuren_als_hex(self):
        """Buiten de drie merkkleuren en wit/zwart staat er geen hex meer in de css."""
        import re
        gevonden = {m.lower() for m in re.findall(r"#[0-9a-fA-F]{3,8}\b", CSS)}
        self.assertEqual(gevonden - {"#0b090a", "#b3e1f2", "#e60023", "#c4001e", "#fff"}, set())


if __name__ == "__main__":
    unittest.main()
