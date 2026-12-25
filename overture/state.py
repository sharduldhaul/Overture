"""Combine every source into the one JSON document the page draws."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

from . import sources
from .config import match_project

DAYS = 28
ACTIVE_SECONDS = 10 * 60
LONG_TIMER_HOURS = 12


def day_start(day):
    return datetime(day.year, day.month, day.day).timestamp()


def split_hours(interval, days):
    """Hours of one interval per day, as {day index: hours}; handles midnight."""
    found = {}
    for i, day in enumerate(days):
        low = max(interval["start"], day_start(day))
        high = min(interval["end"], day_start(day + timedelta(days=1)))
        if high > low:
            found[i] = (high - low) / 3600.0
    return found


def attempt(label, warnings, call, default):
    try:
        return call()
    except FileNotFoundError:
        warnings.append("%s is not installed, so its data is missing." % label)
    except Exception as error:  # one broken source must not blank the page
        warnings.append("%s could not be read: %s" % (label, error))
    return default


def empty_agent():
    return {"activity": [0] * DAYS, "last": None, "branch": None, "model": None,
            "tokens_in": 0, "tokens_cached": 0, "tokens_out": 0}


def build(config, index, now=None):
    now = now or datetime.now().timestamp()
    today = date.fromtimestamp(now)
    days = [today - timedelta(days=DAYS - 1 - i) for i in range(DAYS)]
    first = day_start(days[0])
    position = {d: i for i, d in enumerate(days)}
    monday = position[today - timedelta(days=today.weekday())]
    projects = config["projects"]

    warnings = index.scan(config["agents"])
    tasks = attempt("Taskwarrior", warnings, sources.read_tasks, [])
    intervals = attempt("Timewarrior", warnings, lambda: sources.read_time(first), [])

    repos = sorted({r for p in projects for r in p["repos"]})
    with ThreadPoolExecutor(8) as pool:
        futures = {r: pool.submit(sources.read_repo, r) for r in repos}
        git = {r: attempt("Git in " + os.path.basename(r), warnings, f.result, None) for r, f in futures.items()}

    out, by_name = [], {}
    for project in projects:
        status = attempt("STATUS.md for " + project["name"], warnings,
                         lambda: sources.read_status(project["paths"]), {})
        mine = sorted((t for t in tasks if sources.task_matches(t, project["tasks"])),
                      key=lambda t: ("start" not in t, -t.get("urgency", 0)))
        found = [git[r] for r in project["repos"] if git.get(r)]
        step = None
        if status.get("next"):
            step = {"text": status["next"], "source": "STATUS.md"}
        elif mine:
            step = {"text": mine[0]["description"], "source": "Taskwarrior"}
        item = {
            "name": project["name"],
            "objective": status.get("objective") or project["objective"],
            "next": step,
            "blockers": status.get("blockers"),
            "hours": [0.0] * DAYS, "hours_week": 0.0, "running": False,
            "agents": {}, "sessions": {},
            "tasks": [{"text": t["description"], "tags": t.get("tags", []), "started": "start" in t} for t in mine],
            "repos": [{k: r[k] for k in ("name", "branch", "uncommitted")} for r in found],
            "commits": sorted((c for r in found for c in r["commits"]), key=lambda c: -c["ts"])[:6],
            "last": None,
        }
        out.append(item)
        by_name[project["name"]] = item

    # Each interval counts once, for the first project whose tags all match.
    total_week = 0.0
    for interval in intervals:
        tags = set(interval["tags"])
        name = next((p["name"] for p in projects if any(rule and set(rule) <= tags for rule in p["time"])), None)
        length = (interval["end"] - interval["start"]) / 3600.0
        if not name:
            continue
        if length > LONG_TIMER_HOURS:
            warnings.append("A Timewarrior timer %s for %d hours from %s (%s). Hours may be too high." % (
                "has been running" if interval["running"] else "ran", length,
                datetime.fromtimestamp(interval["start"]).strftime("%-d %b, %-I:%M %p"), name))
        item = by_name[name]
        item["running"] = item["running"] or interval["running"]
        for i, hours in split_hours(interval, days).items():
            item["hours"][i] += hours
            if i >= monday:
                item["hours_week"] += hours
                total_week += hours

    unassigned = {}
    owners = {}

    def owner(cwd):
        if cwd not in owners:
            owners[cwd] = match_project(projects, os.path.normpath(cwd))
        return owners[cwd]

    for row in index.last_seen():
        name = owner(row["cwd"])
        if name:
            agent = by_name[name]["agents"].setdefault(row["agent"], empty_agent())
            agent["last"] = max(agent["last"] or 0, row["ts"])

    for row in index.events_since(first):
        name = owner(row["cwd"])
        if not name:
            spot = unassigned.setdefault(row["cwd"], {"path": row["cwd"], "agents": {}, "last": 0})
            spot["agents"][row["agent"]] = spot["agents"].get(row["agent"], 0) + 1
            spot["last"] = max(spot["last"], row["ts"])
            continue
        item = by_name[name]
        agent = item["agents"][row["agent"]]
        i = position.get(date.fromtimestamp(row["ts"]))
        if i is not None:
            agent["activity"][i] += 1
        for key in ("tokens_in", "tokens_cached", "tokens_out"):
            agent[key] += row[key]
        branch = row["branch"] if row["branch"] != "HEAD" else None
        agent["branch"] = branch or agent["branch"]
        if row["model"] and not row["model"].startswith("<"):
            agent["model"] = row["model"]
        session = item["sessions"].setdefault(
            (row["agent"], row["session"]),
            {"agent": row["agent"], "prompt": None, "last": 0, "branch": None, "steps": 0})
        session["steps"] += 1
        session["last"] = max(session["last"], row["ts"])
        session["branch"] = branch or session["branch"]
        if row["kind"] == "prompt":
            session["prompt"] = row["text"]

    for item in out:
        item["sessions"] = sorted(item["sessions"].values(), key=lambda s: -s["last"])[:6]
        seen = [a["last"] for a in item["agents"].values() if a["last"]]
        seen += [c["ts"] for c in item["commits"][:1]]
        item["last"] = max(seen) if seen else None
        for agent in item["agents"].values():
            agent["active"] = bool(agent["last"]) and now - agent["last"] < ACTIVE_SECONDS

    home = os.path.expanduser("~")
    folders = sorted(unassigned.values(), key=lambda u: -u["last"])
    for folder in folders:
        if folder["path"].startswith(home):
            folder["path"] = "~" + folder["path"][len(home):]
    return {"generated": now, "demo": False, "days": [d.isoformat() for d in days], "monday": monday,
            "hours_week": total_week, "projects": out, "unassigned": folders, "warnings": warnings}
