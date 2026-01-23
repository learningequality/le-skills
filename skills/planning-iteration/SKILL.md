---
name: planning-iteration
description: Use when starting an iteration (sprint) to visualize issue dependencies as a Gantt-style markdown table, identify parallel work tracks, and detect potential missing dependencies via semantic analysis
---

# Planning Iteration

Visualize iteration work as a Gantt-style table showing dependencies, parallel tracks, and potential gaps.

## Scripts

Located at `{PLUGIN_ROOT}/scripts/`:

| Script | Purpose |
|--------|---------|
| `gh-plan-iteration --start-date DATE --weeks N <issues...>` | Fetches issues, builds schedule, outputs JSON to stdout |
| `gh-format-iteration-table <plan.json>` | Writes Markdown table to `/tmp/iteration-schedule.md`, prints path |
| `gh-set-issue-complexity <issue> <complexity>` | Updates an issue's body with complexity value |
| `gh-add-blocked-by <issue> <blocker>` | Adds a blocked-by dependency to an issue |
| `gh-add-sub-issue <parent> <child>` | Makes child a sub-issue of parent |
| `gh-set-issue-type <issue> <type>` | Sets the GitHub issue type |

## Issue Reference Formats

All scripts accept flexible issue references:
- `#123` or `123` - current repo
- `repo#123` - same org, different repo
- `owner/repo#123` - fully qualified

## Workflow

### 1. Gather Input

Ask user for:
1. Issue references (can be parent issues with sub-issues, individual issues, or a mix)
2. Start date (default: next Tuesday, YYYY-MM-DD)
3. Duration in weeks (default: 2)

### 2. Fetch Issues

```bash
{PLUGIN_ROOT}/scripts/gh-plan-iteration --start-date 2026-01-27 --weeks 2 \
  kolibri-design-system#1195 kolibri#13436 kolibri#13437 > /tmp/iteration-plan.json
```

**Then use the Read tool to read `/tmp/iteration-plan.json`.** Do NOT try to parse/transform with jq in bash - it fails on escaping. Just read the file and process it yourself.

**DO NOT display the schedule yet.** The dependency graph may be incomplete.

### 3. Analyze for Missing Dependencies (Claude's Job - DO THIS FIRST)

**This must happen BEFORE displaying the schedule.** If dependencies are wrong, the topological sort is wrong, and the schedule is meaningless.

Read each issue's body from the `issues` field. Look for semantic relationships that should be dependencies but aren't:

**What to look for:**
- Issue B describes work that clearly builds on Issue A's deliverables, but B doesn't list A as a blocker
- Issue mentions using/consuming something that another issue creates (APIs, components, data models)
- Implementation details that reference concepts from other issues

**How to analyze:**
1. For each issue, read its body and understand what it creates/produces
2. For each issue, identify what inputs/dependencies it needs
3. Check if those dependencies are in the blocked_by list
4. If not, flag as potential missing dependency

**Example analysis:**
> Looking at kolibri#14101 "Implement Frontend Pieces for Activating and Ending Pre-Post Tests":
> The body describes "START and END PRE/POST TEST buttons" that must call API endpoints.
> kolibri#14100 "Add API endpoints for activating/closing quizzes" creates those endpoints.
> Checking #14101's blocked_by... it's empty. This is a missing dependency.

### 4. Confirm Dependencies with User

Present findings and ask user to confirm:

```
⚠️ Potential missing dependencies found:

• kolibri#14101 "Implement Frontend..." should probably depend on kolibri#14100 "Add API endpoints..."
  Reason: Frontend buttons call activate_test/close_test endpoints that #14100 creates.

Should I add these dependencies? (This will update the GitHub issues)
```

If user confirms, add dependencies:
```bash
{PLUGIN_ROOT}/scripts/gh-add-blocked-by kolibri#14101 kolibri#14100
```

