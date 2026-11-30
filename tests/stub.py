"""A stand-in for api.datacircle.dev/v1 with the answers in fixtures/, on 127.0.0.1.

python3 stub.py <port> <log>: each request's path and query is written to <log>, a line each.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
PORT, LOG = int(sys.argv[1]), Path(sys.argv[2])
busy = {"calls": 0}


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        with LOG.open("a", encoding="utf-8") as log:
            log.write(self.path + "\n")
        path = url.path.removeprefix("/v1")
        if path == "/apis":
            return self.answer(200, fixture("apis.json"))
        if path.startswith("/apis/") and path.endswith("/best"):
            slug = path.split("/")[2]
            if slug == "email-finder":
                return self.answer(200, fixture("best-email-finder.json"))
            return self.answer(404, {"error": f"no API has the slug {slug}"})
        if path == "/plans":
            sort = query.get("sort", ["score"])[0]
            if sort not in ("score", "provider", "price"):
                return self.answer(400, {"error": "sort must be one of: score, provider, price"})
            return self.answer(200, fixture("plans-query.json" if "query" in query else "plans-email-finder.json"))
        if path == "/providers/bright-data":
            return self.answer(200, fixture("provider-bright-data.json"))
        if path == "/providers/busy-data":
            busy["calls"] += 1
            if busy["calls"] == 1:
                return self.answer(429, {"error": "too many calls: 60 a minute from one address"}, {"Retry-After": "1"})
            return self.answer(200, {**fixture("provider-bright-data.json"), "provider": "Busy Data", "slug": "busy-data"})
        if path == "/providers/broken-data":
            return self.answer(500, {"error": "the sheet is being rebuilt"})
        if path.startswith("/providers/"):
            return self.answer(404, {"error": f"no provider has the slug {path.split('/')[2]}"})
        return self.answer(404, {"error": "no such call"})

    def answer(self, status, body, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
