import json
import os
import subprocess
import tempfile
import threading
import io
import unittest
import urllib.error
import urllib.request
from datetime import date, datetime
from unittest import mock

from overture import config, demo, files, sources, state
from overture.index import Index, clean_prompt
from overture.server import make_server


def write(path, rows, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def reply(mid, out, cwd="/w/app", when="2026-01-05T10:00:00.123Z"):
    return {"type": "assistant", "timestamp": when, "sessionId": "s1", "cwd": cwd, "gitBranch": "main",
            "message": {"id": mid, "model": "m", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 2,
                                                              "cache_read_input_tokens": 30, "output_tokens": out}}}


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.index = Index(":memory:")
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.index.db.close)

    def rows(self):
        return [dict(r) for r in self.index.events_since(0)]

    def test_claude_counts_each_message_once(self):
        log = self.root + "/projects/p/a.jsonl"
        write(log, [reply("m1", 5), reply("m1", 9),
                    {"type": "user", "uuid": "u1", "timestamp": "2026-01-05T09:59:00Z", "sessionId": "s1",
                     "cwd": "/w/app", "message": {"role": "user", "content": "Fix the login"}},
                    {"type": "user", "uuid": "u2", "timestamp": "2026-01-05T10:01:00Z", "sessionId": "s1",
                     "cwd": "/w/app", "message": {"content": [{"type": "tool_result", "content": "x"}]}}])
        write(self.root + "/projects/p/resumed.jsonl", [reply("m1", 9)])
        self.index.scan({"claude": [self.root]})
        rows = self.rows()
        self.assertEqual([r["kind"] for r in rows], ["prompt", "reply"])
        self.assertEqual((rows[1]["tokens_in"], rows[1]["tokens_cached"], rows[1]["tokens_out"]), (3, 30, 9))

    def test_appended_and_half_written_lines(self):
        log = self.root + "/projects/p/a.jsonl"
        write(log, [reply("m1", 5)])
        with open(log, "a") as handle:
            handle.write(json.dumps(reply("m2", 5))[:40])
        self.index.scan({"claude": [self.root]})
        self.assertEqual(len(self.rows()), 1)
        with open(log, "a") as handle:
            handle.write(json.dumps(reply("m2", 5))[40:] + "\n")
        self.index.scan({"claude": [self.root]})
        self.assertEqual(len(self.rows()), 2)

    def test_bad_line_is_skipped_and_rows_outlive_the_log(self):
        log = self.root + "/projects/p/a.jsonl"
        os.makedirs(os.path.dirname(log))
        with open(log, "w") as handle:
            handle.write('{"usage" broken\n' + json.dumps(reply("m1", 5)) + "\n")
        self.index.scan({"claude": [self.root]})
        os.remove(log)
        self.index.scan({"claude": [self.root]})
        self.assertEqual(len(self.rows()), 1)

    def test_codex_stores_increases_across_scans(self):
        def tokens(i, c, o):
            return {"type": "event_msg", "timestamp": "2026-01-05T10:00:00Z", "payload": {
                "type": "token_count", "info": {"total_token_usage": {
                    "input_tokens": i, "cached_input_tokens": c, "output_tokens": o}}}}
        log = self.root + "/sessions/2026/a.jsonl"
        write(log, [{"type": "session_meta", "payload": {"id": "c1", "cwd": "/w/app"}},
                    {"type": "turn_context", "payload": {"cwd": "/w/app", "model": "g"}},
                    tokens(100, 80, 10), tokens(100, 80, 10)])
        self.index.scan({"codex": [self.root]})
        write(log, [tokens(250, 200, 15)], "a")
        self.index.scan({"codex": [self.root]})
        rows = self.rows()
        self.assertEqual([(r["tokens_in"], r["tokens_cached"], r["tokens_out"]) for r in rows],
                         [(20, 80, 10), (30, 120, 5)])
        self.assertEqual({(r["cwd"], r["model"]) for r in rows}, {("/w/app", "g")})

    def test_agy_replies_take_the_folder_from_history(self):
        write(self.root + "/history.jsonl", [{"display": "Hi", "timestamp": 1767607200000,
                                               "workspace": "/w/app", "conversationId": "k1"}])
        write(self.root + "/brain/k1/.system_generated/logs/transcript.jsonl",
              [{"source": "MODEL", "type": "GENERIC", "created_at": "2026-01-05T10:00:01Z"},
               {"source": "SYSTEM", "created_at": "2026-01-05T10:00:02Z"}])
        self.index.scan({"agy": [self.root]})
        self.assertEqual([(r["kind"], r["cwd"]) for r in self.rows()], [("prompt", "/w/app"), ("reply", "/w/app")])

    def test_clean_prompt(self):
        self.assertIsNone(clean_prompt("<command-name>/clear</command-name>"))
        self.assertEqual(clean_prompt([{"type": "text", "text": "a\n b"}]), "a b")
        self.assertEqual(len(clean_prompt("x" * 999)), 240)