Then **re-fetch** the issues to get updated blocked_by lists:
```bash
{PLUGIN_ROOT}/scripts/gh-plan-iteration --start-date 2026-01-27 --weeks 2 \
  kolibri-design-system#1195 kolibri#13436 kolibri#13437 > /tmp/iteration-plan.json
```

### 5. Handle Missing Complexity

Check `schedule.warnings.missing_complexity`. For each issue listed:

1. **Ask the user** what complexity it should be (High=3 days, Medium=2, Low=1)
2. **Update the GitHub issue** with their answer:
   ```bash
   {PLUGIN_ROOT}/scripts/gh-set-issue-complexity kolibri#14099 medium
   ```
3. **Re-run** the plan script to get updated schedule

**Do not assume complexity values - always ask the user.**

### 6. Display Final Schedule

Only now, with correct dependencies and complexity, generate the schedule:

```bash
{PLUGIN_ROOT}/scripts/gh-format-iteration-table /tmp/iteration-plan.json
```

This writes a Markdown table with clickable issue links to `/tmp/iteration-schedule.md`. Tell the user the file path so they can open it in VS Code or a markdown viewer to see the rendered table with working links.

### 7. Report Warnings

If `schedule.warnings.overflow` is non-empty:
```
⚠️ These issues extend past the iteration end:
• kolibri#14105 - scheduled to end after iteration

Consider: reducing scope, extending iteration, or parallelizing work.
```

## Example Session

```
User: /plan-iteration kolibri#13436

Claude: What issues should I include?

User: kolibri-design-system#1195, kolibri#13436, kolibri#13437

Claude: Start date? (default: next Tuesday)

User: 2026-01-27

Claude: Duration in weeks? (default: 2)

User: 2

Claude: [Fetches issues - does NOT display schedule yet]

Found 16 issues. Analyzing dependencies first...

Reading issue bodies to check for missing dependencies:

• kolibri#14101 "Implement Frontend Pieces" describes buttons that call
  activate_test/close_test endpoints. These are created by kolibri#14100
  "Add API endpoints for activating/closing quizzes". But #14101's
  blocked_by is empty.

⚠️ Potential missing dependency:
• kolibri#14101 should depend on kolibri#14100
  Reason: Frontend buttons call API endpoints that #14100 creates.

Should I add this dependency?

User: Yes

Claude: [Adds dependency, re-fetches issues]

Now checking complexity...
3 issues are missing complexity:
- kolibri#14099 "Set Up Pre-Post Test Status Data Architecture"
- kolibri#14100 "Add API endpoints for activating/closing quizzes"
- kolibri#14101 "Implement Frontend Pieces for Pre-Post Tests"

What complexity for each? (High=3d, Medium=2d, Low=1d)

User: Medium, Medium, High

Claude: [Updates issues, re-runs plan]

Final schedule with correct dependencies:

| Issue | Track | Tue 1/27 | Wed 1/28 | ... |
|-------|-------|----------|----------|-----|
| kolibri#14099 Set Up Pre-Post... | 🔵 | ████ | ████ | ... |
| kolibri#14100 Add API endpoints... | 🔵 |  |  | ████ | ████ | ... |
| kolibri#14101 Implement Frontend... | 🔵 |  |  |  |  | ████ | ████ | ████ |

No overflow warnings - work completes within the iteration.
```

## Common Issues

| Problem | Solution |
|---------|----------|
| `gh` command not found | Install GitHub CLI |
| Permission denied on scripts | `chmod +x {PLUGIN_ROOT}/scripts/gh-*` |
| "No sub-issues found" | Issue may not have sub-issues - it will be included directly |
| Circular dependency error | Check blocked_by relationships for cycles |

## Red Flags

- **Displaying schedule before checking dependencies** - The whole point is to catch missing dependencies; schedule is meaningless without correct graph
- **Assuming complexity** - Always ask the user
- **Pattern matching instead of reading** - Actually understand what each issue does
- **Not updating GitHub issues** - After user confirms, update the actual issues
