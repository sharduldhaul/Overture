"""Browse a project's folders, preview its files, save its Excalidraw diagrams and add uploaded files.

Those last two are the only ways Overture writes to a project (see ADR 9 and ADR 11).
"""

import hashlib
import json
import os
import re
import stat
import tempfile

PREVIEW_BYTES = 400000
DIAGRAM_BYTES = 20000000
UPLOAD_BYTES = 200000000
WIDE_FOLDER = 1500

# Counted and measured, never listed: they hold generated or downloaded files.
CLOSED = {".git", "node_modules", ".venv", "venv", "__pycache__", ".next", ".nuxt", ".tox", ".mypy_cache",
          ".pytest_cache", ".ruff_cache", ".gradle", "Pods", "DerivedData", "target", ".terraform"}
IMAGES = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".gif": "image/gif", ".webp": "image/webp"}
SECRET = re.compile(r"(^\.env(?!.*(example|sample|template))|\.(pem|key|p12|pfx|jks|keystore|kdbx|ppk)$|^id_(rsa|dsa|ecdsa|ed25519)"
                    r"|^\.(netrc|npmrc|pypirc|pgpass|git-credentials)$|credential|^secrets?\.|service.?account.*\.json$)", re.I)


class Refused(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def roots(project):
    """The project's folders, without those that sit inside another one."""
    found = []
    for path in project["repos"] + project["paths"]:
        real = os.path.realpath(path)
        if os.path.isdir(real) and real not in found:
            found.append(real)
    return [p for p in found if not any(p.startswith(q + os.sep) for q in found if q != p)]


def locate(project, root, path):
    """Absolute path of a file inside one of the project's folders, with links resolved."""
    folders = roots(project)
    if not 0 <= root < len(folders):
        raise Refused(404, "This project has no such folder.")
    if "\0" in path:
        raise Refused(404, "Not a valid path.")
    full = os.path.realpath(os.path.join(folders[root], path))
    if not full.startswith(folders[root] + os.sep):
        raise Refused(403, "That path is outside the project.")
    # macOS treats .GIT and .git as the same folder.
    if {name.lower() for name in CLOSED} & set(os.path.relpath(full, folders[root]).lower().split(os.sep)):
        raise Refused(403, "Overture does not open files in this folder.")
    return full


def measure(folder):
    """Bytes used on disk and number of files, without following links."""
    size = count = 0
    waiting = [folder]
    while waiting:
        try:
            with os.scandir(waiting.pop()) as entries:
                for entry in entries:
                    if entry.is_dir(follow_symlinks=False):
                        waiting.append(entry.path)
                    else:
                        size += entry.stat(follow_symlinks=False).st_blocks * 512
                        count += 1
        except OSError:
            continue
    return size, count


def walk(folder, name):
    """A folder as {name, size, count, children}. Closed folders have no children."""
    node = {"name": name, "size": 0, "count": 0, "children": []}
    try:
        with os.scandir(folder) as found:
            entries = sorted(found, key=lambda e: e.name.lower())
    except OSError:
        return dict(node, closed="Could not be read")
    if len(entries) > WIDE_FOLDER:
        node["size"], node["count"] = measure(folder)
        return dict(node, closed="Too many files to list")
    for entry in entries:
        try:
            if entry.is_dir(follow_symlinks=False):
                if entry.name in CLOSED:
                    size, count = measure(entry.path)
                    child = {"name": entry.name, "size": size, "count": count, "children": [],
                             "closed": "Generated or downloaded files"}
                else:
                    child = walk(entry.path, entry.name)
                node["count"] += child["count"]
            else:
                child = {"name": entry.name, "size": entry.stat(follow_symlinks=False).st_blocks * 512}
                node["count"] += 1
        except OSError:
            continue
        node["size"] += child["size"]
        node["children"].append(child)
    node["children"].sort(key=lambda c: ("children" not in c, c["name"].lower()))
    return node


def tree(project):
    return {"roots": [dict(walk(path, os.path.basename(path)), root=i) for i, path in enumerate(roots(project))]}


def preview(project, root, path):
    full = locate(project, root, path)
    if SECRET.search(os.path.basename(full)):
        raise Refused(403, "This file usually holds passwords or keys, so Overture does not open it.")
    try:
        info = os.stat(full)
        if not stat.S_ISREG(info.st_mode):
            raise Refused(404, "This is not a file.")
        with open(full, "rb") as handle:
            data = handle.read(PREVIEW_BYTES + 1)
    except OSError:
        raise Refused(404, "This file could not be read. It may have moved.")
    if b"\0" in data[:8000]:
        raise Refused(415, "This file has no text preview.")
    return {"text": data[:PREVIEW_BYTES].decode("utf-8", "replace"), "size": info.st_size,
            "modified": info.st_mtime, "cut": len(data) > PREVIEW_BYTES}


def version(data):
    return hashlib.sha256(data).hexdigest()[:20]


def diagrams(project):
    """Every Excalidraw file in the project, plus images in its diagram folder."""
    found, folders = [], roots(project)
    for i, base in enumerate(folders):
        home = os.path.join(base, project["diagrams"])
        for folder, inner, names in os.walk(base):
            inner[:] = sorted(d for d in inner if d not in CLOSED)
            for name in sorted(names):
                stem, ending = os.path.splitext(name)
                ending = ending.lower()
                drawing = ending == ".excalidraw"
                # An image with the same name as a drawing is an export of it.
                if not drawing and not (folder == home and ending in IMAGES and stem + ".excalidraw" not in names):
                    continue
                try:
                    modified = os.stat(os.path.join(folder, name)).st_mtime
                except OSError:
                    continue
                found.append({"root": i, "path": os.path.relpath(os.path.join(folder, name), base), "name": stem,
                              "folder": os.path.join(os.path.basename(base), os.path.relpath(folder, base)),
                              "home": folder == home, "editable": drawing, "modified": modified})
    found.sort(key=lambda d: (not d["home"], d["path"].lower()))
    return {"folder": project["diagrams"], "can_create": bool(folders), "diagrams": found}


def read_diagram(project, root, path):
    full = locate(project, root, path)
    ending = os.path.splitext(full)[1].lower()
    if ending != ".excalidraw" and ending not in IMAGES:
        raise Refused(403, "This is not a diagram or a picture.")
    try:
        with open(full, "rb") as handle:
            data = handle.read(DIAGRAM_BYTES + 1)
    except OSError:
        raise Refused(404, "This file could not be read. It may have moved.")
    if len(data) > DIAGRAM_BYTES:
        raise Refused(413, "This file is too large to open here.")
    return IMAGES.get(ending, "application/json"), data, version(data)


def save_diagram(project, root, path, data, expected):
    """Write one .excalidraw file. `expected` is the version being replaced, or None for a new file."""
    full = locate(project, root, path)
    if os.path.splitext(full)[1] != ".excalidraw" or os.path.basename(full).startswith("."):
        raise Refused(403, "Overture only saves .excalidraw files.")
    if len(data) > DIAGRAM_BYTES:
        raise Refused(413, "This diagram is too large to save.")
    try:
        scene = json.loads(data.decode("utf-8"))
        valid = scene["type"] == "excalidraw" and isinstance(scene["elements"], list)
    except (ValueError, KeyError, TypeError):
        valid = False
    if not valid:
        raise Refused(400, "This is not an Excalidraw file.")
    folder = os.path.dirname(full)
    if expected is None:
        if folder != os.path.realpath(os.path.join(roots(project)[root], project["diagrams"])):
            raise Refused(403, "New diagrams go in %s." % project["diagrams"])
        try:
            os.makedirs(folder, exist_ok=True)
            with open(full, "xb") as handle:
                handle.write(data)
        except FileExistsError:
            raise Refused(409, "A diagram with this name already exists.")
        except OSError as error:
            raise Refused(500, "Could not save: %s." % error.strerror)
        return version(data)
    if read_diagram(project, root, path)[2] != expected:
        raise Refused(409, "This diagram changed on disk after you opened it.")
    # Write beside the file, then swap, so a crash cannot leave half a diagram.
    temporary = None
    try:
        handle, temporary = tempfile.mkstemp(dir=folder, prefix=".overture-")
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.chmod(temporary, stat.S_IMODE(os.stat(full).st_mode))
        os.replace(temporary, full)
    except OSError as error:
        if temporary and os.path.exists(temporary):
            os.remove(temporary)
        raise Refused(500, "Could not save: %s." % error.strerror)
    return version(data)


def upload(project, root, path, source, length):
    """Add one new file to a folder of the project. It never replaces a file."""
    folder, name = os.path.split(path)
    if not name or name.startswith(".") or name != name.strip() or len(name.encode("utf-8")) > 240 \
            or any(ord(c) < 32 or c in "\\:" for c in name):
        raise Refused(400, "Rename this file first. Names cannot start with a dot or contain \\ or a colon.")
    if length > UPLOAD_BYTES:
        raise Refused(413, "This file is over %d MB." % (UPLOAD_BYTES // 1000000))
    full = locate(project, root, path)
    home = roots(project)[root]
    # The parent is checked again after links are resolved, and .git and similar folders stay closed.
    parent = os.path.realpath(os.path.join(home, folder))
    if os.path.join(parent, name) != full:
        raise Refused(409, "A file with this name already exists.")
    if any(part.startswith(".") for part in os.path.relpath(parent, home).split(os.sep) if part != "."):
        raise Refused(403, "Overture does not add files to hidden folders.")
    try:
        if parent == os.path.realpath(os.path.join(home, project["diagrams"])):
            os.makedirs(parent, exist_ok=True)
        if not os.path.isdir(parent):
            raise Refused(404, "This folder no longer exists.")
        if os.path.lexists(full):
            raise FileExistsError
        # The file gets its real name once it is complete.
        handle, temporary = tempfile.mkstemp(dir=parent, prefix=".overture-")
    except FileExistsError:
        raise Refused(409, "A file with this name already exists.")
    except OSError as error:
        raise Refused(500, "Could not save: %s." % error.strerror)
    try:
        with os.fdopen(handle, "wb") as out:
            left = length
            while left:
                data = source.read(min(left, 1 << 20))
                if not data:
                    raise Refused(400, "The upload stopped before the end.")
                out.write(data)
                left -= len(data)
        os.chmod(temporary, 0o644)
        try:
            os.link(temporary, full)  # unlike a rename, this fails if the name is taken
        except FileExistsError:
            raise
        except OSError:  # some disks have no links, so reserve the name first
            open(full, "xb").close()
            os.replace(temporary, full)
    except FileExistsError:
        raise Refused(409, "A file with this name already exists.")
    except OSError as error:
        raise Refused(500, "Could not save: %s." % (error.strerror or "the connection closed"))
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
