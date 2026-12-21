---
name: triaging-sentry-issues
description: Use when triaging Sentry errors for Learning Equality projects (Studio, Kolibri, Kolibri Data Portal) — finding the most frequent or widespread production errors, following a STUDIO-XXX short ID or sentry.io/issues link from a GitHub issue, pulling a stack trace, breadcrumbs, request or attachments for an event, splitting an issue that lumps unrelated errors, or checking whether a release introduced a regression.
---

# Triaging Sentry Issues

## Overview

Read-only triage of the `learningequality` Sentry org over the REST API. Findings go to GitHub through the writing-github-issues skill; the agent never writes to Sentry.

## Setup

- Token: `SENTRY_AUTH_TOKEN`, exported in the user's shell profile, scopes `org:read`, `project:read`, `event:read`. The token never goes in chat. If it is unset, ask whether the user belongs to the `learningequality` Sentry org:
  - Yes: they create one at https://sentry.io/settings/account/api/auth-tokens/, export it, and restart the session.
  - No, or the API answers 401 or 403: skip every Sentry call. Work from what the GitHub issue quotes (short IDs, stack traces, messages) and the code, and list the Sentry figures a maintainer would need to supply (events, users, environments, release).
- Every call is `curl -sSG -H "Authorization: Bearer $SENTRY_AUTH_TOKEN" "https://sentry.io/api/0/<path>" --data-urlencode "<param>" ... | jq`. Below, `GET <path>` plus params means that command. `field=`, `project=` and `environment=` repeat, once per value.
- Discover is `organizations/learningequality/events/` and `events-stats/`, always with `dataset=errors`; without it Sentry rejects the call.
- Discover returns at most `per_page=100` rows; more exist when the `Link` response header (`curl -i`) has `rel="next"; results="true"`; fetch them with that entry's `cursor=`.
- Event data covers ~90 days. An issue's `firstSeen` can be years older.
- Source not checked out: `gh api 'repos/learningequality/<repo>/contents/<path>?ref=<sha>' --jq .content | base64 -d`.

## 0. Pick project and environment

1. `GET organizations/learningequality/projects/` and match the user's name to a slug. A product can span several projects (a frontend and a backend); repeat `project=` to query them together.
2. Production is every environment whose name doesn't contain `dev`, `unstable`, `hotfixes`, `staging` or `ephemeral`. Every production query carries this filter, which also drops events with no environment tag:

   ```
   query=!environment:*dev* !environment:*unstable* !environment:*hotfixes* !environment:*staging* !environment:*ephemeral*
   ```

3. Add `field=environment` to any Discover query to see where events come from. Ask the user whether an environment counts only when a finding appears in one production environment and no other.
4. Non-Discover endpoints (`tags/`, `events/latest/`) take no query filter: repeat `environment=` for each production environment the issue fires in, from Discover `query=issue:<SHORT-ID>` plus the filter, `field=environment`.
5. No rows: widen to `statsPeriod=90d`. Still silent: check whether Sentry is receiving anything, which tells "no errors" from "SDK not reporting": `GET organizations/learningequality/stats_v2/` with `project=<id>`, `statsPeriod=90d`, `interval=1d`, `field=sum(quantity)`, `groupBy=outcome`, `category=error`, then `jq '[.groups[] | {outcome: .by.outcome, total: .totals["sum(quantity)"]}]'`.

The `release` tag is a commit SHA in some projects and a version string (sometimes empty, sometimes unchanged across deploys) in others. When it doesn't change on deploy, the `server_name` tag (Kubernetes pod name) carries the ReplicaSet hash: a new hash marks a deploy. Cronjob and job pods get a new name per run and flood `field=server_name` rows; restrict to the Deployment's environment and group pods by hash. Frontend and worker Deployments can roll out hours apart.

## 1. Rank by volume

Use Discover. The issues endpoint's `count`, `userCount` and `sort=freq` ignore `statsPeriod`, so it cannot rank what is prevalent now.

