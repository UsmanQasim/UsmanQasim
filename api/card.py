# Vercel function: draws one profile card from live GitHub data.
#   /api/card?card=github|heatmap|weekly|whoami|project&theme=light|dark&phone=0|1[&id=<project id>]
import os, sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import live  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            status, headers, body = live.respond(query)
        except Exception as e:  # never hand GitHub a half-drawn image
            status, headers, body = 500, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}, f"error: {e}"
        data = body.encode("utf8")
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
