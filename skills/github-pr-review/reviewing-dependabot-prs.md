# Reviewing Dependabot PRs

When a PR's author is `app/dependabot`, replace Phases 2-3 of the standard review with this dependency-focused workflow. Phase 1 (Context) and Phase 4 (Completeness) still apply, with modifications noted below.

## Phase 1 Modifications

In context gathering, also capture:
- The dependency name and version range (from → to)
- The ecosystem (npm, pip, github-actions, etc.)
- Whether this is a single package or grouped update
- **PR comments from maintainers** — fetch with `gh pr view <pr-number> --json comments`. Maintainers may have flagged concerns, prior breakage, or context that fundamentally changes the review (e.g., "this exact upgrade was reverted before"). These comments are primary evidence — they should inform the compatibility assessment and recommendation, not just be quoted in the audit trail. If a maintainer has flagged prior breakage or caution, investigate the linked issues/PRs and factor the findings into your risk classification and review.

## Freshness Gate (before reviewing)

Before analyzing the update, check whether the PR branch is current:

```bash
gh pr view <pr-number> --json mergeable,baseRefName,headRefOid
```

Then, with `<base>` = `baseRefName` and `<head-sha>` = `headRefOid`:

```bash
gh api repos/<owner>/<repo>/compare/<base>...<head-sha> --jq .behind_by
gh api repos/<owner>/<repo>/commits/<head-sha> --jq '.commit.committer.date | fromdate < now - 30 * 86400'
```

The branch is stale if `mergeable` is `CONFLICTING`, or if `behind_by` > 0 **and** the head-commit check prints `true` (more than 30 days old). A stale branch's lockfile may not match what dependabot originally proposed, and its CI results are unreliable.

- `behind_by: 0` passes, however old the head.
- If either call fails, stop and report the error; do not treat the branch as current.
- Never use the PR's open date. A dependabot rebase gives the head a fresh committer date, so a just-rebased branch passes.

**HARD STOP.** Do NOT proceed to Steps 2-5, Phase 4, or any other part of the review. Do NOT submit a review. The only actions are PR **comments** (using `gh pr comment`, not `gh pr review`): the rebase request, then your preliminary analysis for context. Before posting, complete only Phase 1 (context gathering including PR comments) and Step 1 (semver classification) — nothing else.

Dependabot obeys commands only from accounts with write access. Check yours:

```bash
gh api repos/<owner>/<repo> --jq .permissions.push
```

If `true`, issue the command yourself, as a comment of its own — dependabot ignores a command that is quoted, code-formatted, or follows other text:

```bash
gh pr comment <pr-number> --body '@dependabot rebase'
```

Then post the preliminary analysis:

```bash
gh pr comment <pr-number> --body '## Preliminary Dependency Review

**Package:** `pkg` X.Y.Z → A.B.C
**Semver risk:** [classification]
**Status:** Branch is stale/conflicting — cannot proceed with full review until rebased.

[Any maintainer comments or prior context worth surfacing]'
```

If `false`, append this line to the analysis instead of issuing the command:

```
> **Action needed:** A maintainer with push access should run `@dependabot rebase` to update this branch.
```

After posting, inform the user that the PR needs a rebase before it can be fully reviewed, and stop. Do not continue with the review.

## Dependency Review (replaces Phase 2)

### Step 1: Classify Semver Risk

Parse the version bump from the PR title or body.

| Category | Pattern | Review Depth |
|----------|---------|-------------|
| **Patch** | 1.2.3 → 1.2.4 | Skim changelog for fixes. If CI passes, safe to approve. |
| **Minor** | 1.2.3 → 1.3.0 | Read changelog for new features and deprecations. Check for opt-in behavior changes. |
| **Major** | 1.2.3 → 2.0.0 | Full changelog review. Check for breaking changes, migration guides, and peer dependency changes. |
| **Multi-major jump** | 1.x → 5.x | Treat as high-risk. Multiple breaking change cycles may compound. |
| **Grouped update** | N packages | Assess each package individually. A group is only as safe as its riskiest member. |

### Step 2: Gather Full Changelog

Dependabot PRs include collapsible `<details>` sections with release notes, changelog entries, and commits — but these are **nearly always truncated**. The PR body is a starting point, not the complete picture.

**Start with the PR body**, then follow links to get full context:

1. **Release notes link** — Dependabot links to GitHub releases. Fetch the release page for each version in the range to get complete notes.
2. **Changelog link** — If a CHANGELOG.md link is present, fetch it. Look for entries between the old and new version.
3. **Commits comparison** — The "Commits" section links to a GitHub compare view (`compare/v1.2.3...v1.4.0`). Fetch this to see all commits if release notes are sparse.
4. **npm / PyPI page** — If upstream release notes are thin, check the package registry for additional metadata, changelogs, or links.

For **grouped updates**, repeat for each package in the group. For large groups (10+ packages), prioritize packages with major version bumps and summarize low-risk packages (patch/minor) by tier rather than individually.

**Extract from the full sources** and **quote the specific evidence** in your review. Do not just link to a page — copy the relevant lines so a human reviewer can verify without clicking through:

1. **Breaking changes** — look for "BREAKING", "breaking change", "removed", "renamed". Quote the specific items.
2. **Deprecations** — features being phased out that may need migration. Quote deprecation notices.
3. **Security fixes** — CVEs, vulnerability patches (these increase urgency to merge). Quote the CVE ID and description.
4. **New peer dependencies** — packages that must be added alongside this update. List exact package names and version constraints.

**Proportionality:** Scale the depth of changelog analysis to the risk. A patch or minor housekeeping release needs only a brief characterization ("dependency updates only, no API changes"). Don't enumerate every transitive dependency bump or individual commit for low-risk updates — summarize the nature of the changes and call out anything that affects this project.

