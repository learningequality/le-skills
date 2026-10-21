# Installed under real Pi and Codex binaries

`@mariozechner/pi-coding-agent` 0.73.1 and `@openai/codex` 0.160.1, temp `HOME`, after `scripts/install-agents.sh --no-fetch`. No model call: Pi's `DefaultResourceLoader` and `codex debug prompt-input` show what each harness loads.

## Skills

- Pi: 20 skills, `diagnostics: []`, gate extension loaded.
- Codex: 19 skills; `reflecting-on-practice` is omitted by `allow_implicit_invocation: false`, as intended.
- Codex names each one `le-skills:<name>`: it prefixes a skill with the `name` in the nearest `.claude-plugin/plugin.json` above the symlink target. A copied skill with no manifest above it keeps its bare name. The README gives the Codex invocation as `$le-skills:reflecting-on-practice`.

## Gate

The body denied by `test-vale-rules.sh` ("invented PR section" plus "unchanged-note"), real `vale`:

| Entry point | Result |
|---|---|
| Claude payload, `CLAUDE_PLUGIN_ROOT` set | deny |
| Codex payload, command read from the installed `~/.codex/hooks.json` | deny |
| Pi `tool_call` handler from the loaded extension | `{ block: true }` |

## Helpers

Each `~/.local/bin` wrapper run with `PATH` limited to `~/.local/bin` and system dirs: all start, and `gh-list-issue-templates`, `gh-get-pr-template` and `gh-label-list` return this repo's data.

## Pi package

`@earendil-works/pi-coding-agent` 1.3.0, temp `HOME`, a clone with `npm install --omit=dev --omit=peer` run in it (what `pi install git:` does), then `pi install <clone>`:

- `DefaultResourceLoader`: both `pi/*.js` extensions loaded, no errors; 20 skills, `diagnostics: []`.
- `PATH` starts with the clone's `scripts/`, one entry after a second `reload()`.
- Pi's bash tool resolves `gh-ci` and `drive-browser.py` to the clone's `scripts/`.
