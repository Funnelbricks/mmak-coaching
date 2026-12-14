"""YouTube-feed parser op het voorbeeldbestand in docs/brief/yt-sample.xml."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

SAMPLE = (ROOT / "docs" / "brief" / "yt-sample.xml").read_bytes()


class FeedParser(unittest.TestCase):
    def setUp(self):
        self.items = build.parse_feed(SAMPLE)

    def test_genoeg_items(self):
        self.assertGreaterEqual(len(self.items), 10)

    def test_velden(self):
        for v in self.items:
            self.assertEqual(len(v["id"]), 11, v)
            self.assertTrue(v["title"])
            self.assertTrue(v["link"].startswith("https://www.youtube.com/"))
            self.assertRegex(v["published"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertTrue(v["date"])

    def test_shorts_herkend(self):
        shorts = [v for v in self.items if v["short"]]
        self.assertTrue(shorts, "geen short herkend in de voorbeeldfeed")
        self.assertIn("SjMC0zRRSQg", [v["id"] for v in shorts])
        lang = [v for v in self.items if not v["short"]]
        self.assertGreaterEqual(len(lang), 10)

    def test_nieuwste_eerst(self):
        d = [v["published"] for v in self.items]
        self.assertEqual(d, sorted(d, reverse=True))

    def test_geen_lange_streepjes(self):
        for v in self.items:
            self.assertNotRegex(v["title"], "[—–]")

    def test_nederlandse_datum(self):
        self.assertEqual(build.nl_date("2026-12-13"), "13 dec 2026")
        self.assertEqual(build.nl_date("2026-03-01T10:00:00+00:00"), "1 mrt 2026")


class Cache(unittest.TestCase):
    def test_cache_bestaat_en_klopt(self):
        """De cache wordt meegecommit zodat de build ook zonder net werkt."""
        self.assertTrue(build.YT_CACHE.exists(), "data/youtube.json ontbreekt")
        items = json.loads(build.YT_CACHE.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(items), 10)
        for v in items:
            self.assertEqual(set(v) & {"id", "title", "link", "published", "date", "short"},
                             {"id", "title", "link", "published", "date", "short"})

    def test_offline_valt_terug_op_cache(self):
        items = build.youtube_videos(offline=True)
        self.assertGreaterEqual(len(items), 10)


class VideoKaart(unittest.TestCase):
    def setUp(self):
        build.prepare()

    def test_facade_zonder_iframe(self):
        v = build.parse_feed(SAMPLE)[0]
        html = build.video_card(v)
        self.assertIn(f'data-yt="{v["id"]}"', html)
        self.assertIn(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", html)
        self.assertNotIn("<iframe", html)

    def test_short_badge(self):
        short = next(v for v in build.parse_feed(SAMPLE) if v["short"])
        self.assertIn("yt-badge", build.video_card(short))


if __name__ == "__main__":
    unittest.main()
