# Overture

Read [STATUS.md](STATUS.md) first. When you finish a session, update its Next and Blockers sections.

Follow [docs/guidelines.md](docs/guidelines.md) for design, documents and privacy.

## Architecture

- [docs/architecture.md](docs/architecture.md) shows the system with the first two C4 levels. Update it and its diagrams when a container or an external system changes.
- Diagrams are `.excalidraw` files in `docs/diagram`. Create and check them with the Excalidraw CLI (`npx excalidraw` in `web/`), then run `npm run diagrams` to export them.

## Architecture decisions

- Decisions live in `docs/arch/adr-NNN.md`, in [Michael Nygard's format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): Title, Context, Decision, Status, Consequences.
- Write a new ADR whenever a change affects structure, dependencies, interfaces or how things are built. Number it next in sequence and never reuse a number.
- Use full sentences in paragraphs, one or two pages at most. Context states facts neutrally. Decision says "We will ...". Consequences lists the good, the bad and the neutral.
- To reverse a decision, write a new ADR and mark the old one "Superseded by ADR N". Keep the old file.

## Working here

- The Python service in `overture/` uses the standard library only and supports Python 3.8.
- The interface source is in `web/`. After changing it, run `npm run build` there and commit `overture/static` too.
- Never write to agent logs, Taskwarrior or Timewarrior. In the user's projects, write only through two functions in `overture/files.py`: `save_diagram` for `.excalidraw` files (ADR 9) and `upload` for new files (ADR 11). An upload never replaces a file.
- This repository is public. Use made-up projects in tests, examples and screenshots. `python3 tools/check_private.py` finds names from your own config; run `git config core.hooksPath tools/hooks` once to check before every push.
- Tests: `python3 -m unittest discover tests`
