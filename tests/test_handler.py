import importlib.util, os, sys, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import live  # noqa: E402

spec = importlib.util.spec_from_file_location("card_api", os.path.join(ROOT, "api", "card.py"))
card_api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card_api)


class Handler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        saved = live.saved_state()
        cls._orig = live.load_state
        live.load_state = lambda *a, **k: saved          # no network in tests
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), card_api.handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        live.load_state = cls._orig

    def test_serves_svg_over_http(self):
        with urllib.request.urlopen(self.base + "/api/card?card=heatmap&theme=dark&phone=1") as r:
            self.assertEqual(r.status, 200)
            self.assertEqual(r.headers["Content-Type"], "image/svg+xml; charset=utf-8")
            self.assertIn("max-age=1800", r.headers["Cache-Control"])
            self.assertTrue(r.read().startswith(b"<svg"))

    def test_bad_request_status_passes_through(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(self.base + "/api/card?card=nope")
        self.assertEqual(e.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
