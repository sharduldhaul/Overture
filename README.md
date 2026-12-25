# Overture

One local page showing every project, which coding agents touched it, and what happened last.

![The Overture home page](doc/overture.png)

| Page | Question it answers |
|---|---|
| **Projects** | What is there? Shown as a deck, a grid or a list |
| **A project** | Where does it stand, and what comes next? |
| **Activity** | Where did the time and tokens go? |
| **Time and tasks** | What do Timewarrior and Taskwarrior hold? |

The plus button copies the command that reopens an agent's latest session, or a request for a status update. The focus switch keeps agent updates quiet until you want them.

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
| `hld` | A design drawing: `.excalidraw`, `.svg` or `.png`. Default: a file named `hld` in `doc/arch`, `docs/arch`, `doc`, `docs` or the top folder. |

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

A source you don't use can be missing. The page says so and shows the rest.

A "step" is one model response, one typed prompt, or for Codex one token report, so compare step counts within an agent, not between agents.

## Privacy

- Overture never writes to your agent logs, tasks, time data or repositories.
- It makes no network requests and answers only on `127.0.0.1`.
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

Decisions about how Overture is built are recorded in [doc/arch](doc/arch).

## Credits

Several effects are adapted from [Inspira UI](https://inspira-ui.com) (MIT, [notice](web/src/components/INSPIRA-UI-LICENSE)). The cube with eyes, the scattering dots and the task stack are original versions of ideas from [Bencho](https://bencho.dev). Charts use [D3.js](https://d3js.org) (ISC). The typeface is [Geist](https://vercel.com/font) (SIL Open Font License).

## License

[MIT](LICENSE)
