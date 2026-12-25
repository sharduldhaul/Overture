"""Look for names from your own Overture config in the files Git would publish.

Usage: python3 tools/check_private.py
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from overture import config  # noqa: E402


def private_words(projects):
    words = {str(Path.home())}
    for project in projects:
        if str(ROOT) in project["paths"] + project["repos"]:
            continue  # this repository
        words.update([project["name"], project["objective"]] + project["paths"])
    return {w for w in words if len(w) > 2}


def main():
    if not config.CONFIG_PATH.exists():
        return 0
    pattern = re.compile(r"(?<!\w)(%s)(?!\w)" % "|".join(map(re.escape, sorted(private_words(config.load()["projects"]), key=len, reverse=True))))
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           stdout=subprocess.PIPE, check=True).stdout.decode().split("\0")
    found = 0
    for name in filter(None, names):
        path = ROOT / name
        if path.is_file():
            for number, line in enumerate(path.read_text("utf-8", "ignore").splitlines(), 1):
                for match in pattern.finditer(line):
                    print("%s:%d mentions %r" % (name, number, match.group()))
                    found += 1
    if found:
        print("Private names found. Nothing was pushed." if "--push" in sys.argv else "Private names found.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
