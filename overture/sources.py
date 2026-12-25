"""Read Taskwarrior, Timewarrior, git and STATUS.md without changing them."""

import json
import os
import re
import subprocess
from datetime import datetime, timezone


def run(args, timeout=20):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip() or "exit %d" % result.returncode)
    return result.stdout.decode("utf-8", "replace")


def compact_time(value):
    return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp()


def read_tasks():
    # gc=off keeps task numbers as they are; hooks=off stops hooks from running.
    text = run(["task", "rc.gc=off", "rc.hooks=off", "rc.recurrence=off", "rc.confirmation=off",
                "rc.verbose=nothing", "status:pending", "export"])
    return json.loads(text or "[]")


def read_time(since):
    """Tracked intervals that end after `since`, as dicts with start, end, tags, running."""
    day = datetime.fromtimestamp(since).strftime("%Y-%m-%dT%H:%M:%S")
    rows = json.loads(run(["timew", "export", day, "-", "tomorrow"]) or "[]")
    now = datetime.now().timestamp()
    return [{"start": compact_time(r["start"]),
             "end": compact_time(r["end"]) if "end" in r else now,
             "running": "end" not in r,
             "tags": r.get("tags", [])} for r in rows]


def task_matches(task, rules):
    return any(("project" not in r or task.get("project") == r["project"])
               and set(r.get("tags", [])) <= set(task.get("tags", [])) for r in rules)


def read_repo(path):
    git = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", path]
    commits = []
    log = run(git + ["log", "--branches", "-n", "6", "--format=%h%x1f%ct%x1f%an%x1f%s"])
    for line in log.splitlines():
        sha, when, author, subject = line.split("\x1f", 3)
        commits.append({"sha": sha, "ts": int(when), "author": author, "subject": subject,
                        "repo": os.path.basename(path)})
    changed = [line[3:].split(" -> ")[-1].strip('"') for line in run(git + ["status", "--porcelain"]).splitlines()]
    files = [{"path": name, "ts": None, "repo": os.path.basename(path)} for name in changed]
    seen = set(changed)
    for block in run(git + ["log", "--branches", "-n", "15", "--name-only", "--format=%x1e%ct"]).split("\x1e")[1:]:
        when, *names = [line for line in block.splitlines() if line]
        for name in names:
            if name not in seen:
                seen.add(name)
                files.append({"path": name, "ts": int(when), "repo": os.path.basename(path)})
    return {"name": os.path.basename(path),
            "branch": run(git + ["branch", "--show-current"]).strip() or "detached",
            "uncommitted": len(changed), "commits": commits, "files": files[:12]}


def parse_status(text):
    """First line of the Objective, Next and Blockers sections of a STATUS.md."""
    found, section = {}, None
    for line in text.splitlines():
        heading = re.match(r"#+\s+(.*)", line)
        if heading:
            section = heading.group(1).strip().lower()
            continue
        item = re.sub(r"^\s*[-*]\s+", "", line).strip()
        if item.lower().startswith("[x]"):
            continue
        item = re.sub(r"^\[ \]\s*", "", item)
        if section in ("objective", "next", "blockers") and item and section not in found:
            found[section] = item
    if found.get("blockers", "").lower().rstrip(".") in ("none", "n/a", "-"):
        del found["blockers"]
    return found


def read_status(paths):
    for path in paths:
        name = os.path.join(path, "STATUS.md")
        if os.path.isfile(name):
            with open(name, encoding="utf-8", errors="replace") as handle:
                return parse_status(handle.read())
    return {}


HLD_TYPES = {".excalidraw": "application/json", ".svg": "image/svg+xml", ".png": "image/png"}


def find_hld(project):
    """The project's high-level design drawing: the configured file, or a file named hld."""
    if project["hld"]:
        ok = os.path.splitext(project["hld"])[1] in HLD_TYPES and os.path.isfile(project["hld"])
        return project["hld"] if ok else None
    for root in project["repos"] + project["paths"]:
        for folder in ("doc/arch", "docs/arch", "doc", "docs", ""):
            for ending in HLD_TYPES:
                path = os.path.join(root, folder, "hld" + ending)
                if os.path.isfile(path):
                    return path
    return None
