# Overture

One local page showing every project, which coding agents touched it, and what happened last.

![The Overture home page](docs/overture.png)

| Page | Question it answers |
|---|---|
| **Projects** | What is there? Shown as a deck, a grid or a list. Grid cards show a live miniature of the project page |
| **A project** | Where does it stand, and what comes next? Also a calendar of the last 28 days with the details of each day, its files, as a tree or treemap, and its diagrams |
| **Activity** | Where did the time and tokens go? |
| **Time and tasks** | What do Timewarrior and Taskwarrior hold? |

The plus button copies the command that reopens an agent's latest session, or a request for a status update. The focus switch keeps agent updates quiet. With focus off, point at it to open the list of updates; the list closes when you leave it. Also with focus off, point at "In the queue" on the home page to see your open tasks drift past.

Press `/` or `Cmd+K` (`Ctrl+K`) to search pages, projects, tasks and sessions. Inside a project, search also finds its files by name.

## Try it

You need Python 3.8 or newer. There is nothing else to install.

```sh
git clone https://github.com/sharduldhaul/Overture.git
cd Overture
python3 -m overture --demo   # made-up projects
```

## Use it with your projects

```sh
python3 -m overture init     # writes ~/.config/overture/config.json from your agent logs
python3 -m overture          # opens http://localhost:4664
```

`init` lists the git repositories your agents have worked in. Edit the file to add objectives and match tasks and time. Changes apply on the next refresh. See [config.example.json](config.example.json).

| Setting | Meaning |
|---|---|
| `agents` | Folders where each agent keeps its data. List several if you use more than one profile. |
| `paths` | Folders that belong to the project. The longest match wins. |
| `repos` | Git repositories to show. Default: every entry in `paths` that is a repository. |
| `tasks` | Taskwarrior rules. A task matches a rule when its project and all listed tags match. |
| `time` | Timewarrior tag sets. An interval counts once, for the first project with a set that fully matches. |
| `effect` | `sparkles` (default) or `lamp`, shown behind the project's name. |
| `diagrams` | Folder for new diagrams. Default: `docs/diagram`. |

### Diagrams

The Design tab has [Excalidraw](https://excalidraw.com) built in. Choose **New diagram**, type a name and draw. Overture saves as you go, to `docs/diagram` in that project. It also finds `.excalidraw` files anywhere else in the project; hover over one to see its folder.

### Uploads

Drop files into a folder in the Files tab, or choose **Upload** there. In the Design tab, **Upload a file** adds Excalidraw files and pictures to the diagram folder. An upload always adds a new file. If the name is taken, **Keep both** adds yours under a numbered name. The limit is 200 MB per file. Hidden folders, `.git` and folders of generated files do not accept uploads.

### Next step and blockers

Put a `STATUS.md` in a project folder ([template](STATUS.template.md)) and ask your agents to keep it current. Overture shows the first open item under `Next` and `Blockers`. Without that file, the next step is the most urgent Taskwarrior task.

## What it reads

| Source | Used for |
|---|---|
| `~/.claude/projects` | Sessions, branches, models, tokens |
| `~/.codex/sessions` | Sessions, models, tokens |
| `~/.gemini/antigravity-cli` | Prompts, folders, steps. No token counts |
| Taskwarrior, Timewarrior | Open tasks, tracked hours |
| git | Branches, commits, uncommitted files |
| Project folders | `STATUS.md`, file sizes, previews, diagrams |

A source you don't use can be missing. The page says so and shows the rest.

A "step" is one model response, one typed prompt, or for Codex one token report, so compare step counts within an agent, not between agents.

## Privacy

- Overture never changes your agent logs, tasks or time data. In your projects it writes the diagrams you draw or edit in it and the files you upload. An upload never replaces a file.
- File previews are read-only, and files that usually hold passwords or keys are not opened.
- It makes no requests to other sites and answers only on `127.0.0.1`. Search runs in your browser, and project miniatures are drawn there.
- Its index, `~/.local/share/overture/index.db`, holds token counts and the first 240 characters of each prompt. Only your user account can read it. Delete it at any time; it is rebuilt from the logs that still exist.

## Limits

- Agent log formats are undocumented and can change without notice.
- It is developed and used on macOS.

## Development

```sh
python3 -m unittest discover tests   # service tests

cd web
npm install
npm run dev      # live interface, using data from a running `python3 -m overture`
npm run build    # writes overture/static; commit it with your change
```

Decisions about how Overture is built are recorded in [docs/arch](docs/arch), and [docs/architecture.md](docs/architecture.md) shows the system in two C4 diagrams.

## Credits

Several effects are adapted from [Inspira UI](https://inspira-ui.com) (MIT, [notice](web/src/components/INSPIRA-UI-LICENSE)). The cube with eyes, the scattering dots and the task stack are original versions of ideas from [Bencho](https://bencho.dev). Diagrams use [Excalidraw](https://github.com/excalidraw/excalidraw) (MIT), previews use [highlight.js](https://highlightjs.org) (BSD-3-Clause), [Marked](https://marked.js.org) (MIT) and [DOMPurify](https://github.com/cure53/DOMPurify) (Apache-2.0 or MPL-2.0). Charts use [D3.js](https://d3js.org) (ISC). The typeface is [Geist](https://vercel.com/font) (SIL Open Font License).

## License

[MIT](LICENSE)
