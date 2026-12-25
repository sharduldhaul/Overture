# Guidelines

How Overture should look, behave and be built. Add to this file as decisions are made.

## Design

- **Minimal.** Each page answers one question and holds only what it needs for that.
- **Judge every change as the person using it.** The common action should take the fewest steps.
- **Black for the most part, with blood red.** Red marks the thing that matters now: the selection, the running item, the next action.
- **Two themes.** Dark is the default. Write each colour as `light-dark(light, dark)`, and check new screens in both.
- **One hue in charts.** Use brightness, position and labels to tell things apart.
- **Slow and calm motion.** Backgrounds drift slowly behind frosted glass. Ripples travel outward and fade; they never bounce back.
- **Nothing may lag.** The mouse pointer is a plain arrow image set in CSS: white, and red over links. It keeps one angle. The pointer, typing and scrolling respond at once. Animate around them.
- **Sound for each kind of action,** quiet and short, with a switch that turns it off everywhere.
- **Everything works with a keyboard, on a phone and with reduced motion.** Whatever appears on hover also appears on focus.
- **Say what happened in words.** Colour and sound only support the message.

### Where the ideas come from

| Idea | Used for |
|---|---|
| [Inspira UI](https://inspira-ui.com) Fey cards, flip card, direction-aware hover | Project deck and grid |
| Inspira UI video text, neural background, ripple | Home page |
| "upload progress" by aadi | A picture develops from a dithered print while it uploads |
| Inspira UI sparkles, lamp, screw text | Project names |
| Inspira UI stars | Activity page |
| Inspira UI interactive hover button, ripple button | Buttons and switches |
| Inspira UI file tree, file upload | Files tab. File upload is also in the Design tab |
| Inspira UI halo search | Search in the header |
| Inspira UI morphing tabs | Page tabs in the header |
| Inspira UI marquee | Open tasks on the home page |
| Inspira UI link preview | Miniature of the project page on grid cards |
| Inspira UI spring calendar | Timeline tab of a project |
| [Bencho](https://bencho.dev) eye tracker, particles, toast stack, sounds | Home page, task piles, sounds |

## Charts and diagrams

- Draw every chart with D3.js.
- Draw every diagram with Excalidraw. Agents use the Excalidraw CLI.
- Describe architecture with the first two levels of the C4 model: system context and containers.
- Give every C4 diagram a title and a key. Give every box a name, a type and a short description, and every arrow a verb.
- Diagrams live in `docs/diagram` unless someone moves them.

## Documents

- `docs/architecture.md` describes the system as it is now.
- `docs/arch/adr-NNN.md` records each architectural decision, in Michael Nygard's format. Never delete an old one.
- `STATUS.md` holds the objective, the next step and the blockers.

## Privacy

- This repository is public. Projects can be confidential.
- Never put a real project, person, path, prompt or screenshot in the repository. Use the made-up projects from `python3 -m overture --demo`.
- Real data stays in the config file and the index, both outside the repository.
- The app makes no requests to other sites. Fonts, editor and sounds are all served locally. Search and the project miniatures run in the browser.
- Overture reads projects. It writes the diagrams a person draws and the files a person uploads. An upload adds a new file and never replaces one.
