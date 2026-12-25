import json
import os
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, datetime
from unittest import mock

from overture import config, demo, sources, state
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

    def test_finding_the_design_drawing(self):
        with tempfile.TemporaryDirectory() as path:
            project = config.normalise({"projects": [{"name": "A", "paths": [path]}]})["projects"][0]
            self.assertIsNone(sources.find_hld(project))
            os.makedirs(path + "/doc/arch")
            open(path + "/doc/arch/hld.excalidraw", "w").close()
            self.assertEqual(sources.find_hld(project), path + "/doc/arch/hld.excalidraw")
            project["hld"] = path + "/secret.txt"
            open(path + "/secret.txt", "w").close()
            self.assertIsNone(sources.find_hld(project))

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


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.server = make_server(demo.build, 0)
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
        for path in ("/../server.py", "/%2e%2e/server.py", "/..%2fserver.py", "//etc/passwd", "/api/hld?project=x"):
            self.assertEqual(self.get(path)[0], 404, path)
        self.assertEqual(self.get("/api/state", host="evil.example")[0], 403)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
