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

## Mistral Vibe and Antigravity CLI (agy)

`mistral-vibe` 3.0.1, agy 1.2.14 and `codex-cli` 0.163.0, temp `HOME`s unless noted.

### Plugin manifest

- Vibe, `inspect_plugin` and `NativePluginResolver` on `~/.vibe/plugins/le-skills` symlinked to a clone: loads with the root `plugin.json`, 20 skills as `le_skills:<name>`. Without it Vibe falls back to `.claude-plugin/plugin.json` and rejects the plugin: "version must be a semantic version" (`26.10.21.0`). The same version in the root `plugin.json` passes.
- agy: `agy plugin validate` and `agy plugin install` accept the root `plugin.json` and report 21 skills (20 `SKILL.md`s in the copy). `install` copies the clone, `.git` included.
- Codex: `codex debug prompt-input` lists the same `le-skills:<name>` skills with and without the root `plugin.json`.

### Skills

- Vibe `SkillManager` after `install-agents.sh --no-fetch`: 20 bare-name skills from `~/.agents/skills`. With the plugin also installed, each skill appears under both names.
- Vibe, the same live session as the gate row below: lists all four `writing-*` skills by bare name, and `command -v gh-ci` resolves to the `~/.local/bin` wrapper.
- agy, real `HOME`, scratch workspace with `.agents/skills/<name>` symlinks into the clone: `agy -p` lists all four `writing-*` skills. The global `~/.gemini/antigravity-cli/skills` links were not run live.

### Gate

The body denied in [Gate](#gate), real `vale`:

| Entry point | Result |
|---|---|
| Vibe: `load_hooks_from_fs` on the installer's `~/.vibe/hooks.toml` block, command run with a `file_system.bash` payload | `{"decision":"deny"}` with both Vale messages |
| Vibe: the block's `match` | selects `file_system.bash` and `process.start`, not `file_system.write_file` |
| agy: `agy -p`, real `HOME`, scratch workspace `.agents/hooks.json` holding the installer's entry | `tool call denied by pre-tool hook` with both Vale messages, seen by the model |
| Vibe: `vibe --prompt-file`, temp `HOME` after `install-agents.sh --no-fetch`, Claude Sonnet 4.6 through an `api_style = "anthropic"` provider | the bash call is denied with both Vale messages, seen by the model |

Vibe parses a Claude plugin's `hooks/hooks.json` but never runs plugin hooks, so the installer registers the gate in `~/.vibe/hooks.toml`. Payload shapes: Vibe's from `mistralai_vibe_local_harness/vibe/_foreign_hooks.py`, confirmed by the live session; agy's from a logging hook in a live run. Both treat empty stdout as allow, which the live agy run confirmed even though agy's docs mark `decision` as required.
