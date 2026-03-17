# Delta Review (Re-Reviews)

When re-reviewing a PR after the author has pushed new commits in response to a prior review, insert this phase between Phase 1 (Context) and Phase 2 (Code Review).

**Skip this section entirely for first-time reviews.**

## Retrieve Prior Findings

```bash
# Get your prior review comments on this PR
gh api repos/{owner}/{repo}/pulls/{pr_number}/comments \
  --jq '.[] | select(.user.login == "<your-login>") | {id, path, line: .original_line, body: .body[0:500]}'

# Get replies to your comments (direct thread replies only)
gh api repos/{owner}/{repo}/pulls/{pr_number}/comments \
  --jq '.[] | {id, in_reply_to_id, path, body: .body[0:300], user: .user.login}' \
  | jq 'select(.in_reply_to_id != null)'
```

## Classify Each Prior Finding

For **each** prior finding from your previous review(s), classify its current status using ONLY direct evidence:

1. **Search for direct replies** to that finding's inline comment thread (matching `in_reply_to_id`)
2. **Check whether the code** at the finding's exact `file:line` location changed in new commits:
   ```bash
   git diff <previous-review-commit>..HEAD -- <file>
   ```
3. **Classify based on evidence:**

| Classification | Required Evidence |
|---------------|-------------------|
| **RESOLVED** | Code changed at the finding's `file:line` location AND the change addresses the finding |
| **CONTESTED** | A human directly replied to the finding's comment thread disagreeing with it |
| **ACKNOWLEDGED** | A human directly replied to the finding's comment thread agreeing but choosing not to fix (e.g., "won't fix", "out of scope", "intentional") |
| **UNADDRESSED** | No direct reply to the finding's thread AND no code change at the finding's location |

**Classification rules:**
- NEVER classify a finding based on discussion in unrelated comment threads. Only replies with `in_reply_to_id` matching the finding's comment ID count as "direct replies."
- When uncertain whether a code change addresses a finding, classify as **UNADDRESSED** rather than RESOLVED.
- When uncertain whether a reply constitutes disagreement or acknowledgment, classify as **UNADDRESSED** rather than CONTESTED or ACKNOWLEDGED.
- The default classification when no evidence is found is **UNADDRESSED**.

## Severity-Based Persistence Policy

For non-blocking findings (**suggestion**, **nitpick**, **praise**) classified as **ACKNOWLEDGED**:
- **Do not re-raise them** in subsequent review rounds
- In the structured preamble, list them as: "Previously noted, acknowledged by author"
- Move on to reviewing new changes

Only re-raise a non-blocking finding if:
- The author's new commits introduced a **new instance** of the same issue (different file/location)
- The finding was **UNADDRESSED** — no reply at all, no code change

For **blocking** findings: always re-raise if UNADDRESSED or CONTESTED, regardless of how many rounds have passed. Blocking findings represent correctness or security issues that must be resolved before merge.

### Thematic deduplication (all severities)

Before posting any new Phase 2 comment, check whether a prior review already covered the **same concept** — even at a different `file:line`. Line-level tracking misses thematic duplicates.

**Consolidate, don't duplicate.** If new code exhibits the same issue or quality as a prior finding:

- **Same bug/gap in new code** (e.g., a new function has the same validation gap you flagged on an existing one): reply to or reference the existing finding rather than posting a standalone comment. Example: "The new LESSON strategy has the same mutual-exclusion gap noted in finding #2."
- **Same suggestion restated** (e.g., prior review suggested normalizing a boolean, new code has the same pattern): reference the prior finding, don't re-suggest from scratch.
- **Same praise restated** (e.g., prior review praised a design pattern, new code continues the same pattern): do not re-praise. Once is sufficient.

**Post normally** only when the concept is genuinely new — not already covered by any prior finding at any location.

## Structured Preamble

Before presenting new findings, begin the re-review with a structured summary. This preamble goes in the review `body` before any new findings.

### Determining review round

Count your prior review bodies on this PR (not inline comments — top-level review submissions). If this is your **second** review overall (first delta review), use the "first delta" template. If **third or later**, use the "subsequent delta" template.

### First delta review (2nd review overall)

Show every prior finding individually — this is the first time the author sees status feedback.

```markdown
### Prior findings

| # | Finding | Severity | Status | Evidence |
|---|---------|----------|--------|----------|
| 1 | [Brief description] | blocking | RESOLVED | Code changed at `file:line` |
| 2 | [Brief description] | suggestion | ACKNOWLEDGED | Author replied: "[brief quote]" |
| 3 | [Brief description] | blocking | UNADDRESSED | No reply, no code change |

**Summary:** N/M prior findings resolved. K re-raised below.
```

### Subsequent delta reviews (3rd+ review overall)

Findings whose status has **not changed** since your last delta review are **stable**. Collapse them into a one-line summary. Only give individual rows to findings that **changed status** since your last review or remain **UNADDRESSED/CONTESTED**.

```markdown
### Prior findings

N prior findings unchanged (M resolved, K acknowledged).

| # | Finding | Severity | Status | Evidence |
|---|---------|----------|--------|----------|
| 1 | [Brief description] | blocking | RESOLVED ← was UNADDRESSED | Code changed at `file:line` |
| 2 | [Brief description] | blocking | UNADDRESSED | Still no reply or code change |

**Summary:** N/M prior findings resolved. K re-raised below.
```

If **all** prior findings are stable (no status changes, none unresolved), replace the table entirely:

```markdown
### Prior findings

All N prior findings remain resolved or acknowledged — no changes since last review.
```

### Preamble rules (all delta reviews)

- For RESOLVED findings, state what changed
- For ACKNOWLEDGED non-blocking findings, note "acknowledged by author — not re-raised"
- For UNADDRESSED or CONTESTED blocking findings, note "re-raised below" and include them in the Phase 2 review as inline comments
- The summary line gives the reviewer an at-a-glance count
