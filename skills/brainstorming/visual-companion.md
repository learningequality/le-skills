# Visual Companion — Pending Redesign

The browser-based visual companion (a bespoke Node server that served agent-written HTML mockups and recorded in-browser selections) has been **retired**. It duplicated a browser engine already maintained in `le-skills:driving-a-browser` and assumed greenfield mockups.

**Do not look for a server to start — there isn't one.** Brainstorm in text until the redesign lands.

## Intended redesign

Tracked as a follow-up spec (`.specs/<date>-visual-companion-redesign-design.md`). Target shape:

- **Sandbox-first discovery.** Before mocking anything, scan the repo for an existing prototyping surface — Storybook (`.storybook/`, `*.stories.*`), a component explorer / pattern-library route, a `sandbox/` or `playground/` app, a design-system demo. If one exists and the question is about real UI, build the prototype *there*, reusing real components and styles. Sandbox-grounded prototypes are more telling than greenfield mockups and are often easier to produce.
- **Single browser engine.** Render and capture via `le-skills:driving-a-browser` (`drive-browser.py` — open, screenshot, resize, a11y). The model reads screenshots and presents options to the user in the terminal. No parallel server.
- **Fallback.** Lightweight mockups only for abstract visuals (architecture diagrams) or genuinely greenfield UI with no components to lean on.