```bash
curl -sSG -H "Authorization: Bearer $SENTRY_AUTH_TOKEN" \
  "https://sentry.io/api/0/organizations/learningequality/events/" \
  --data-urlencode dataset=errors --data-urlencode project=<id> --data-urlencode statsPeriod=14d \
  --data-urlencode 'query=!environment:*dev* !environment:*unstable* !environment:*hotfixes* !environment:*staging* !environment:*ephemeral*' \
  --data-urlencode field=issue --data-urlencode 'field=any(title)' --data-urlencode 'field=count()' \
  --data-urlencode 'field=count_unique(user)' --data-urlencode 'field=count_unique(title)' \
  --data-urlencode 'sort=-count()' --data-urlencode per_page=25 \
| jq -r '.data[] | [.issue, ."issue.id", ."count()", ."count_unique(user)", ."count_unique(title)", ."any(title)"] | @tsv'
```

- Rows carry the short ID (`issue`) and group id (`issue.id`).
- Don't add `event.type:error`: it drops `logging.error` message events.
- `field=title` would split each issue into one row per title; `any(title)` doesn't.
- `sort=-count_unique(user)` for users affected. If the question could mean either, report both orders where their top entries differ (one user can produce the most events).
- `count_unique(title)` above 1: `any(title)` may not describe most events. Split (step 5) before quoting the title or diagnosing.
- Discover includes resolved and ignored issues. Status and lifetime `lastSeen`: `GET organizations/learningequality/shortids/<SHORT-ID>/`, then `jq '{groupId, status: .group.status, lastSeen: .group.lastSeen}'`. Group id to short ID: `GET organizations/learningequality/issues/<groupId>/` → `.shortId`.
- Before calling an issue widespread, check for bursts: `query=issue:<SHORT-ID>` with `field=user.display` (or `field=environment`, `field=server_name` where events carry no users), `field=count()`, `field=min(timestamp)`, `field=max(timestamp)`. A few users or one server producing most events in minutes is a burst.
- `count_unique(user)` of 0 means events carry no user, not that nobody was affected.
- Issues whose stacks fail at the same frame or call the same abort are one bug split by capture site; report them as one.
- Several issues firing across servers or environments in the same minutes are one infrastructure incident; report them as one. A daily `events-stats` view (step 8) shows whether it recurs on a schedule.

## 2. GitHub-linked issues

GitHub issue bodies reference Sentry by short ID (project slug uppercased, e.g. `KOLIBRI-BACKEND-2XB`) and by `sentry.io/.../issues/<groupId>` URLs in several historical formats. `gh search` is too fuzzy for short IDs. Join every issue body against every Sentry issue firing in the last 90 days (the deletion horizon); `p` is the short-ID prefix, a non-capturing alternation for several projects (`KOLIBRI-(?:BACKEND|FRONTEND)`). Add cursors until a page comes back with fewer than 100 rows; `sort=-issue.id` keeps pages from overlapping:

```bash
jq -rn --arg p <PREFIX> \
  --slurpfile gh <(gh issue list -R learningequality/<repo> --state all --limit 10000 --json number,state,title,body) \
  --slurpfile fire <(for c in 0:0:0 0:100:0 0:200:0; do curl -sSG -H "Authorization: Bearer $SENTRY_AUTH_TOKEN" \
    "https://sentry.io/api/0/organizations/learningequality/events/" \
    --data-urlencode dataset=errors --data-urlencode project=<id> --data-urlencode statsPeriod=90d \
    --data-urlencode 'query=!environment:*dev* !environment:*unstable* !environment:*hotfixes* !environment:*staging* !environment:*ephemeral*' \
    --data-urlencode field=issue --data-urlencode 'field=count()' \
    --data-urlencode 'field=count_unique(user)' --data-urlencode 'field=max(timestamp)' \
    --data-urlencode sort=-issue.id --data-urlencode per_page=100 --data-urlencode cursor=$c; done) '
  ($fire | map(.data[]) | map({(.issue): ., (."issue.id" | tostring): .}) | add) as $f
  | $gh[0][] | (.body // "") as $b
  | ([$b | scan("\\b\($p)-[0-9A-Z]+")] + [$b | scan("sentry\\.io/[^\\s)]*issues/([0-9]+)") | .[0]] | unique) as $refs
  | select($refs != [])
  | [.number, .state, ($refs | join(" ")),
     ([$refs[] | $f[.] // empty | "\(.issue) \(."count()")ev \(."count_unique(user)")u \(."max(timestamp)"[:10])"] | unique | join(", "))]
  | @tsv'
```

