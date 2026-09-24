# triaging-sentry-issues baseline (no skill, opus, 2026-09-24)

Knowledge-only runs: no token in the sandbox, so agents wrote the commands they would run.

## Scenario A: rank top 10 prod issues over 14d, drill into #1

- Ranked with `/organizations/{org}/issues/?sort=user&statsPeriod=14d` and read `count`/`userCount` as 14-day figures.
- Assumed environment `production` (did list environments first).
- No check for bundled issues.

## Scenario B: GitHub-linked Sentry issues, file + link a new one

- Found refs via `gh issue list --search 'sentry in:body,comments'`, then one `gh issue view` per hit.
- Picked candidates with issues endpoint `sort=freq`.
- Requested `event:write` and PUT the integration link itself.
- Issue body reported lifetime `count`/`userCount` as recent volume.
- No `Fixes <SHORT-ID>` guidance; no redaction of user emails or signed URLs.

## Scenario C: release regression + split bundled STUDIO-4ZK

- Filtered `environment=production` (Studio's is `master`).
- `query=event.type:error` (drops `logging.error` message events).
- Normalized against `event.type:transaction` counts (none exist).
- Mapped releases via `/releases/` `lastDeploy` (no deploys recorded).
- Did check user spread and rollout noise.

## GREEN (skill loaded, same prompts)

- A: Discover ranking, `master`, `!event.type:transaction`, no `field=title`, bundling check.
- B: no `event:write`, handoff line, Discover counts with window, email omitted, signed-URL query stripped, `Fixes STUDIO-XXX`.
- C: releases mapped via Discover min/max, share of errors, `user.display` breakdown read but not reported.
- Gaps fixed after: short-ID/group-id both ways, `.platform` for frontend/backend, env filter in step 8, sort by users, `--limit`.

## Live runs (token set, 5 opus agents)

Discovery:
- Kolibri: found both projects; ~85 environments, one per hosted server, none "production"; used Discover by environment to find live ones; asked the right question.
- "KDP": mapped to `kolibri-data-portal-backend`; took `prod*` envs; release tag constant, so found deploys from `server_name` ReplicaSet hashes.

Skill defects found and fixed:
- `firstSeen` clamp claim false (groups date to 2019).
- Release tag is a version string outside Studio.
- `issue:[A,B]` fails whole query if any group is deleted; most GitHub-linked groups are (no events for 90d). Step 2 now joins against firing issues.
- Link regex missed `sentry.io/learningequality/studio/issues/<id>` (187 → 207 referencing issues).
- No titles in ranking; `any(title)` fixes it and `issue.id` comes free.
- Step 8: 90d period, fixed windows (stale tabs report old release ~1 day), `events-stats` for daily rates, remove bursts first.
- `integrations/` returns an array per provider.
- Tokens in URL paths (password reset) not covered by redaction rule.
- Retest after step 0 added: `telemetry` (unlisted; `prod`/`production`/`Production`) and Kolibri "new this week" both discovered correctly and asked the right question. Added: widen to 90d, `stats_v2` outcomes for silent projects, `!has:environment`, "new since" recipe without a release.
- Per-project layout table removed in favour of a name rule: production excludes `*dev*`, `*unstable*`, `*hotfixes*`, `*staging*`, `*ephemeral*`. Wildcard `!environment:` filters verified across 5 projects; `tags/` and `events/latest/` accept repeated `environment=`.
- Studio-specific facts removed (placeholders, generic short-ID prefix). Rerun of 4 live scenarios (Studio ranking, Studio GitHub-linked, Kolibri new errors, KDP deploy): all correct, no skill command failed. Added: burst check in step 1, no-user projects, shared-root-cause grouping, 90d paged join with `sort=-issue.id`, title search for re-grouped recurrences, cronjob `server_name` caveat.
- Verified directly: issues endpoint with `statsPeriod=14d` returned 90-day counts (STUDIO-HJM 2079 vs Discover 296).
