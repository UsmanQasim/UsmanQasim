import os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import live  # noqa: E402

SAVED = live.saved_state()


def get(**query):
    return live.respond({k: str(v) for k, v in query.items()}, state=SAVED)


class Respond(unittest.TestCase):
    def test_every_live_card_renders_in_both_themes_and_sizes(self):
        for card in live.CARDS:
            for theme in ("light", "dark"):
                for phone in ("0", "1"):
                    with self.subTest(card=card, theme=theme, phone=phone):
                        extra = {"id": "querystorm"} if card == "project" else {}
                        status, headers, body = get(card=card, theme=theme, phone=phone, **extra)
                        self.assertEqual(status, 200)
                        self.assertEqual(headers["Content-Type"], "image/svg+xml; charset=utf-8")
                        self.assertTrue(body.startswith("<svg"))

    def test_theme_and_size_change_the_drawing(self):
        strip = lambda svg: re.sub(r"base64,[^)]*", "", svg)
        light, dark, phone = (strip(get(card="github", **q)[2]) for q in ({}, {"theme": "dark"}, {"phone": 1}))
        self.assertNotEqual(light, dark)
        self.assertNotEqual(light, phone)

    def test_cards_are_cached_for_half_an_hour_at_most(self):
        _, headers, _ = get(card="github", theme="dark")
        self.assertIn("max-age=1800", headers["Cache-Control"])
        self.assertIn("s-maxage=1800", headers["Cache-Control"])

    def test_project_card_by_id(self):
        status, _, body = get(card="project", id="querystorm", theme="light")
        self.assertEqual(status, 200)
        self.assertIn("Querystorm", body)

    def test_unknown_project_is_404(self):
        self.assertEqual(get(card="project", id="nope")[0], 404)

    def test_unknown_card_is_400(self):
        self.assertEqual(get(card="hero")[0], 400)

    def test_bad_theme_is_400(self):
        self.assertEqual(get(card="github", theme="blue")[0], 400)

    def test_defaults_to_light_desktop(self):
        # fontTools stamps a time into each embedded font, so compare the drawing without the font bytes
        strip = lambda svg: re.sub(r"base64,[^)]*", "", svg)
        self.assertEqual(strip(get(card="github")[2]), strip(get(card="github", theme="light", phone=0)[2]))

    def test_stats_card_shows_the_live_numbers(self):
        state = dict(SAVED, contrib=dict(SAVED["contrib"], last_year=98765))
        body = live.respond({"card": "github"}, state=state)[2]
        self.assertIn("98,765", body)

    def test_stats_card_says_live_when_the_data_is_live(self):
        body = live.respond({"card": "github"}, state=dict(SAVED, live=True))[2]
        self.assertIn(">live · ", body)
        self.assertNotIn("redrawn daily", body)

    def test_stats_card_keeps_daily_note_for_saved_data(self):
        self.assertIn("redrawn daily", live.respond({"card": "github"}, state=SAVED)[2])


if __name__ == "__main__":
    unittest.main()
