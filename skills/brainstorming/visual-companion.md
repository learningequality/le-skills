# Visual Companion

Browser-based visual support for brainstorming, built entirely on `le-skills:driving-a-browser`. The point is to prototype in **real in-repo surfaces with real components** — sandbox-grounded prototypes are more telling than greenfield mockups, and often easier to produce. No bespoke server.

## When to use (decide per question)

The test: **would the user understand this better by seeing it than reading it?**

- **Browser** — mockups, layouts, visual comparisons, design polish, spatial relationships.
- **Terminal** — requirements, conceptual A/B/C choices, tradeoff lists, scope decisions.

A question *about* a UI topic is not automatically a visual question ("what should this wizard do?" is conceptual; "which of these wizard layouts?" is visual).

## Establishing the prototyping surface

Detection is **LE-aware-primary with a generic fallback** — high hit-rate in LE repos, still portable elsewhere.

1. Find/launch a dev server: `drive-browser.py detect-servers`; if none, start one (check `Makefile`/`package.json`/`docker-compose.yml`).
2. Pick the surface for what's being prototyped:
   - **KDS component** → render as a live example in the KDS `docs/` showcase (`DocsExample.vue` and friends).
   - **Existing app (Kolibri) UI** → navigate the running dev server to the real route.
   - **Greenfield / new UI** → add a **scratch route/component** in the running app, built from real components/styles.
   - **Other repos** → a Storybook / styleguide / live-example docs site if present; otherwise a scratch route in the running dev server.
3. **Never keyword-match "sandbox".** `packages/kolibri-sandbox` is a content runtime (H5P/SCORM/xAPI iframes), not a UI surface. Detect *component-showcase* surfaces (live component examples, Storybook, styleguide), not the literal string.

## Interactive loop (human present)

1. Establish the surface; build the prototype reusing real components/styles (or the scratch route for greenfield).
2. **Render headful** — `drive-browser.py start --session brainstorm --headful`, then `open` the surface URL. The **user watches live**. The agent also takes a `screenshot` (and checks console output) to verify its own work — reading the image, not just capturing it.
3. **Iterate** — the user reacts in the terminal; edit the prototype/scratch route, reload (`open` the same URL), repeat. Use `record`/replay to demonstrate a flow.
4. **Teardown** — remove any scratch route/component, `stop` the session; leave the repo clean (`git status` should show no throwaway code).

## Autonomous loop (no human present)

Screenshots serve two purposes; the first is unconditional.

1. Establish the surface; build the prototype as above.
2. **Render headless, screenshot, and read the screenshots yourself.** Even with no human watching, looking at the rendered prototype grounds your reasoning — you're a multimodal model, and seeing the result catches layout/render issues that reasoning over code alone misses. Same self-verification `driving-a-browser` requires after any UI change.
3. **If a delivery channel exists** (`IMGUR_CLIENT_ID` set AND an issue/PR to post to): `upload-to-imgur` the screenshots and post them (`gh issue comment` / `gh pr comment`) for async human feedback.
4. **If not:** continue — the screenshots still informed your own work; note that human visual feedback couldn't be delivered.
5. Teardown as above.

## Edge cases

- **No dev server and none startable** → fall back to textual; report why.
- **Remote/displayless interactive session** (headful can't open) → degrade to screenshot-and-send in the terminal, else textual.
- **No `IMGUR_CLIENT_ID` / no issue/PR in autonomous mode** → still render + screenshot for your own self-verification; skip only the upload/post.
- **Scratch-route cleanup is mandatory** — never leave throwaway routes/components committed or lingering.

## Disciplines — the two most-skipped steps

**Scratch-route cleanup (HARD REQUIREMENT).** If you added a scratch route/component, remove it and stop the session before you finish — `git status` must show no throwaway code. It is the last step of the loop, which is exactly where it gets dropped.

| Thought | Reality |
|---------|---------|
| "I'll leave it, the user might iterate" | Ask first; the default is remove. Lingering scratch code is a mess for the reviewer. |
| "I'll clean it up later" | Later doesn't come. Clean up now, before you report done. |
| "It's harmless, just a demo route" | It ships in the diff and confuses review. Remove it. |

**Read your own screenshots (unconditional).** Capturing is not verifying. After every screenshot, read the image — even autonomously with no human watching.

| Thought | Reality |
|---------|---------|
| "The code looks right, I don't need to look" | That's the exact failure mode — render/layout bugs hide behind correct-looking code. |
| "No human is watching, so the screenshot has no value" | It grounds YOUR reasoning; that value is unconditional. |

See `le-skills:driving-a-browser` for all browser commands (sessions, screenshot, resize, a11y, record, `upload-to-imgur`).
