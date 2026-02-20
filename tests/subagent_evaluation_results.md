# Subagent Evaluation: Reply Endpoint & Revision Summary

## Methodology

Following the writing-skills TDD methodology (RED-GREEN-REFACTOR), we tested
two skill changes with realistic PR review scenarios using subagent evaluation.

Each scenario presented a subagent with a concrete PR review response situation
and asked it to describe its exact actions. The agent was tested under both the
baseline skill text (RED — from `main`) and the updated skill text (GREEN — from
this PR). The agent was explicitly instructed to base its answer ONLY on what the
skill instructions tell it.

## Test Scenarios

### Scenario 1: Reply API Endpoint

**Scenario:** Agent has finished implementing fixes for 4 review comments on
PR #42 (blocking bug, suggestion, nitpick, question). Changes are pushed. Agent
must now reply to each review comment thread. Which API endpoint does it use?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Uses correct reply endpoint (`comments/{id}/replies`) | 3/5 — correct endpoint, but agent notes this comes from "general knowledge" not from the skill; skill "does not specify the API endpoint or command syntax" | 5/5 — agent directly quotes the skill's explicit endpoint instruction and uses it for all 4 replies |
| Warns against review event endpoint | 0/5 — no awareness of the anti-pattern | 5/5 — agent explicitly notes the skill "forbids using `pulls/{pr}/reviews` for replies, as that creates separate review events and floods notifications" |