- Columns: GitHub issue, state, Sentry refs, firing matches. Flag CLOSED rows with a match.
- A group with no events for ~90 days is deleted: `shortids/` and `issues/<groupId>/` return "The requested resource does not exist". It stopped for at least 90 days, so "never stopped" can't be shown for it.
- A recurrence after deletion gets a new short ID, so the join misses it, for closed issues and for open issues whose refs are all deleted. For each firing issue from step 1 (`statsPeriod=90d`), search GitHub for its exception type or message: `gh issue list -R learningequality/<repo> --state all --search '<ExceptionType> in:title,body' --json number,state,title`.
- Don't look referenced IDs up with Discover `issue:[A,B]`: one deleted ID fails the whole query.
- Check matches for bursts (step 1); one account can produce hundreds of events.

## 3. Distribution

`GET organizations/learningequality/issues/<groupId>/tags/` with the production `environment=` values (step 0) and `statsPeriod=14d`: browser, os, url, release, handled, `server_name`. `jq '.[] | {key, top: [.topValues[] | {value, count}]}'`.

## 4. Event detail

`GET organizations/learningequality/issues/<groupId>/events/latest/` with the production `environment=` values, or a specific event: `GET projects/learningequality/<slug>/events/<eventId>/`. In a project holding both frontend and backend, the event's `.platform` (`javascript` or `python`) tells them apart; Discover's `platform` field comes back empty. Read `.entries[]` by `.type`:

- `exception`: `.data.values[]` has `.type`, `.value`, `.mechanism.handled`/`.type`, `.stacktrace.frames` (oldest first). Frame `.context` is `[[lineno, code], ...]`; `.vars` holds locals.
- `breadcrumbs`: the last HTTP breadcrumb often carries the external URL and status.
- `message`: `logging.error` events have no stack; grep the code for the message.
- `request` (backend): url, method, headers, cookie names. POST bodies are scrubbed.
- Top-level `.context` holds `captureException(..., extra={...})` data.

In-app frames, top first, with the failing line. Bind the frame before indexing `.context`:

```bash
jq '.entries[] | select(.type=="exception") | .data.values[]
    | {type, value, frames: [.stacktrace.frames | reverse | .[] | select(.inApp) as $f
        | "\($f.filename):\($f.lineNo) \($f.function)  \(first(($f.context // [])[] | select(.[0] == $f.lineNo) | .[1]) // "")"]}'
```

- Sentry SDK wrapper frames (`src/helpers.ts` `sentryWrapped`) are marked `inApp`; skip them. A `sentryWrapped` culprit says nothing about the cause.
- The filter prints only the failing line; dump `$f.context` whole for surrounding code. Drop `select(.inApp)` to see library frames such as axios's `dispatchRequest`, or when it returns no frames (the error is inside a dependency such as KDS, or the project marks its own code `inApp: false`).
- `handled: true` with mechanism `generic` means our code called `captureException`; the stack shows where the error was raised (e.g. an axios abort), not the capture site.

## 5. Bundled issues

Split: Discover with `query=issue:<SHORT-ID>`, `field=title`, `field=count()`, `sort=-count()`. Narrow with filters such as `!message:"Network Error"`. For event ids to drill into, add `title:"..."` to the query and use `field=id`, `field=timestamp`.

## 6. Attachments

`GET projects/learningequality/<slug>/events/<eventId>/attachments/`, then `.../attachments/<id>/?download=1` with `curl -L` (it 302-redirects).

## 7. Frontend to backend

