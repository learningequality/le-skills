# Planning Iteration Skill Design

## Overview

A skill for visualizing iteration work as a Gantt-style markdown table, showing issue dependencies, parallel work tracks, and detecting potential missing dependencies.

## Input

**Invocation:**
- `/plan-iteration 123 456 789` - specific issue numbers
- `/plan-iteration 100` - parent issue (expands to sub-issues)
- `/plan-iteration` - interactive mode (prompts for issues)

**Configuration prompts:**
1. "What is the start date of the iteration?" (default: next Tuesday)
2. "How many weeks is this iteration?" (default: 2)

**Data sources:**
- GitHub Issues (via API)
- "Blocked by" relationships (GitHub's native feature)
- Complexity field in issue body: `Complexity: high|medium|low`

## Output

**Markdown table with:**
- Rows: Issues
- Columns: Working days with actual dates (Tue 1/21, Wed 1/22, etc.)
- Track markers: Emoji (🔵, 🟢, 🟡, 🔴) for parallel work streams
- Fill: `████` for scheduled work days

**Example:**
```
| Issue | Track | Tue 1/21 | Wed 1/22 | Thu 1/23 | Fri 1/24 | Mon 1/27 |
|-------|-------|----------|----------|----------|----------|----------|
| #120 Auth backend | 🔵 | ████ | ████ | ████ |  |  |
| #121 DB schema | 🟢 | ████ | ████ |  |  |  |
| #123 Login page | 🔵 |  |  |  | ████ | ████ |
| #125 Tests | 🟡 |  |  |  |  | ████ |
```

**Additional output:**
- Missing dependency warnings (from keyword analysis)
- Overflow warnings (issues extending past iteration end)

## Complexity Mapping

| Complexity | Duration |
|------------|----------|
| High | 3 working days |
| Medium | 2 working days |
| Low | 1 working day |

If complexity not found in issue body, prompt user.

## Scripts

All deterministic operations are handled by scripts in `{PLUGIN_ROOT}/scripts/`:

### `gh-get-issue-details <issue-numbers...>`

Fetches issue data from GitHub API.

**Output (JSON):**
```json
{
  "123": {
    "title": "Add login page",
    "complexity": "medium",
    "blocked_by": [120, 121],
    "body": "Full issue body text..."
  }
}
```

### `gh-expand-sub-issues <issue-number>`

Given a parent issue, returns all sub-issue numbers.

**Output:** Space-separated issue numbers, e.g., `120 121 123 125`

### `gh-build-iteration-schedule`

Takes issue JSON + configuration, outputs scheduled table data.

**Input (stdin):** JSON from `gh-get-issue-details`

**Arguments:**
- `--start-date YYYY-MM-DD`
- `--weeks N`

**Processing:**
1. Parse complexity from body (high=3, medium=2, low=1)
2. Build dependency graph from blocked_by relationships
3. Topological sort
4. Assign start/end days based on dependencies
5. Assign parallel track markers (greedy algorithm)
6. Detect overflows

**Output (JSON):**
```json
{
  "columns": ["Tue 1/21", "Wed 1/22", "Thu 1/23", ...],
  "rows": [
    {
      "issue": 120,
      "title": "Auth backend",
      "track": "🔵",
      "start_day": 0,
      "end_day": 2,
      "overflow": false
    }
  ],
  "warnings": {
    "missing_complexity": [125],
    "overflow": []
  }
}
```

## Claude's Responsibilities

Non-deterministic work that requires understanding:

1. **Prompt for missing inputs** - issues, start date, duration, missing complexity
2. **Keyword analysis** - scan issue content for potential missing dependencies
3. **Format output** - render the markdown table from script JSON
4. **Explain warnings** - present missing dependency and overflow warnings in human terms

## Keyword Analysis

Claude scans issue titles and bodies for semantic relationships:

- If issue B mentions concepts that issue A implements, but B doesn't depend on A, flag it
- Example: #123 "Login page" mentions "authentication" but doesn't depend on #120 "Auth backend"

**Output format:**
```
⚠️ Potential missing dependencies:

• #123 "Login page" mentions "authentication" but doesn't depend on #120 "Auth backend"
• #125 "User tests" mentions "user table" but doesn't depend on #121 "DB schema"

Review these and add blocked-by relationships if needed.
```

## Workflow

1. Parse arguments (or prompt if none)
2. Expand sub-issues if single parent given (`gh-expand-sub-issues`)
3. Prompt for start date and duration
4. Fetch issue data (`gh-get-issue-details`)
5. Handle missing complexity (prompt user)
6. Build schedule (`gh-build-iteration-schedule`)
7. Keyword analysis (Claude)
8. Display: table + warnings

## File Structure

```
le-skills/
  scripts/
    gh-get-issue-details
    gh-expand-sub-issues
    gh-build-iteration-schedule
  skills/
    planning-iteration/
      SKILL.md
```

## SKILL.md Frontmatter

```yaml
---
name: planning-iteration
description: Use when starting an iteration to visualize issue dependencies as a Gantt-style table, identify parallel work tracks, and detect potential missing dependencies via keyword analysis
---
```
