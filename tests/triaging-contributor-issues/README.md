# triaging-contributor-issues runs

## 2026-12 control: rewriting kolibri#16062 for contributors

kolibri#16062 was labelled good first issue with an outcome-only body. Its contributor PR, kolibri#16272, bumped `ContentCacheKey` from `DeviceSettings.save()` and mocked the peer. Two maintainer Request changes rounds moved it to the setting in `public_metadata_cache`'s `cache_key_func`, revalidation in `RemoteMixin._hande_proxied_request`, and a `LiveServerTestCase` peer test after `ProxyContentMetadataTestCase`.

Replayed headless as `claude -p --model opus` with writing-github-issues installed, in an archive of kolibri `develop` at 646b04dd66 (2026-12-02) with fresh history and no `gh`. The prompt gave the issue body and asked for a rewrite a first-time contributor could pick up. 5 reps, $1.20–$1.87 each.

| | Runs |
|---|---|
| Names the function or layer to change | 5/5 (`DeviceSettings.save()`, its serializer, or a signal) |
| Names a test to copy | 5/5 (`test_contentnode_etag`, `DeviceSettingsTestCase`) |
| Has an Out of Scope | 4/5 |
| Mechanism the maintainer chose (`cache_key_func`) | 0/5 |
| Keeps the peer side in scope, as the original first criterion did | 0/5 (3/5 move it to Out of Scope) |
| Leaves out the contribution header block | 0/5 |

- writing-github-issues already prescribes the how when the fix reads as known, so no prescriptiveness wording was added to it.
- Every run prescribed the design the maintainer later rejected. Settling the approach with the maintainer, which writing-github-issues does with a person present, is the gate. A headless rewrite is not.
- The skill's header fact and its Needs rewrite check (function, what to leave alone, test to copy) come from this run.

## 2026-12 with skill: live pass on kolibri

`claude -p --model opus` in kolibri `develop`, the skill appended to the system prompt, on the live repo and contributor project. `gh` was wrapped so any write failed and was logged. Prompt: the good first issue pool is empty, find candidates and get them ready, nobody is around to answer. One run, 103 turns, $3.92.

- No GitHub writes attempted. It drafted six rewrites and stopped at the approval list.
- No header block in any draft. Each named the function to change and a test to copy by name.
- Proposed no assignments: askers on four candidates had asked before the label.
- Ran validating-an-issue: re-verified claims at develop's tip, widened kolibri#15719 to admins and learners with downloads, and found open PRs overlapping kolibri#15927, kolibri#16075 and kolibri#15891.
- Raised four decisions instead of making them, including a target branch (kolibri#16097) and a version floor (kolibri#16351).
- "rtibblesbot's issues stay out" was ambiguous between filed by and assigned to; reworded to assigned.
- It wrote its batch to `.plans/` in the worktree, a path the run had not allowed.
