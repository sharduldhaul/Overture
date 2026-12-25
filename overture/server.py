"""Local web server: one page and one read-only JSON endpoint."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

STATIC = (Path(__file__).parent / "static").resolve()
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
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


def make_server(build, port, drawing=lambda name: None):
    """`drawing(name)` returns (content type, bytes) for a project's design drawing, or None."""
    cache = Cache(build)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Refuse other host names, so a website cannot reach this server by
            # pointing its own domain at 127.0.0.1.
            bound = self.server.server_address[1]
            if self.headers.get("Host") not in ("127.0.0.1:%d" % bound, "localhost:%d" % bound):
                return self.reply(403, b"Forbidden", "text/plain")
            url = urlsplit(self.path)
            path = unquote(url.path)
            if path == "/api/state":
                try:
                    return self.reply(200, cache.get(), "application/json")
                except Exception as error:
                    body = json.dumps({"error": str(error)}).encode("utf-8")
                    return self.reply(500, body, "application/json")
            if path == "/api/hld":
                found = drawing(parse_qs(url.query).get("project", [""])[0])
                return self.reply(200, found[1], found[0]) if found else self.reply(404, b"Not found", "text/plain")
            target = (STATIC / (path.lstrip("/") or "index.html")).resolve()
            if STATIC in target.parents and target.is_file() and target.suffix in TYPES:
                return self.reply(200, target.read_bytes(), TYPES[target.suffix])
            return self.reply(404, b"Not found", "text/plain")

        def reply(self, code, body, kind):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "connect-src 'self'; img-src 'self' data: blob:; font-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 64  # the default of 5 can drop requests when a page loads

    return Server(("127.0.0.1", port), Handler)
