"""Local web server: the interface, the JSON it reads, saving diagrams and uploads."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import files

STATIC = (Path(__file__).parent / "static").resolve()
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
CACHE_SECONDS = 15


class Body:
    """A request body that remembers how much of it is still unread."""

    def __init__(self, source, length):
        self.source, self.left = source, length

    def read(self, size):
        data = self.source.read(min(size, self.left))
        self.left = self.left - len(data) if data else 0
        return data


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


def make_server(build, port, projects=lambda: []):
    """`build()` returns the state; `projects()` returns the configured projects."""
    cache = Cache(build)

    class Handler(BaseHTTPRequestHandler):
        def local(self):
            # Refuse other host names, so a website cannot reach this server by
            # pointing its own domain at 127.0.0.1.
            bound = self.server.server_address[1]
            return self.headers.get("Host") in ("127.0.0.1:%d" % bound, "localhost:%d" % bound)

        def do_GET(self):
            if not self.local():
                return self.reply(403, b"Forbidden", "text/plain")
            url = urlsplit(self.path)
            path = unquote(url.path)
            if path.startswith("/api/"):
                return self.answer(lambda: self.read_api(path, url.query))
            target = (STATIC / (path.lstrip("/") or "index.html")).resolve()
            if STATIC in target.parents and target.is_file() and target.suffix in TYPES:
                return self.reply(200, target.read_bytes(), TYPES[target.suffix])
            return self.reply(404, b"Not found", "text/plain")

        def do_PUT(self):
            # Another website can make a browser send requests here, but it cannot
            # fake Origin, and a PUT from it needs a permission we never give.
            if not self.local() or self.headers.get("Origin") != "http://" + self.headers["Host"] \
                    or self.headers.get("Content-Type") not in ("application/json", "application/octet-stream"):
                self.close_connection = True
                return self.reply(403, b"Forbidden", "text/plain")
            url = urlsplit(self.path)
            return self.answer(lambda: self.write_api(url.path, url.query))

        def answer(self, work):
            try:
                kind, body, extra = work()
                return self.reply(200, body, kind, extra)
            except files.Refused as error:
                code, message = error.code, str(error)
            except Exception as error:
                code, message = 500, str(error)
            return self.reply(code, json.dumps({"error": message}).encode("utf-8"), "application/json")

        def target(self, query):
            values = parse_qs(query)
            name = values.get("project", [""])[0]
            project = next((p for p in projects() if p["name"] == name), None)
            if not project:
                raise files.Refused(404, "No such project.")
            root = values.get("root", ["0"])[0]
            return project, int(root) if root.isdigit() else -1, values.get("path", [""])[0]

        def read_api(self, path, query):
            if path == "/api/state":
                return "application/json", cache.get(), {}
            if path == "/api/diagram":
                kind, body, version = files.read_diagram(*self.target(query))
                return kind, body, {"ETag": '"%s"' % version}
            if path in ("/api/files", "/api/diagrams"):
                found = (files.tree if path == "/api/files" else files.diagrams)(self.target(query)[0])
            elif path == "/api/file":
                found = files.preview(*self.target(query))
            else:
                raise files.Refused(404, "Not found")
            return "application/json", json.dumps(found).encode("utf-8"), {}

        def write_api(self, path, query):
            length = self.headers.get("Content-Length", "")
            if path == "/api/upload" and length.isdigit():
                self.close_connection = True
                body = Body(self.rfile, int(length))
                try:
                    project, root, name = self.target(query)
                    files.upload(project, root, name, body, int(length))
                except files.Refused:
                    # A browser shows the reason only after it has sent the whole file.
                    while int(length) <= files.UPLOAD_BYTES and body.left:
                        body.read(1 << 20)
                    raise
                return "application/json", b"{}", {}
            if path != "/api/diagram" or not length.isdigit() or int(length) > files.DIAGRAM_BYTES:
                self.close_connection = True
                raise files.Refused(413 if length.isdigit() and path == "/api/diagram" else 404, "This cannot be saved.")
            data = self.rfile.read(int(length))
            expected = self.headers.get("If-Match")
            if not expected and self.headers.get("If-None-Match") != "*":
                raise files.Refused(428, "Say which version this replaces.")
            saved = files.save_diagram(*self.target(query), data=data, expected=expected and expected.strip('"'))
            return "application/json", b"{}", {"ETag": '"%s"' % saved}

        def reply(self, code, body, kind, extra=()):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            for name, value in dict(extra).items():
                self.send_header(name, value)
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "connect-src 'self'; img-src 'self' data: blob:; font-src 'self' data:; worker-src 'self' blob:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 64  # the default of 5 can drop requests when a page loads

    return Server(("127.0.0.1", port), Handler)
