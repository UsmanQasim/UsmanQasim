import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build  # noqa: E402

P = json.load(open(os.path.join(ROOT, "profile.json"), encoding="utf8"))
S = json.load(open(os.path.join(ROOT, "scripts", "state.json"), encoding="utf8"))
LIVE = "https://cards.example.app"


class Readme(unittest.TestCase):
    def test_live_cards_point_at_the_endpoint(self):
        r = build.readme(P, S, LIVE)
        for card in ("github", "heatmap", "weekly", "whoami"):
            with self.subTest(card=card):
                self.assertIn(f'srcset="{LIVE}/api/card?card={card}&amp;theme=dark&amp;phone=1"', r)
                self.assertIn(f'src="{LIVE}/api/card?card={card}&amp;theme=light"', r)
                self.assertNotIn(f"assets/{card}-", r)

    def test_project_cards_are_live_by_id(self):
        r = build.readme(P, S, LIVE)
        self.assertIn(f'{LIVE}/api/card?card=project&amp;id=querystorm&amp;theme=dark"', r)
        self.assertNotIn("assets/project-", r)

    def test_content_cards_stay_as_files(self):
        r = build.readme(P, S, LIVE)
        for card in ("hero", "impact", "clients", "stack", "career", "label-build"):
            with self.subTest(card=card):
                self.assertIn(f'src="assets/{card}-light.svg"', r)

    def test_live_alt_text_does_not_quote_numbers_that_go_stale(self):
        r = build.readme(P, S, LIVE)
        self.assertNotIn(f"{S['contrib']['last_year']} contributions", r)

    def test_without_live_url_everything_is_a_file(self):
        r = build.readme(P, S, "")
        self.assertIn('src="assets/github-light.svg"', r)
        self.assertNotIn("/api/card", r)


if __name__ == "__main__":
    unittest.main()