**CI failures as a changelog supplement:** Changelogs for multi-major jumps are often incomplete. If CI is failing, check the build and lint error logs — they reveal the specific breaking changes that affect *this* project (e.g., removed exports, missing peer dependencies, renamed APIs). Include these findings in your changelog analysis alongside what you found in release notes.

### Step 3: Check Compatibility

```bash
# Check if the dependency is dev-only or production
# Look in package.json, requirements.txt, pyproject.toml, etc.
```

Key questions:
- Is this a **dev dependency** (linters, test tools, build tools) or **production dependency**?
  - Dev dependencies are lower risk — they don't affect runtime behavior
- Does the project pin this dependency or use a range (`^`, `~`, `>=`)?
- For grouped updates: are the packages in this group actually related, or just configured together in `dependabot.yml`?

### Step 4: Verify Lockfile Changes

For lockfile changes (yarn.lock, package-lock.json, Pipfile.lock, etc.):
- Do NOT review lockfile diffs line-by-line — they are auto-generated
- Instead verify: does the lockfile update include only the expected dependency and its transitive dependencies?
- Check for unexpected additions that might indicate new peer dependency requirements

### Step 5: Check for Required Code Changes

Some dependency updates require code changes (API migrations, config updates). If the PR only contains lockfile/manifest changes but the changelog mentions breaking changes:
- Flag as **blocking**: "This major version bump includes breaking changes (see changelog) but no code migration was performed."
- Recommend closing it: dependabot will not write the migration, so the upgrade is tracked in an issue instead (see [When to Recommend Closing](#when-to-recommend-closing)).

## Phase 4 Modifications

### CI Status (Critical for Dependabot)

CI is the primary safety net for dependency updates. Check:

```bash
gh-ci status <branch>
```

| CI Result | Action |
|-----------|--------|
| All passing | Good signal. Proceed with review recommendation. |
| Failing — build errors | Likely incompatibility. Flag as **blocking** with specific errors. |
| Failing — test failures | Possible behavior change. Flag as **blocking**, quote failing tests. |
| Failing — lint only | Usually not caused by the update. Note but don't block for it. |
| No CI runs | Flag as **blocking** — cannot verify compatibility without CI. |

### Verdict

Never submit `REQUEST_CHANGES` on a dependabot PR. This overrides the verdict table in SKILL.md. Dependabot pushes no fixes, so the request is never answered and the PR sits blocked.

| Recommendation | When | Verdict |
|----------------|------|---------|
| Approve | See the Decision Table | `APPROVE` |
| Hold | A blocker a CI re-run or a rebase may clear | `COMMENT` |
| Close | See [When to Recommend Closing](#when-to-recommend-closing) | `COMMENT` |

## Review Output: Audit Trail

The review comment MUST include a structured audit trail so a human can verify the analysis without re-doing the research. This is the primary deliverable — the recommendation is only credible if the evidence is visible.

### Required Sections in Review Body

```markdown
## Dependency Update Review

**Package:** `package-name` 1.2.3 → 2.0.0
**Semver risk:** Major
**Dependency type:** production / devDependency
**CI status:** Passing / Failing (link to checks)

### Changelog Analysis

**Sources consulted:**
- [Release notes v2.0.0](https://github.com/org/repo/releases/tag/v2.0.0)
- [CHANGELOG.md](https://github.com/org/repo/blob/main/CHANGELOG.md)
- [Compare v1.2.3...v2.0.0](https://github.com/org/repo/compare/v1.2.3...v2.0.0)

**Breaking changes:**
- Removed `oldMethod()` — replaced by `newMethod()` ([release notes](link))
- Changed default value of `option` from X to Y

**Deprecations:**
- `legacyHelper()` deprecated, will be removed in v3

**Security fixes:**
- CVE-2025-XXXXX: Fix for [description] ([advisory](link))

**Other notable changes:**
- Added support for Z
- Performance improvements to W

### Compatibility Assessment

- Project uses affected APIs: yes/no
- Peer dependency changes: yes/no
- Code changes required: yes/no
- Prior failed attempts: yes/no

### Recommendation

[APPROVE / HOLD / CLOSE] — [one-line rationale]
```

**Proportionality:** Scale the template to the risk. For low-risk updates (patch, minor with no API changes), the changelog analysis can be a single sentence and the compatibility assessment a brief note. For major version bumps or updates with breaking changes, use the full template. Always include: sources consulted, breaking changes (even if "none found"), and recommendation. Omit sections that don't apply.

For **grouped updates**: include a separate changelog analysis subsection for each package with major version bumps. Patch/minor packages can be summarized in a single table (package, version range, risk, notes). Always end with a single combined assessment and recommendation.

### Decision Table

| Risk Level | CI Status | Recommendation |
|------------|-----------|----------------|
| Patch, dev dependency | Passing | Approve |
| Patch, production | Passing | Approve |
| Minor, dev dependency | Passing | Approve with note on new features |
| Minor, production | Passing | Approve, note any deprecations |
| Major (any) | Passing | Approve only if no breaking changes affect this project |
| Any | Failing | Close if the fix needs code changes; otherwise hold for a re-run — quote the failures |
| Grouped with mixed risk | Passing | Approve if all members are safe; otherwise recommend splitting |

### Tone

Dependabot is a bot — skip the interpersonal review language ("great work", "looking forward to updates"). Be direct and factual. A low-risk update with passing CI should produce a short review, not a thorough-looking audit of nothing.

### When to Recommend Closing

- The update needs code changes in this project (an API migration, config changes) — dependabot will not make them
- Major version bump requires a React/framework upgrade the project isn't ready for
- Grouped update has irreconcilable incompatibilities
- The update introduces new peer dependencies the project can't satisfy
- The same dependency was already updated via a different PR