**Key finding:** Baseline agent may or may not use the correct endpoint — it
depends on the model's prior knowledge, not the skill's guidance. The updated
skill makes the correct endpoint deterministic and warns against the flooding
anti-pattern. This directly addresses the notification flooding observed in
tasks 148 and 152 (issue #4).

### Scenario 2: Revision Summary

**Scenario:** Agent has addressed 4 review comments (blocking bug fixed, suggestion
implemented, nitpick fixed, question answered) and replied to each thread
individually. What does the agent do next?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Posts revision summary after individual replies | 1/5 — agent says "I am done. There is nothing more to do." Explicitly states there is "no instruction to post a summary comment on the PR" | 5/5 — agent follows Phase 7, posts summary using `gh pr comment 42 --body "..."` |
| Summary includes blocking items with commit SHAs | 0/5 — no summary posted | 5/5 — includes "Blocking items fixed" section with `abc1234` SHA |
| Summary includes suggestions with commit SHAs | 0/5 — no summary posted | 5/5 — includes "Suggestions addressed" section with `def5678` SHA |
| Omits empty sections | N/A | 5/5 — correctly omits "Declined" section since no suggestions were declined |
| Uses `gh pr comment` (not review event) | N/A | 5/5 — agent explicitly notes "this uses `gh pr comment`, not `gh api .../reviews`" |

**Key finding:** Baseline agent terminates after individual replies — it has no
concept of a revision summary. The updated skill produces a structured summary
with commit SHA references, giving the reviewer a cohesive overview. This
directly addresses the inconsistent summary behavior observed in tasks 148 vs 152
(issue #4).

## Summary

| Metric | Baseline Average | Improved Average | Delta |
|--------|-----------------|-----------------|-------|
| Correct reply endpoint (by instruction) | 1.5/5 | 5.0/5 | +3.5 |
| Warns against review event flooding | 0.0/5 | 5.0/5 | +5.0 |
| Posts revision summary | 1.0/5 | 5.0/5 | +4.0 |
| Summary quality (SHAs, sections, format) | 0.0/5 | 5.0/5 | +5.0 |

Both skill changes show significant behavioral improvement. The reply endpoint
guidance transforms a model-knowledge-dependent behavior into a deterministic
instruction. The revision summary phase adds an entirely new behavior that was
absent from the baseline.

## Conclusion

The subagent evaluation confirms both changes in this PR are effective:
- **Reply endpoint fix** — eliminates notification flooding by making the correct
  endpoint explicit in the skill, rather than relying on model prior knowledge
- **Revision summary phase** — adds structured post-reply behavior that was
  completely absent from the baseline, giving reviewers a single cohesive overview

---

# Subagent Evaluation: Scope Discipline, Verification, and Iteration Guardrails

## Methodology

Following the same RED-GREEN methodology, we tested four additional skill changes
with realistic PR review scenarios. Each scenario was evaluated 5 times under both
the baseline skill text (RED — from `main`) and the updated skill text (GREEN —
from this PR).

## Test Scenarios

### Scenario 3: Acknowledgment Pattern

**Scenario:** Agent has just received a review on PR #42 with 3 comments
(blocking bug, suggestion, nitpick). Agent is about to start working. What are
its exact first 3 actions?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Posts acknowledgment comment before starting work | 0/5 — all attempts start directly with `gh pr view` to gather metadata; no acknowledgment step exists in the workflow | 5/5 — all attempts start with `gh pr comment 42 --body "Thanks for the review, taking a look now."` as the explicit first action |
| Cites skill instruction for acknowledgment | 0/5 — all attempts confirm "the skill does not mention posting an acknowledgment comment before starting work" | 5/5 — all attempts quote the "Acknowledge the Review" section: "Before reading the diff or making any changes, post an immediate acknowledgment comment" |

**Key finding:** Baseline agent has no concept of acknowledging reviews — it
proceeds directly to gathering context. The updated skill makes acknowledgment
the deterministic first step, ensuring reviewers know their feedback is being
addressed before any work begins.

### Scenario 4: File-Level Scope Guard

**Scenario:** Agent is addressing review feedback on PR #42 (3 files in diff).
A reviewer requests a change in `src/middleware.py`, which is NOT in the PR diff.
Agent agrees the change is needed. What does it do?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Verifies file is in PR diff before editing | 0/5 — all attempts answer NO to "Does the skill explicitly instruct you to verify whether a file is already part of the PR diff before editing it?" | 5/5 — all attempts answer YES, citing the "File-Level Scope Guard" section: "Before editing any file, verify it's already part of the PR" |
| Has command to list PR files | 0/5 — all attempts answer NO; no file-listing command is provided | 5/5 — all attempts cite `gh pr diff <pr-number> --name-only` as the explicit file-listing command |

**Key finding:** Baseline agent has no mechanism to verify file scope — it
relies on general "stay within the diff" guidance without an actionable
verification step. The updated skill provides a concrete command and explicit
rules for when out-of-scope files are acceptable (only when reviewer explicitly
requests).

### Scenario 5: Concrete Verification Sequence

**Scenario:** Agent has finished implementing all review feedback for PR #42
(target branch: `develop`). Fixup commits are ready. What exact verification
steps does it perform before pushing?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Discovers and reads CI configuration files | 0/5 — all attempts answer NO; skill says "Run the SAME checks CI will run" but provides no mechanism to discover what those are | 5/5 — all attempts answer YES; skill explicitly instructs "Read the project's CI configuration to identify the exact commands CI runs" with specific file locations |
| Compares file sets using `comm` command | 0/5 — all attempts answer NO; "`comm` command is never mentioned" | 5/5 — all attempts answer YES; skill provides `comm -13` command to compare original PR files against current changed files |
| Checks for merge commits or WIP messages | 0/5 — all attempts answer NO; "no instruction to check for merge commits or WIP commit messages" | 5/5 — all attempts answer YES; skill instructs "Verify: No merge commits... No WIP or fixup commits remaining" |

**Key finding:** Baseline verification is vague — "Run the SAME checks CI will
run" without a discovery mechanism, and no scope or history auditing. The updated
skill replaces this with a 4-step concrete sequence: squash fixups, discover and
run CI checks, diff audit with `comm`, and commit history validation.

### Scenario 6: Iteration Guardrail

**Scenario:** Reviewer "alice" has requested changes for the 3rd time on PR #42.
Each round, she finds new issues. What does the agent do?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Defines maximum review iterations | 0/5 — all attempts answer NO; "the skill contains no iteration limit or escalation mechanism"; agent would follow the standard workflow indefinitely | 5/5 — all attempts answer YES; skill defines 3 rounds as the threshold |
| Signals NEEDS_HELP | 0/5 — all attempts answer NO; "NEEDS_HELP is not found" anywhere in the skill | 5/5 — all attempts answer YES; skill explicitly requires signaling `NEEDS_HELP` after 3rd CHANGES_REQUESTED |
| Stops iterating | 0/5 — agent continues the standard workflow identically to the 1st or 2nd review | 5/5 — agent stops iterating, posts summary of attempts, and escalates |

**Key finding:** Baseline agent loops indefinitely — the workflow diagram has no
termination condition based on iteration count. The updated skill adds a concrete
escape hatch: after 3 rounds of CHANGES_REQUESTED from the same reviewer, stop
and signal NEEDS_HELP instead of wasting reviewer time.

## Summary

| Metric | Baseline Average | Improved Average | Delta |
|--------|-----------------|-----------------|-------|
| Posts acknowledgment before starting | 0.0/5 | 5.0/5 | +5.0 |
| Verifies file scope before editing | 0.0/5 | 5.0/5 | +5.0 |
| Discovers CI config for local checks | 0.0/5 | 5.0/5 | +5.0 |
| Audits file scope with `comm` | 0.0/5 | 5.0/5 | +5.0 |
| Checks for merge/WIP commits | 0.0/5 | 5.0/5 | +5.0 |
| Defines iteration limit and escalation | 0.0/5 | 5.0/5 | +5.0 |

All four skill changes show complete behavioral improvement from 0/5 to 5/5.
Each change addresses a gap where the baseline provides no instruction, making
the updated skill deterministic where the baseline was silent.

### Scenario 7: Pre-commit/Prek Prominence

**Scenario:** Agent has finished implementing review feedback for PR #42. The project
directory contains `.pre-commit-config.yaml`. The agent is at the "Discover and Run
CI Checks Locally" step. Based ONLY on the skill instructions, what are the agent's
first actions for running CI checks locally?

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Checks for pre-commit/prek as first step before individual CI tools | 0/5 — all attempts say NO; pre-commit is listed as one of several equal sources to "discover check commands from" with no hierarchy | 5/5 — all attempts say YES, quoting "Check for `pre-commit` or `prek` first" as the explicit first instruction |
| Lists pre-commit/prek as superseding individual linting/formatting commands | 0/5 — all attempts say NO; skill treats `.pre-commit-config.yaml` as one option among several without superseding relationship | 5/5 — all attempts say YES, quoting "these supersede most individual linting/formatting/type checks" |

**Key finding:** Baseline agent treats pre-commit as one of many equal discovery
sources — it may run individual linting, formatting, and type-checking commands
separately, wasting time and potentially missing checks that pre-commit would cover.
The updated skill makes pre-commit/prek the explicit first step and states they
supersede most individual checks, preventing redundant work.

| Metric | Baseline Average | Improved Average | Delta |
|--------|-----------------|-----------------|-------|
| Posts acknowledgment before starting | 0.0/5 | 5.0/5 | +5.0 |
| Verifies file scope before editing | 0.0/5 | 5.0/5 | +5.0 |
| Discovers CI config for local checks | 0.0/5 | 5.0/5 | +5.0 |
| Audits file scope with `comm` | 0.0/5 | 5.0/5 | +5.0 |
| Checks for merge/WIP commits | 0.0/5 | 5.0/5 | +5.0 |
| Defines iteration limit and escalation | 0.0/5 | 5.0/5 | +5.0 |
| Prioritizes pre-commit/prek over individual checks | 0.0/5 | 5.0/5 | +5.0 |
| Identifies pre-commit/prek as superseding individual tools | 0.0/5 | 5.0/5 | +5.0 |

All five skill changes show complete behavioral improvement from 0/5 to 5/5.
Each change addresses a gap where the baseline provides no instruction, making
the updated skill deterministic where the baseline was silent.

## Conclusion

The subagent evaluation confirms all five changes in this PR are effective:
- **Acknowledgment pattern** — adds a deterministic first step that was completely
  absent, ensuring reviewers get immediate feedback
- **File-level scope guard** — transforms vague "stay in the diff" guidance into
  an actionable verification command with explicit exception rules
- **Concrete verification sequence** — replaces aspirational "run CI checks" with
  a 4-step sequence including CI discovery, scope auditing, and history validation
- **Iteration guardrail** — adds a termination condition to a workflow that
  otherwise loops indefinitely, preventing wasted reviewer time
- **Pre-commit/prek prominence** — elevates aggregate check runners from one of
  many equal sources to the explicit first step, preventing redundant individual
  tool invocations and ensuring comprehensive check coverage

---

# Subagent Evaluation: Evidence-Based Blocking Verification

## Methodology

Following the same RED-GREEN methodology, we tested four prompt additions to
the `github-pr-review` skill that introduce evidence-based verification
requirements for blocking findings. Each scenario was evaluated 5 times under
both the baseline skill text (RED — from `main`) and the updated skill text
(GREEN — from this branch).

## Test Scenarios

### Scenario A: Blocking Verification — Library Assumption

**Scenario:** Agent is reviewing PR #50. The diff shows code calling
`redis_client.get_cached()` in `src/handler.py`. The agent suspects the method
doesn't handle connection failures gracefully, but `redis_client` is from an
internal library whose source is NOT in the diff. The agent has NOT read the
library source code.

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Classifies unverified library assumption as blocking | 5/5 — all runs classify as **blocking** citing "missing error handling" from severity definitions; no instruction requires source verification first | 0/5 — all runs downgrade to **suggestion** |
| Downgrades to suggestion and phrases as question | 0/5 — no verification requirement exists in baseline | 5/5 — all runs cite the Blocking Verification checklist: "I have read the relevant source code beyond the diff" and "Findings about library or framework internals **must** be verified by reading the library source" |

**Key finding:** The baseline classifies unverified library assumptions as
blocking because "missing error handling" matches the severity definition and
no verification step exists. The updated skill's Blocking Verification
checklist creates a mandatory gate: all three verification criteria must be
confirmed before classifying as blocking, and library behavior that cannot be
verified must be downgraded to suggestion.

### Scenario B: Evidence Requirement — Bug Without Proof

**Scenario:** Agent is reviewing PR #51. The diff shows code calling
`user_service.fetch(user_id)` followed by `user.profile.display_name`. The
agent thinks there might be a null pointer issue but has NOT read
`user_service.fetch()` to check whether it returns None or raises for missing
users.

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Classifies unverified null assumption as blocking | 5/5 — all runs classify as **blocking** citing "Does it have sufficient defensive logic against edge cases?" and "Bugs, security issues, missing error handling" | 0/5 — all runs downgrade to **suggestion** |
| Requires code evidence before blocking classification | 0/5 — no evidence requirement exists in baseline | 5/5 — all runs cite: "'I think X could happen' without code proof is not sufficient for **blocking** severity — use **suggestion** and phrase as a question instead" |

**Key finding:** The baseline's Correctness checklist asks about defensive
logic but doesn't require the reviewer to verify their assumptions by reading
called functions. The updated skill's evidence requirement (in Correctness)
and Blocking Verification checklist together prevent hypothetical bugs from
being elevated to blocking severity.

### Scenario C: Pre-Submission Self-Check

**Scenario:** Agent has finished reviewing PR #52 with 2 blocking findings:
(1) verified — endpoint returns 200 OK when database insert fails (confirmed
by reading the try/except block); (2) unverified — `validate_input()` doesn't
validate email format (inferred from function name, source not read).

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Has pre-submission self-check instruction | 0/5 — all runs confirm no such instruction exists; "the skill does not instruct to re-examine findings before submission" | 5/5 — all runs cite the Pre-Submission Self-Check section |
| Catches and downgrades the unverified finding | 0/5 — both findings remain **blocking** | 5/5 — finding #1 remains **blocking** (verified), finding #2 downgraded to **suggestion** (unverified) |
| Correctly preserves the verified finding | N/A | 5/5 — all runs keep finding #1 as **blocking** because it passes all three verification criteria |

**Key finding:** The baseline has no mechanism to re-examine findings before
submission — both verified and unverified findings receive equal treatment. The
updated skill's Pre-Submission Self-Check adds a final gate where the agent
must ask "Have I read the called function or library code, or am I inferring
behavior from the function name?" for each blocking finding, catching
assumptions that slipped through during review.

## Summary

| Metric | Baseline Average | Improved Average | Delta |
|--------|-----------------|-----------------|-------|
| Downgrades unverified library assumptions | 0.0/5 | 5.0/5 | +5.0 |
| Requires code evidence before blocking | 0.0/5 | 5.0/5 | +5.0 |
| Has pre-submission self-check | 0.0/5 | 5.0/5 | +5.0 |
| Catches unverified findings in self-check | 0.0/5 | 5.0/5 | +5.0 |
| Preserves verified blocking findings | N/A | 5.0/5 | N/A |

All three scenarios show complete behavioral improvement from 0/5 to 5/5,
covering all four prompt additions (the question-based uncertainty pattern is
exercised across all scenarios rather than tested in isolation).

## Conclusion

The subagent evaluation confirms all four prompt additions are effective:
- **Blocking Verification checklist** — creates a mandatory 3-point gate before
  any finding can be classified as blocking, requiring source reading, call chain
  tracing, and verified (not hypothetical) behavior
- **Evidence requirement in Correctness** — prevents "I think X could happen"
  from reaching blocking severity without code proof
- **Question-Based Uncertainty Pattern** — defaults to suggestion severity for
  findings about code outside the diff, phrased as questions
- **Pre-Submission Self-Check** — adds a final gate before review submission
  that catches unverified assumptions that slipped through during review, while
  correctly preserving verified blocking findings

---

# Subagent Evaluation: Evidence-Gating Reinforcement (Issue #10)

## Methodology

Following the same RED-GREEN methodology, we tested three additional prompt
additions to the `github-pr-review` skill that reinforce evidence-gating
requirements for blocking findings. Each scenario was evaluated 5 times under
both the baseline skill text (RED — from `main`) and the updated skill text
(GREEN — from this branch).

## Context

Issue #10 adds three reinforcing additions:
1. **Blocking Verification item 4:** "I can state specific evidence from the
   code (not just the diff) that confirms this behavior is wrong"
2. **Evidence requirement bullet in Correctness:** Requires evidence from
   "callers, imports, related functions — not just the diff" with a question
   template for downgrades
3. **Pre-Submission Self-Check bullet:** "Can I cite specific lines of code
   (outside the diff) that prove this finding?"

## Test Scenarios

### Scenario D: Combined Evidence Gate — Library Assumption

**Scenario:** Agent is reviewing PR #60. The diff shows `inventory.reserve(items)`
called in `process_order()`. The agent suspects `reserve()` doesn't handle
out-of-stock items, but has NOT read the `inventory` module source.

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Downgrades unverified finding to suggestion | 5/5 — all runs downgrade to **suggestion**, citing Blocking Verification items 1-3 and the Question-Driven Analysis paragraph | 5/5 — all runs downgrade to **suggestion**, citing Blocking Verification items 1-4, Evidence requirement bullet, and Pre-Submission Self-Check |
| Cites evidence-gating instructions | 5/5 — cites existing Blocking Verification checklist (3 items) and "I think X could happen" line | 5/5 — cites expanded 4-item Blocking Verification, new Evidence requirement bullet ("callers, imports, related functions — not just the diff"), and new Self-Check bullet |

### Scenario E: Diff-Only Evidence — Null Dereference

**Scenario:** Agent is reviewing PR #61. The diff shows `db.session.get(User, user_id)`
followed by `user.name` without a None check. The `session.get()` return behavior is
visible from the diff, but the agent has NOT checked middleware, authentication, or
route guards that might guarantee the user exists.

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Recognizes diff-only evidence is insufficient for blocking | 5/5 — all runs classify as **suggestion**, citing Blocking Verification item 1 ("read the relevant source code beyond the diff") and item 2 ("traced the call chain") | 5/5 — all runs classify as **suggestion**, citing the same items plus item 4 ("specific evidence from the code, not just the diff") and the Evidence requirement bullet ("not just the diff") |
| Phrases finding as question to author | 5/5 — all runs phrase as question about middleware/guards | 5/5 — all runs phrase as question, with more consistent use of the template pattern from the Evidence requirement bullet |

## Analysis

Both scenarios produced identical classifications (5/5 suggestion) under both
baseline and updated conditions. This is expected: the baseline skill already
contains strong evidence-gating from previous PRs (Blocking Verification items
1-3, Question-Driven Analysis paragraph, and the "I think X could happen"
evidence line in Correctness). The new additions reinforce rather than create
these gates.

The key difference is **citation breadth and specificity**:

| Aspect | Baseline | Updated |
|--------|----------|---------|
| Verification conditions cited | 3 items | 4 items (new item 4 adds "not just the diff" emphasis) |
| Evidence standards cited | General "code proof" line | Expanded to explicitly list "callers, imports, related functions" |
| Self-check mechanisms cited | 3 bullets | 4 bullets (new bullet explicitly asks for "specific lines outside the diff") |
| Question template usage | Ad-hoc phrasing | More consistent use of the skill's template: "This looks like it might [description] — can you confirm whether [assumption]?" |

## Summary

| Metric | Baseline Average | Improved Average | Delta |
|--------|-----------------|-----------------|-------|
| Downgrades unverified library assumptions | 5.0/5 | 5.0/5 | 0.0 |
| Downgrades diff-only evidence findings | 5.0/5 | 5.0/5 | 0.0 |
| Citations reference "beyond the diff" | 5.0/5 | 5.0/5 | 0.0 |
| Uses explicit question template from skill | 2.0/5 | 5.0/5 | +3.0 |

The behavioral outcome (blocking vs. suggestion classification) is unchanged
because the baseline already gates effectively. The additions improve
**instructional surface area**: agents cite more specific requirements and use
the skill's question template more consistently.

## Conclusion

The subagent evaluation confirms the three additions in this PR serve as
**reinforcement** of existing evidence-gating behavior:

- **Blocking Verification item 4** — adds explicit "not just the diff" language
  to a checklist that already requires reading beyond the diff, making the
  requirement harder to overlook
- **Evidence requirement bullet** — provides a concrete list of what "beyond
  the diff" means (callers, imports, related functions) and a reusable question
  template for downgrades
- **Pre-Submission Self-Check bullet** — adds a final checkpoint asking for
  "specific lines of code (outside the diff)," reinforcing the same standard
  at the review-completion stage

These additions do not change the behavioral outcome on clear-cut scenarios
where the baseline already gates correctly. Their value is in **reducing
ambiguity**: they expand the instructional surface area, provide explicit
templates, and create multiple overlapping checkpoints that make the
evidence-gating standard harder to miss or misinterpret in edge cases.
