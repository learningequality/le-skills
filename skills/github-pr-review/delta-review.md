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

## Structured Preamble

Before presenting new findings, begin the re-review with a structured summary of all prior findings and their current status. This preamble goes in the review `body` before any new findings.

**Template:**

```markdown
## Prior Finding Status

| # | Finding | Severity | Status | Evidence |
|---|---------|----------|--------|----------|
| 1 | [Brief description] | blocking | RESOLVED | Code changed at `file:line` |
| 2 | [Brief description] | suggestion | ACKNOWLEDGED | Author replied: "[brief quote]" |
| 3 | [Brief description] | blocking | UNADDRESSED | No reply, no code change |

**Summary:** N/M prior findings resolved. K re-raised below.
```

Rules:
- List **every** prior finding, not just unresolved ones
- For RESOLVED findings, state what changed
- For ACKNOWLEDGED non-blocking findings, note "acknowledged by author — not re-raised"
- For UNADDRESSED or CONTESTED blocking findings, note "re-raised below" and include them in the Phase 2 review as inline comments
- The summary line gives the reviewer an at-a-glance count
