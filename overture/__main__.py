"""Command line: `python3 -m overture [init] [--demo] [--port N] [--no-open]`."""

import argparse
import json
import os
import subprocess
import sys
import webbrowser

from . import config as settings
from . import demo, sources, state
from .index import Index
from .server import make_server


def init():
    """Write a starter config from the git repositories your agents have worked in."""
    if settings.CONFIG_PATH.exists():
        sys.exit("%s already exists; edit it instead." % settings.CONFIG_PATH)
    index = Index(settings.INDEX_PATH)
    index.scan({k: [settings.expand(p) for p in v] for k, v in settings.DEFAULT_AGENTS.items()})
    roots = {}
    for row in index.last_seen():
        if not os.path.isdir(row["cwd"]):
            continue
        result = subprocess.run(["git", "-C", row["cwd"], "rev-parse", "--show-toplevel"],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        root = result.stdout.decode().strip()
        if root:
            roots[root] = max(roots.get(root, 0), row["ts"])
    projects = []
    for root in sorted(roots, key=roots.get, reverse=True):
        name = os.path.basename(root)
        if any(p["name"] == name for p in projects):
            name = root
        projects.append({"name": name, "objective": "", "paths": [root],
                         "tasks": [{"project": name.lower()}], "time": [[name.lower()]]})
    settings.CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    settings.CONFIG_PATH.write_text(
        json.dumps({"agents": settings.DEFAULT_AGENTS, "projects": projects}, indent=2) + "\n", encoding="utf-8")
    print("Wrote %s with %d projects. Add an objective to each." % (settings.CONFIG_PATH, len(projects)))


def main():
    parser = argparse.ArgumentParser(prog="overture", description="One page for all your projects and coding agents.")
    parser.add_argument("command", nargs="?", choices=["init"], help="write a starter config")
    parser.add_argument("--port", type=int, default=4664)
    parser.add_argument("--demo", action="store_true", help="show made-up projects")
    parser.add_argument("--no-open", action="store_true", help="do not open the browser")
    args = parser.parse_args()
    if args.command == "init":
        return init()

    if args.demo:
        build = demo.build

        def drawing(name):
            found = demo.drawing(name)
            return found and ("application/json", json.dumps(found).encode("utf-8"))
    else:
        try:
            settings.load()
        except FileNotFoundError:
            sys.exit("No config yet. Run `python3 -m overture init`, or try `python3 -m overture --demo`.")
        except ValueError as error:
            sys.exit("Problem in %s: %s" % (settings.CONFIG_PATH, error))
        index = Index(settings.INDEX_PATH)

        def build():
            return state.build(settings.load(), index)  # config edits apply on the next refresh

        def drawing(name):
            project = next((p for p in settings.load()["projects"] if p["name"] == name), None)
            path = project and sources.find_hld(project)
            if not path:
                return None
            with open(path, "rb") as handle:
                return sources.HLD_TYPES[os.path.splitext(path)[1]], handle.read()

    try:
        server = make_server(build, args.port, drawing)
    except OSError as error:
        sys.exit("Could not use port %d: %s. Try --port." % (args.port, error))
    url = "http://localhost:%d" % args.port
    print("Overture is at %s (Ctrl-C to stop)" % url, flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
