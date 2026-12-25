# Architecture

This page describes Overture with the first two levels of the [C4 model](https://c4model.com): the system context, then the containers inside the system. The reasons behind the design are in the [architecture decision records](arch).

## Level 1: System context

![System context diagram: a developer uses Overture, which reads from coding agents, Taskwarrior, Timewarrior and project folders](diagram/1-system-context.svg)

Overture is for one developer who works on several projects with several coding agents. It answers three questions about each project: where it stands, what happened last, and what comes next.

| Neighbour | What Overture takes from it | What Overture changes in it |
|---|---|---|
| Coding agents (Claude Code, Codex, Antigravity CLI) | Prompts, models, branches and token counts from session logs | Nothing |
| Taskwarrior | Open tasks | Nothing |
| Timewarrior | Tracked hours | Nothing |
| Project folders | Git history, `STATUS.md`, file sizes, file previews and diagrams | Diagrams you draw or edit in Overture, and new files you upload |

Everything runs on the developer's own computer.

## Level 2: Containers

![Container diagram: the web interface calls the local service, which uses an index and settings and reads the external systems](diagram/2-containers.svg)

In C4, a container is something that runs or stores data. It has no connection to Docker.

| Container | Built with | Responsibility | Where |
|---|---|---|---|
| Web interface | Vue 3, D3.js, Excalidraw | Shows the pages, draws the charts, searches, edits diagrams and sends uploads | `web/`, built into `overture/static/` |
| Local service | Python standard library | Combines the sources, serves files, saves diagrams and adds uploaded files. Answers only on `127.0.0.1` | `overture/` |
| Index | SQLite | Keeps token counts and the first 240 characters of each prompt, so logs are read once | `~/.local/share/overture/index.db` |
| Settings | JSON file | Lists projects, their folders and the rules that match tasks and time | `~/.config/overture/config.json` |

The web interface calls these addresses on the local service:

| Request | Purpose |
|---|---|
| `GET /api/state` | Projects, activity, tasks and time |
| `GET /api/files` | Folder tree of a project, with sizes and file counts |
| `GET /api/file` | Text preview of one file |
| `GET /api/diagrams` | Diagrams found in a project |
| `GET /api/diagram` | One diagram or picture (`.svg`, `.png`, `.jpg`, `.gif`, `.webp`) |
| `PUT /api/diagram` | Save one diagram |
| `PUT /api/upload` | Add one new file to a folder of a project, up to 200 MB. Never replaces a file |

The two `PUT` requests are the only ones that write to a project. Both are accepted only from Overture's own address. [ADR 9](arch/adr-009.md) and [ADR 11](arch/adr-011.md) give the rules.

Search runs in the web interface, on data it has loaded from `/api/state` and, inside a project, the file names from `/api/files`.

## Changing the diagrams

The `.excalidraw` files in [diagram](diagram) are the originals. Edit them in Overture's Design tab, then check and export them with the [Excalidraw CLI](https://github.com/excalidraw/cli), which runs locally and is installed with the interface's dependencies:

```sh
cd web
npm run diagrams
```

[hld.excalidraw](diagram/hld.excalidraw) is the first sketch of Overture. It shows ideas that are not built yet.
