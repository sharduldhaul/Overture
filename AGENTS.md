# Overture

Read [STATUS.md](STATUS.md) first. When you finish a session, update its Next and Blockers sections.

## Architecture decisions

- Decisions live in `doc/arch/adr-NNN.md`, in [Michael Nygard's format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): Title, Context, Decision, Status, Consequences.
- Write a new ADR whenever a change affects structure, dependencies, interfaces or how things are built. Number it next in sequence and never reuse a number.
- Use full sentences in paragraphs, one or two pages at most. Context states facts neutrally. Decision says "We will ...". Consequences lists the good, the bad and the neutral.
- To reverse a decision, write a new ADR and mark the old one "Superseded by ADR N". Keep the old file.

## Working here

- The Python service in `overture/` uses the standard library only and supports Python 3.8.
- The interface source is in `web/`. After changing it, run `npm run build` there and commit `overture/static` too.
- Never write to agent logs, Taskwarrior, Timewarrior or the user's repositories.
- This repository is public. Use made-up projects in tests, examples and screenshots.
- Tests: `python3 -m unittest discover tests`