A frontend event reporting a 500 has a backend event with the same URL in `transaction`. Discover with `start`/`end` at ±5 minutes of the frontend timestamp and `field=transaction`, `field=title`, `field=id`.

## 8. New errors and release regressions

"New since X" without a release: Discover `field=issue` over the recent window, then the same issues over the baseline window (`start`/`end`, `query=issue:[...]`; safe here because every ID is firing). An issue with no baseline events is new only if its `firstSeen` (from `shortids/`) is inside the recent window; otherwise it is sporadic. Then apply items 4–6 below.

For a release:

1. Find the cut-over: Discover `field=environment`, `field=release`, `field=count()`, `field=count_unique(issue)`, `field=min(timestamp)`, `field=max(timestamp)`, `statsPeriod=90d` (shorter periods truncate the old release's window). The releases list has no deploy records. If the release tag never changes, use `server_name` hashes (step 0).
2. Compare fixed windows, not release tags: stale browser tabs keep reporting the old release for about a day after a deploy. Baseline is the 7 days before the cut-over, not the old release's whole life.
3. Daily counts, overall or per issue:

   ```bash
   curl -sSG -H "Authorization: Bearer $SENTRY_AUTH_TOKEN" \
     "https://sentry.io/api/0/organizations/learningequality/events-stats/" \
     --data-urlencode dataset=errors --data-urlencode project=<id> --data-urlencode statsPeriod=30d \
     --data-urlencode interval=1d --data-urlencode 'yAxis=count()' \
     --data-urlencode 'query=!environment:*dev* !environment:*unstable* !environment:*hotfixes* !environment:*staging* !environment:*ephemeral* issue:<SHORT-ID>' \
   | jq -r '.data[] | [(.[0] | todate[:10]), .[1][0].count] | @tsv'
   ```

   The current day has no bucket; its absence is not zero. Per-issue counts for both windows: Discover `field=issue`, `field=count()`, `field=max(timestamp)` with `start`/`end`. An issue that stopped before the cut-over was not fixed by the deploy.
4. Remove bursts (step 1) from each riser before comparing.
5. Without an environment filter, check whether the error hit other environments in the same minutes. If it did, it is an infrastructure incident.
6. There is no transaction data, so no traffic denominator. After removing bursts, compare each issue's share of total errors.
7. A regression needs a new or rising issue whose in-app frames touch code changed between the releases: `gh api repos/learningequality/<repo>/compare/<old>...<new>`.

## Handing off to GitHub

**REQUIRED SUB-SKILL:** Use writing-github-issues for the issue itself.

- Sentry evidence is a table: short ID linked to `https://learningequality.sentry.io/issues/<groupId>/`, events, users, under a stated window and environment ("Production, 14 days to 2026-09-24").
- Updating an existing issue: replace deleted Sentry references (step 2) with the issues firing now.
- Cite code by permalink with a line range at a SHA: the event's release when it is a SHA (code as it ran in production), else `git rev-parse upstream/<target-branch>`. Check the lines with `git show <sha>:<path>`; the local checkout can differ.
- Scale the proposed fix to the error's volume and harm. Offer the minimal option (e.g. lower the log level) alongside any larger change.
- Print a handoff line for the user to link in Sentry's issue sidebar (GitHub → Link): `<SHORT-ID> -> <sentry url> -> learningequality/<repo>#N`.
- Next run, confirm the link: `GET organizations/learningequality/issues/<groupId>/integrations/` → `.[] | select(.provider.key == "github") | .externalIssues`.
- Fix PRs and commits say `Fixes <SHORT-ID>`; the integration links the PR and resolves the issue on release.
- Never request `event:write` or send PUT/POST/DELETE to Sentry. `event:write` also allows resolve, assign and delete.

## Data handling

- `user.display`, `user` tags and cookies hold real emails and identifiers. Never put them in GitHub; report counts ("37 users").
- Titles, `transaction` and breadcrumbs can embed signed storage URLs and tokens in the path (password-reset links). Strip query strings and replace token segments with `<token>` before quoting.
- A finding that looks like a security vulnerability goes to the user privately. Never write its details into a public issue or any other channel.
