import unittest
import build


class Showcase(unittest.TestCase):
    def test_everfit_tour(self):
        for page in (build.home(), build.coaching_page()):
            self.assertEqual(page.count('id="everfit"'), 1)
            self.assertEqual(page.count('name="ef-view"'), 4)
            self.assertIn('Voorbeeld', page)
        self.assertIn('coaching.html#voorbeeldweek', build.home())
        self.assertIn('id="voorbeeldweek"', build.coaching_page())

    def test_coaching_links_precede_story(self):
        page = build.home()
        self.assertIn('href="#jouw-coaching"', page[:2000])
        gallery = page.split('id="jouw-coaching"')[1].split('</section>')[0]
        for path in ('coaching', 'mijn-verhaal', 'resultaten', 'calculator', 'kennismaken'):
            self.assertIn(f'href="{path}.html"', gallery)
        self.assertLess(page.index('id="jouw-coaching"'), page.index('class="story"'))
