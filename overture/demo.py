"""Made-up projects, for screenshots and for trying the page without any setup."""

import atexit
import json
import os
import random
import shutil
import tempfile
from datetime import date, datetime, timedelta

from .config import normalise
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
            "diary": [{"work": {step: h} if h else {},
                       "commits": [t for k, t in enumerate(commits)
                                   if days[i] == date.fromtimestamp(now - age - 3600 * (1 + 20 * k))],
                       "prompts": {a: step + ", then update the notes." for a, d in found.items() if d["activity"][i]}}
                      for i, h in enumerate(hours)],
            "effect": "lamp" if name == "Paper Garden" else "sparkles",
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



SAMPLES = {
    "Lighthouse": {
        "README.md": """# Lighthouse

Predicts the tide at a station for the next seven days.

## Run it

```sh
python3 -m lighthouse --station 42
```

| Part | Job |
|---|---|
| `forecast.py` | Fits the tide model |
| `stations.py` | Looks up stations |

- [x] Cache forecasts by station
- [ ] Load-test the forecast endpoint
""",
        "src/forecast.py": '''"""Tide forecast from a sum of harmonic constituents."""

import math

# Hours per cycle for the four largest constituents.
PERIODS = {"M2": 12.4206, "S2": 12.0, "K1": 23.9345, "O1": 25.8193}


def height(constituents, hour, mean=0.0):
    """Water height in metres at `hour`."""
    return mean + sum(
        amplitude * math.cos(2 * math.pi * hour / PERIODS[name] - phase)
        for name, (amplitude, phase) in constituents.items()
    )
''',
        "src/stations.py": '''STATIONS = {42: "North Pier", 43: "Old Harbour"}


def find(number):
    return STATIONS.get(number, "Unknown station")
''',
        "src/fast/filter.cpp": """#include <vector>

// Smooths readings with a moving average.
std::vector<double> smooth(const std::vector<double>& in, int width) {
    std::vector<double> out(in.size());
    double sum = 0;
    for (std::size_t i = 0; i < in.size(); ++i) {
        sum += in[i];
        if (i >= static_cast<std::size_t>(width)) sum -= in[i - width];
        out[i] = sum / std::min<std::size_t>(i + 1, width);
    }
    return out;
}
""",
        "tests/test_forecast.py": "from src.forecast import height\n\n\ndef test_mean_level():\n    assert height({}, 5, mean=1.2) == 1.2\n",
        "data/readings.csv": "hour,height\n" + "".join("%d,%.2f\n" % (h, 1.5 + (h * 7 % 13) / 10) for h in range(900)),
        "docs/notes/tides.md": "# Tides\n\nSpring tides follow the new and full moon.\n",
    },
    "Paper Garden": {"README.md": "# Paper Garden\n\nA field guide to houseplants.\n", "index.html": "<h1>Paper Garden</h1>\n"},
    "Night Bus": {"README.md": "# Night Bus\n\nRouting experiments for late-night buses.\n"},
    "Thesis": {"chapters/methods.md": "# Methods\n"},
}


def projects():
    """Write the sample files to a temporary folder, so the file and diagram pages work too."""
    base = tempfile.mkdtemp(prefix="overture-demo-")
    atexit.register(shutil.rmtree, base, ignore_errors=True)
    raw = []
    for name, contents in SAMPLES.items():
        root = os.path.join(base, name.lower().replace(" ", "-"))
        for path, text in dict(contents).items():
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
                handle.write(text)
        raw.append({"name": name, "paths": [root], "repos": []})
    folder = os.path.join(base, "lighthouse", "docs", "diagram")
    os.makedirs(folder)
    with open(os.path.join(folder, "forecast-flow.excalidraw"), "w", encoding="utf-8") as handle:
        json.dump(drawing(), handle)
    return normalise({"projects": raw})["projects"]


def drawing():
    """A small Excalidraw file."""
    boxes = [("a", 0, 0, "Tide stations"), ("b", 300, 0, "Forecast model"), ("c", 600, 0, "API"), ("d", 300, 170, "Cache")]
    elements = []
    for key, x, y, text in boxes:
        elements.append({"id": key, "type": "rectangle", "x": x, "y": y, "width": 200, "height": 80,
                         "roundness": {"type": 3}, "strokeWidth": 2})
        elements.append({"id": key + "t", "type": "text", "x": x, "y": y + 28, "width": 200, "height": 24, "text": text,
                         "fontSize": 18, "fontFamily": 5, "textAlign": "center"})
    for x, y, dx, dy in ((204, 40, 90, 0), (504, 40, 90, 0), (400, 84, 0, 80)):
        elements.append({"id": "%d-%d" % (x, y), "type": "arrow", "x": x, "y": y, "width": dx, "height": dy,
                         "points": [[0, 0], [dx, dy]], "endArrowhead": "arrow", "strokeWidth": 2})
    return {"type": "excalidraw", "version": 2, "source": "overture", "elements": elements}
