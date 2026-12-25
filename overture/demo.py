"""Made-up projects, for screenshots and for trying the page without any setup."""

import random
from datetime import date, datetime, timedelta

from .state import DAYS, empty_agent, resume_command


def build():
    rng = random.Random(7)
    now = datetime.now().timestamp()
    today = date.today()
    days = [(today - timedelta(days=DAYS - 1 - i)) for i in range(DAYS)]
    monday = DAYS - 1 - today.weekday()
    plans = [
        ("Lighthouse", "Ship the tide-prediction API.", {"claude": .8, "codex": .35}, .7,
         "Load-test the forecast endpoint", "feat/forecast-cache",
         ["Cache forecasts by station", "Add the station lookup", "Set up the test database"], 4 * 60),
        ("Paper Garden", "A field guide to houseplants, as a small web app.", {"agy": .45, "claude": .3}, .35,
         "Choose photos for the fern pages", "design/fern-pages",
         ["Draw the watering calendar", "Add search by leaf shape"], 5 * 3600),
        ("Night Bus", "Routing experiments for late-night buses.", {"codex": .4, "agy": .2}, .25,
         "Compare the two routing models", "exp/time-windows",
         ["Plot waiting times by stop", "Import the winter timetable"], 30 * 3600),
        ("Thesis", "Finish the methods chapter.", {"claude": .15}, .3,
         "Rewrite section 3.2", "main", ["Fix the reference list"], 9 * 86400),
    ]
    projects = []
    for name, objective, agents, busy, step, branch, commits, age in plans:
        quiet = int(age // 86400)
        found, sessions = {}, []
        for order, (agent, chance) in enumerate(agents.items()):
            data = empty_agent()
            for i in range(DAYS - quiet):
                if rng.random() < chance * (.35 if days[i].weekday() > 4 else 1):
                    data["activity"][i] = rng.randint(4, 160)
            last = DAYS - 1 - quiet - order
            data["activity"] = [n if i <= last else 0 for i, n in enumerate(data["activity"])]
            data["activity"][last] = rng.randint(10, 90)
            steps = sum(data["activity"])
            data.update(last=now - age - order * 86400, branch=branch,
                        active=order == 0 and age < 600, model=None)
            if agent != "agy":
                data.update(tokens_in=steps * 2100, tokens_cached=steps * 61000, tokens_out=steps * 720)
            found[agent] = data
            sessions.append({"agent": agent, "prompt": step + ", then update the notes.",
                             "last": data["last"], "branch": branch, "steps": data["activity"][last],
                             "resume": resume_command(agent, "demo-session", "/demo/" + name.lower().replace(" ", "-"),
                                                      "/demo/.claude/projects/x")})
        hours = [round(rng.uniform(.5, 4.5), 2) if i < DAYS - quiet and rng.random() < busy else 0.0
                 for i in range(DAYS)]
        projects.append({
            "name": name, "objective": objective, "next": {"text": step, "source": "STATUS.md"},
            "blockers": "Waiting for the winter timetable" if name == "Night Bus" else None,
            "hours": hours,
            "tokens": [sum(a["activity"][i] for k, a in found.items() if k != "agy") * 2820 for i in range(DAYS)],
            "hours_week": sum(hours[monday:]), "running": age < 600,
            "agents": found, "sessions": sessions,
            "tasks": [{"text": step, "tags": [], "started": age < 600},
                      {"text": "Update the README", "tags": ["docs"], "started": False}],
            "repos": [{"name": name.lower().replace(" ", "-"), "branch": branch, "uncommitted": rng.randint(0, 6)}],
            "commits": [{"sha": "%07x" % rng.getrandbits(28), "ts": now - age - 3600 * (1 + 20 * i), "author": "Demo",
                         "subject": text, "repo": name.lower().replace(" ", "-")} for i, text in enumerate(commits)],
            "files": [{"path": p, "ts": None if i == 0 else now - age - 7200 * i, "repo": name.lower()}
                      for i, p in enumerate(["src/forecast.py", "src/stations.py", "tests/test_forecast.py", "README.md"])],
            "effect": "lamp" if name == "Paper Garden" else "sparkles", "hld": name == "Lighthouse",
            "folder": "/demo/" + name.lower().replace(" ", "-"),
            "last": now - age})
    entries = []
    for i in range(DAYS - 1, -1, -1):
        start = datetime(days[i].year, days[i].month, days[i].day, 9).timestamp()
        for p in projects:
            if p["hours"][i] and start < now:
                end = min(now, start + p["hours"][i] * 3600)
                entries.append({"start": start, "end": end, "running": False, "text": p["next"]["text"],
                                "project": p["name"], "tags": [p["name"].lower().replace(" ", "")]})
                start = end + 900
    entries.sort(key=lambda e: -e["start"])
    tasks = [dict(t, project=p["name"]) for p in projects for t in p["tasks"]]
    return {"generated": now, "demo": True, "days": [d.isoformat() for d in days], "monday": monday,
            "hours_week": sum(p["hours_week"] for p in projects), "projects": projects,
            "entries": entries[:60], "tasks": tasks,
            "unassigned": [{"path": "~/dev/scratch", "agents": {"codex": 12}, "last": now - 2 * 86400}],
            "warnings": []}


def drawing(name):
    """A small Excalidraw file for the project that says it has one."""
    if name != "Lighthouse":
        return None
    boxes = [("a", 0, 0, "Tide stations"), ("b", 300, 0, "Forecast model"), ("c", 600, 0, "API"), ("d", 300, 170, "Cache")]
    elements = []
    for key, x, y, text in boxes:
        elements.append({"id": key, "type": "rectangle", "x": x, "y": y, "width": 200, "height": 80,
                         "roundness": {"type": 3}, "strokeWidth": 2})
        elements.append({"id": key + "t", "type": "text", "x": x, "y": y + 28, "width": 200, "height": 24, "text": text,
                         "fontSize": 18, "textAlign": "center"})
    for x, y, dx, dy in ((204, 40, 90, 0), (504, 40, 90, 0), (400, 84, 0, 80)):
        elements.append({"id": "%d-%d" % (x, y), "type": "arrow", "x": x, "y": y, "width": dx, "height": dy,
                         "points": [[0, 0], [dx, dy]], "endArrowhead": "arrow", "strokeWidth": 2})
    return {"type": "excalidraw", "elements": elements}
