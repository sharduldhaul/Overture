"""Local web server: one page and one read-only JSON endpoint."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STATIC = Path(__file__).parent / "static"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
CACHE_SECONDS = 15


class Cache:
    """Rebuild at most every CACHE_SECONDS, one rebuild at a time."""

    def __init__(self, build):
        self.build, self.lock, self.body, self.at = build, threading.Lock(), b"", 0.0

    def get(self):
        with self.lock:
            if not self.body or time.monotonic() - self.at > CACHE_SECONDS:
                self.body = json.dumps(self.build()).encode("utf-8")
                self.at = time.monotonic()
            return self.body


def make_server(build, port):
    cache = Cache(build)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Refuse other host names, so a website cannot reach this server by
            # pointing its own domain at 127.0.0.1.
            bound = self.server.server_address[1]
            if self.headers.get("Host") not in ("127.0.0.1:%d" % bound, "localhost:%d" % bound):
                return self.reply(403, b"Forbidden", "text/plain")
            path = self.path.split("?")[0]
            if path == "/api/state":
                try:
                    return self.reply(200, cache.get(), "application/json")
                except Exception as error:
                    body = json.dumps({"error": str(error)}).encode("utf-8")
                    return self.reply(500, body, "application/json")
            if path in FILES:
                name, kind = FILES[path]
                return self.reply(200, (STATIC / name).read_bytes(), kind)
            return self.reply(404, b"Not found", "text/plain")

        def reply(self, code, body, kind):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "connect-src 'self'; img-src data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