class StateTest(unittest.TestCase):
    def test_longest_path_wins_and_similar_names_do_not_match(self):
        projects = config.normalise({"projects": [{"name": "A", "paths": ["/w/app"]},
                                                  {"name": "B", "paths": ["/w/app/web"]}]})["projects"]
        self.assertEqual(config.match_project(projects, "/w/app/web/src"), "B")
        self.assertEqual(config.match_project(projects, "/w/app/api"), "A")
        self.assertIsNone(config.match_project(projects, "/w/application"))

    def test_duplicate_names_are_rejected(self):
        with self.assertRaises(ValueError):
            config.normalise({"projects": [{"name": "A"}, {"name": "A"}]})

    def test_hours_split_at_midnight(self):
        days = [date(2026, 1, 5), date(2026, 1, 6)]
        start = datetime(2026, 1, 5, 23, 0).timestamp()
        self.assertEqual(state.split_hours({"start": start, "end": start + 3 * 3600}, days), {0: 1.0, 1: 2.0})

    def test_status_file(self):
        text = "# Status\n## Objective\nShip it\n## Next\n- [x] Old\n- [ ] New\n## Blockers\n- None\n"
        self.assertEqual(sources.parse_status(text), {"objective": "Ship it", "next": "New"})

    def test_build_counts_an_interval_once_and_flags_long_timers(self):
        now = datetime.now().timestamp()
        index = Index(":memory:")
        self.addCleanup(index.db.close)
        conf = config.normalise({"agents": {"claude": [], "codex": [], "agy": []}, "projects": [
            {"name": "A", "time": [["work", "x"]], "tasks": [{"project": "work", "tags": ["x"]}]},
            {"name": "B", "time": [["work"]]}]})
        spans = [{"start": now - 20 * 3600, "end": now, "running": True, "tags": ["work", "x"]}]
        jobs = [{"description": "One", "project": "work", "tags": ["x"]}, {"description": "Two", "project": "work"}]
        with mock.patch.object(sources, "read_time", return_value=spans), \
                mock.patch.object(sources, "read_tasks", return_value=jobs):
            result = state.build(conf, index, now)
        first, second = result["projects"]
        self.assertAlmostEqual(sum(first["hours"]), 20, places=1)
        self.assertEqual(sum(second["hours"]), 0)
        self.assertAlmostEqual(sum(sum(d["work"].values()) for d in first["diary"]), 20, places=1)
        self.assertEqual([t["text"] for t in first["tasks"]], ["One"])
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("has been running for 20 hours", result["warnings"][0])

    def test_demo_has_the_same_shape(self):
        index = Index(":memory:")
        self.addCleanup(index.db.close)
        conf = config.normalise({"agents": {"claude": [], "codex": [], "agy": []}, "projects": [{"name": "A"}]})
        with mock.patch.object(sources, "read_time", return_value=[]), \
                mock.patch.object(sources, "read_tasks", return_value=[]):
            real = state.build(conf, index)
        made = demo.build()
        self.assertEqual(set(real), set(made))
        self.assertEqual(set(real["projects"][0]), set(made["projects"][0]))

    def test_resume_command(self):
        home = os.path.expanduser("~")
        self.assertEqual(state.resume_command("claude", "s1", "/w/my app", home + "/.claude/projects/p/a.jsonl"),
                         "cd '/w/my app' && claude --resume s1")
        self.assertEqual(state.resume_command("claude", "s1", "/w", "/x/.claude-two/projects/p/a.jsonl"),
                         "cd /w && CLAUDE_CONFIG_DIR=/x/.claude-two claude --resume s1")
        self.assertIsNone(state.resume_command("agy", "folder:/w", "/w", "/x/history.jsonl"))

    def test_naming_an_interval(self):
        self.assertEqual(state.describe(["home", "Water the plants"]), "Water the plants")
        self.assertEqual(state.describe(["home", "lunch"]), "home, lunch")
        self.assertEqual(state.describe([]), "No tags")

    def test_unknown_effect_is_rejected(self):
        with self.assertRaises(ValueError):
            config.normalise({"projects": [{"name": "A", "effect": "confetti"}]})

    def test_reading_a_repo(self):
        with tempfile.TemporaryDirectory() as path:
            git = ["git", "-C", path, "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
            subprocess.check_call(["git", "init", "-q", path])
            subprocess.check_call(git + ["commit", "-q", "--allow-empty", "-m", "First"])
            open(path + "/new", "w").close()
            repo = sources.read_repo(path)
            self.assertEqual((repo["commits"][0]["subject"], repo["uncommitted"]), ("First", 1))
            self.assertEqual([f["path"] for f in repo["files"]], ["new"])


SCENE = json.dumps({"type": "excalidraw", "elements": []}).encode()


class FilesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.realpath(tmp.name)
        self.root = self.base + "/app"
        for path, text in {"app/src/a.py": "x = 1", "app/.env": "KEY=1", "app/.env.example": "KEY=", "outside.txt": "no",
                           "app/node_modules/m/i.js": "1", "app/logo.bin": "a\0b", "app/old/plan.excalidraw": SCENE.decode(),
                           "app-two/b.txt": "no"}.items():
            os.makedirs(os.path.dirname(os.path.join(self.base, path)), exist_ok=True)
            with open(os.path.join(self.base, path), "w") as handle:
                handle.write(text)
        os.symlink(self.base + "/outside.txt", self.root + "/link.txt")
        self.project = config.normalise({"projects": [{"name": "A", "paths": [self.root, self.root + "/src"]}]})["projects"][0]

    def refused(self, code, work, *args):
        with self.assertRaises(files.Refused) as caught:
            work(*args)
        self.assertEqual(caught.exception.code, code)

    def test_tree_counts_files_and_keeps_generated_folders_closed(self):
        found = files.tree(self.project)["roots"]
        self.assertEqual(len(found), 1)
        by_name = {c["name"]: c for c in found[0]["children"]}
        self.assertEqual(found[0]["count"], 7)
        self.assertEqual((by_name["node_modules"]["count"], by_name["node_modules"]["children"]), (1, []))
        self.assertEqual(found[0]["size"], sum(c["size"] for c in found[0]["children"]))

    def test_preview_stays_inside_the_project_and_skips_secrets(self):
        self.assertEqual(files.preview(self.project, 0, "src/a.py")["text"], "x = 1")
        self.assertEqual(files.preview(self.project, 0, ".env.example")["text"], "KEY=")
        for code, path in ((403, "../outside.txt"), (403, "../app-two/b.txt"), (403, self.base + "/outside.txt"),
                           (403, "link.txt"), (403, ".env"), (403, "node_modules/m/i.js"), (415, "logo.bin"),
                           (404, "gone.py"), (404, "src"), (403, ""), (404, "a\0b")):
            self.refused(code, files.preview, self.project, 0, path)
        self.refused(404, files.preview, self.project, 3, "src/a.py")

    def test_saving_a_diagram(self):
        new = "docs/diagram/flow.excalidraw"
        first = files.save_diagram(self.project, 0, new, SCENE, None)
        self.refused(409, files.save_diagram, self.project, 0, new, SCENE, None)
        changed = SCENE.replace(b"[]", b'[{"id": "a"}]')
        second = files.save_diagram(self.project, 0, new, changed, first)
        self.refused(409, files.save_diagram, self.project, 0, new, SCENE, first)
        self.assertEqual(files.read_diagram(self.project, 0, new)[1:], (changed, second))
        self.assertEqual(os.listdir(self.root + "/docs/diagram"), ["flow.excalidraw"])

    def test_diagrams_are_found_where_they_were_moved(self):
        files.save_diagram(self.project, 0, "docs/diagram/flow.excalidraw", SCENE, None)
        for name in ("flow.svg", "photo.svg"):
            open(self.root + "/docs/diagram/" + name, "w").close()
        found = files.diagrams(self.project)["diagrams"]
        self.assertEqual([(d["name"], d["folder"], d["home"], d["editable"]) for d in found],
                         [("flow", "app/docs/diagram", True, True), ("photo", "app/docs/diagram", True, False),
                          ("plan", "app/old", False, True)])

    def test_only_diagrams_can_be_written(self):
        for code, path, data, expected in ((403, "src/a.py", SCENE, "x"), (403, "../x.excalidraw", SCENE, None),
                                           (403, "src/x.excalidraw", SCENE, None), (403, "docs/diagram/.x.excalidraw", SCENE, None),
                                           (400, "docs/diagram/x.excalidraw", b"{}", None), (400, "docs/diagram/x.excalidraw", b"[1]", None),
                                           (404, "docs/diagram/x.excalidraw", SCENE, "x")):
            self.refused(code, files.save_diagram, self.project, 0, path, data, expected)
        os.symlink(self.base + "/app-two", self.root + "/docs")
        self.refused(403, files.save_diagram, self.project, 0, "docs/diagram/x.excalidraw", SCENE, None)

    def upload(self, path, data=b"new", length=None):
        files.upload(self.project, 0, path, io.BytesIO(data), len(data) if length is None else length)

    def test_upload_adds_a_file_and_never_replaces_one(self):
        self.upload("src/photo.png")
        self.upload("top.txt")
        self.upload("docs/diagram/flow.excalidraw", SCENE)
        with open(self.root + "/src/photo.png", "rb") as handle:
            self.assertEqual(handle.read(), b"new")
        self.assertFalse(os.stat(self.root + "/top.txt").st_mode & 0o111)
        for path in ("src/photo.png", "src/a.py", "link.txt"):
            with self.assertRaises(files.Refused):
                self.upload(path)
        with open(self.root + "/src/a.py") as handle:
            self.assertEqual(handle.read(), "x = 1")
        with open(self.base + "/outside.txt") as handle:
            self.assertEqual(handle.read(), "no")

    def test_upload_stays_in_visible_folders_of_the_project(self):
        os.makedirs(self.root + "/.github")
        os.makedirs(self.root + "/.git/hooks")
        os.symlink(self.base + "/app-two", self.root + "/away")
        os.symlink(self.root + "/.git/hooks", self.root + "/hooks")
        for code, path in ((403, "../x.txt"), (403, "../app-two/x.txt"), (403, "away/x.txt"), (403, "node_modules/x.js"),
                           (403, ".git/hooks/pre-commit"), (403, ".GIT/hooks/pre-commit"), (403, "NODE_MODULES/x.js"), (403, "hooks/pre-commit"), (403, ".github/x.yml"), (404, "nowhere/x.txt"),
                           (400, ".env"), (400, "src/"), (400, ""), (400, "src/a\0b"), (400, "src/a\nb"), (400, "src/a:b")):
            self.refused(code, self.upload, path)
        self.refused(413, self.upload, "big.bin", b"", files.UPLOAD_BYTES + 1)
        self.assertEqual(os.listdir(self.base + "/app-two"), ["b.txt"])

    def test_a_broken_upload_leaves_nothing_behind(self):
        self.refused(400, self.upload, "half.txt", b"abc", 10)
        self.assertFalse(os.path.exists(self.root + "/half.txt"))
        self.assertFalse([n for n in os.listdir(self.root) if n.startswith(".overture-")])
        with mock.patch.object(os, "link", side_effect=OSError("no links here")):
            self.upload("plain.txt")
        with open(self.root + "/plain.txt", "rb") as handle:
            self.assertEqual(handle.read(), b"new")

    def test_diagram_folder_must_be_inside_the_project(self):
        for folder in ("/tmp", "../x", "."):
            with self.assertRaises(ValueError):
                config.normalise({"projects": [{"name": "A", "diagrams": folder}]})


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.server = make_server(demo.build, 0, lambda samples=demo.projects(): samples)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path, host=None):
        request = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path))
        if host:
            request.add_header("Host", host)
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, b""

    def test_routes(self):
        self.assertTrue(json.loads(self.get("/api/state")[1])["demo"])
        self.assertEqual(self.get("/")[0], 200)
        for path in ("/../server.py", "/%2e%2e/server.py", "/..%2fserver.py", "//etc/passwd", "/api/files?project=x", "/api/nothing"):
            self.assertEqual(self.get(path)[0], 404, path)
        self.assertEqual(self.get("/api/state", host="evil.example")[0], 403)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertIn("# Lighthouse", json.loads(self.get("/api/file?project=Lighthouse&path=README.md")[1])["text"])

    def put(self, name, **headers):
        given = {"Origin": "http://127.0.0.1:%d" % self.port, "Content-Type": "application/json", "If-None-Match": "*"}
        given.update({k.replace("_", "-"): v for k, v in headers.items()})
        request = urllib.request.Request(
            "http://127.0.0.1:%d/api/diagram?project=Thesis&path=docs/diagram/%s.excalidraw" % (self.port, name),
            data=SCENE, method="PUT", headers={k: v for k, v in given.items() if v})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status
        except urllib.error.HTTPError as error:
            with error:
                return error.code

    def send(self, name, data=b"hello", **headers):
        given = {"Origin": "http://127.0.0.1:%d" % self.port, "Content-Type": "application/octet-stream"}
        given.update({k.replace("_", "-"): v for k, v in headers.items()})
        request = urllib.request.Request("http://127.0.0.1:%d/api/upload?project=Thesis&path=%s" % (self.port, name),
                                         data=data, method="PUT", headers={k: v for k, v in given.items() if v})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status
        except urllib.error.HTTPError as error:
            with error:
                return error.code

    def test_uploading_only_from_this_page(self):
        self.assertEqual(self.send("a.txt", Origin="http://evil.example"), 403)
        self.assertEqual(self.send("a.txt", Origin=None), 403)
        self.assertEqual(self.send("a.txt", Host="evil.example"), 403)
        self.assertEqual(self.send("a.txt", Content_Type="text/plain"), 403)
        self.assertEqual(self.send("a.txt"), 200)
        self.assertEqual(self.send("a.txt", data=b"x" * 5000000), 409)
        self.assertEqual(self.send("empty.txt", data=b""), 200)
        self.assertEqual(json.loads(self.get("/api/file?project=Thesis&path=a.txt")[1])["text"], "hello")

    def test_saving_only_from_this_page(self):
        self.assertEqual(self.put("a", Origin="http://evil.example"), 403)
        self.assertEqual(self.put("a", Origin=None), 403)
        self.assertEqual(self.put("a", Content_Type="text/plain"), 403)
        self.assertEqual(self.put("a", Host="evil.example"), 403)
        self.assertEqual(self.put("a", If_None_Match=None), 428)
        self.assertEqual(self.put("a"), 200)
        self.assertEqual(self.put("a"), 409)


if __name__ == "__main__":
    unittest.main()
