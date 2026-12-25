"""Settings, stored outside the repository in ~/.config/overture/config.json."""

import json
import os
from pathlib import Path

CONFIG_PATH = Path(os.environ.get("OVERTURE_CONFIG", "~/.config/overture/config.json")).expanduser()
INDEX_PATH = Path(os.environ.get("OVERTURE_INDEX", "~/.local/share/overture/index.db")).expanduser()

DEFAULT_AGENTS = {
    "claude": ["~/.claude"],
    "codex": ["~/.codex"],
    "agy": ["~/.gemini/antigravity-cli"],
}


def expand(path):
    return os.path.normpath(os.path.expanduser(path))


def normalise(raw):
    """Expand paths, fill in defaults and reject settings that would fail later."""
    agents = dict(DEFAULT_AGENTS, **raw.get("agents", {}))
    unknown = set(agents) - set(DEFAULT_AGENTS)
    if unknown:
        raise ValueError("unknown agent in config: " + ", ".join(sorted(unknown)))
    projects, names = [], set()
    for item in raw.get("projects", []):
        name = item.get("name")
        if not name or name in names:
            raise ValueError("every project needs its own name (problem: %r)" % name)
        names.add(name)
        effect = item.get("effect", "sparkles")
        if effect not in ("sparkles", "lamp"):
            raise ValueError('effect for %s must be "sparkles" or "lamp"' % name)
        diagrams = os.path.normpath(item.get("diagrams", os.path.join("docs", "diagram")))
        if os.path.isabs(diagrams) or diagrams.split(os.sep)[0] in ("..", "."):
            raise ValueError("diagrams for %s must be a folder inside the project" % name)
        paths = [expand(p) for p in item.get("paths", [])]
        repos = item.get("repos")
        if repos is None:
            repos = [p for p in paths if os.path.exists(os.path.join(p, ".git"))]
        projects.append({
            "name": name,
            "objective": item.get("objective", ""),
            "paths": paths,
            "repos": [expand(p) for p in repos],
            "tasks": item.get("tasks", []),
            "time": item.get("time", []),
            "effect": effect,
            "diagrams": diagrams,
        })
    return {
        "agents": {k: [expand(p) for p in v] for k, v in agents.items()},
        "projects": projects,
    }


def load(path=CONFIG_PATH):
    with open(str(path), encoding="utf-8") as handle:
        return normalise(json.load(handle))


def match_project(projects, cwd):
    """Name of the project whose path is the longest prefix of cwd, or None."""
    best, length = None, -1
    for project in projects:
        for path in project["paths"]:
            if (cwd == path or cwd.startswith(path.rstrip(os.sep) + os.sep)) and len(path) > length:
                best, length = project["name"], len(path)
    return best
