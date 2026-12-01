import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import live  # noqa: E402


class FakeCollect:
    def __init__(self, fail=False):
        self.calls, self.fail = 0, fail

    def __call__(self, profile, today, state):
        self.calls += 1
        if self.fail:
            raise RuntimeError("github down")
        fresh = dict(state)
        fresh["marker"] = self.calls
        return fresh, []


class LoadState(unittest.TestCase):
    def setUp(self):
        live.reset_cache()

    def test_fetches_fresh_data_on_first_call(self):
        c = FakeCollect()
        s = live.load_state(now=1000, collect=c)
        self.assertEqual(c.calls, 1)
        self.assertEqual(s["marker"], 1)

    def test_reuses_data_within_ttl(self):
        c = FakeCollect()
        live.load_state(now=1000, collect=c)
        live.load_state(now=1000 + live.TTL - 1, collect=c)
        self.assertEqual(c.calls, 1)

    def test_refetches_after_ttl(self):
        c = FakeCollect()
        live.load_state(now=1000, collect=c)
        s = live.load_state(now=1000 + live.TTL, collect=c)
        self.assertEqual(c.calls, 2)
        self.assertEqual(s["marker"], 2)

    def test_falls_back_to_saved_state_when_fetch_fails(self):
        s = live.load_state(now=1000, collect=FakeCollect(fail=True))
        self.assertIn("contrib", s)
        self.assertEqual(s["contrib"], live.saved_state()["contrib"])

    def test_marks_fresh_data_as_live(self):
        self.assertTrue(live.load_state(now=1000, collect=FakeCollect()).get("live"))

    def test_saved_fallback_is_not_marked_live(self):
        self.assertFalse(live.load_state(now=1000, collect=FakeCollect(fail=True)).get("live"))

    def test_partial_failure_is_not_marked_live(self):
        s = live.load_state(now=1000, collect=lambda P, today, state: (dict(state), ["contributions: down"]))
        self.assertFalse(s.get("live"))

    def test_passes_saved_year_cache_so_past_years_are_not_refetched(self):
        seen = {}

        def collect(profile, today, state):
            seen.update(state)
            return state, []

        live.load_state(now=1000, collect=collect)
        self.assertIn("years_cache", seen)


if __name__ == "__main__":
    unittest.main()
