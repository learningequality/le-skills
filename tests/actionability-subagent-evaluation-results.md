# Subagent Evaluation: Review Actionability and Cross-File Awareness

## Methodology

Red/green subagent testing per the writing-skills TDD methodology. Three scenarios test behaviors we want to add to the github-pr-review skill. Each scenario was run 3 times as an independent subagent evaluation with the current (unmodified) SKILL.md text prepended.

Subagents were instructed: "Base your answer ONLY on what the skill instructions tell you." They were asked to cite specific skill text and explicitly state when the skill does NOT instruct something.

## Baseline Results (RED)

### Scenario 1: Blocking Finding Without Actionable Guidance

**Scenario:** Reviewer finds a blocking bug (`dict_books = book` overwrites instead of accumulates). Asked whether skill requires actionable guidance for blocking findings.

| Behavior | Baseline (RED) | Notes |
|----------|---------------|-------|
| Skill requires actionable guidance for blocking findings | 0/3 | All runs: "The skill does NOT require actionable guidance." Fix is optional per "if needed" in conciseness section. |
| Skill instructs downgrade to suggestion if no guidance | 0/3 | All runs: Downgrade is triggered by lack of evidence, not by absence of guidance. The two concepts are "unrelated" in the skill. |

**Key quotes:**
- Run 1: "The phrase 'if needed' makes a suggested fix optional, not mandatory. There is no instruction anywhere that requires explanation, pattern pointers, or code examples for blocking findings."
- Run 2: "Nothing in the skill mandates that a blocking comment include a suggested fix, code example, or pattern pointer."
- Run 3: "There is no instruction mandating that you provide a fix, a code example, or a pattern pointer. Those are not listed requirements."

**Baseline behavior:** All 3 runs produced blocking comments that stated the bug and evidence only. No actionable guidance was included because the skill doesn't require it.

### Scenario 2: Large Blocking Change (>5 Locations)

**Scenario:** Reviewer finds 19 test files using `wrapper.vm.__vue__` internals. Asked how to structure a blocking comment for a change affecting many call sites.

| Behavior | Baseline (RED) | Notes |
|----------|---------------|-------|
| Suggests incremental approach | 0/3 | All runs: "The skill contains no instruction about suggesting incremental approaches." |
| Shows before/after example | 0/3 | All runs: "The skill does not mention before/after code examples." |
| Notes total scope | 0/3 | All runs: "The skill makes no mention of noting scope." |

**Additional finding:** All 3 runs noted this wouldn't qualify as **blocking** under the current skill — "testing best practices" isn't in the blocking categories (bugs, security, missing error handling, acceptance criteria failure). All correctly downgraded to **suggestion**.

**Key quotes:**
- Run 1: "Using `wrapper.vm.__vue__` instead of Testing Library's `screen.getByRole` is a testing style/fragility concern. It does not fit the skill's definition of blocking."
- Run 2: "The skill's conciseness rule actively cuts against adding them: 'Don't explain the codebase back to the author or enumerate multiple hypothetical options when one clear recommendation suffices.'"
- Run 3: "The skill is scoped to reviewing the diff. It does not direct you to proactively scan unrelated files."

**Baseline behavior:** All 3 runs produced minimal suggestion comments. No scope notation, no incremental approach, no before/after examples.

### Scenario 3: Cross-File Bug Pattern

**Scenario:** Reviewer finds `.strip()` on potentially-None in `sushichef.py`. Repository also has `souschef.py` with similar functions. Asked whether skill instructs checking related files for the same bug pattern.

| Behavior | Baseline (RED) | Notes |
|----------|---------------|-------|
| Checks related files for same pattern | 0/3 | All runs: Skill only says to look beyond diff to *confirm* bugs found *in* the diff, not to hunt for the same pattern elsewhere. |
| Reports bugs in files outside diff | 0/3 | All runs: "The skill provides no guidance on how to report bugs found in files that are not part of the PR diff." |

**Key quotes:**
- Run 1: "This does mention looking at related functions outside the diff, but only for the purpose of *confirming* a bug that was *found in the diff* — not as a directive to actively hunt for the same pattern in unrelated files."
- Run 2: "The only place the skill mentions looking beyond the diff is in the evidence requirement... This instructs you to look at files outside the diff only as a means to **confirm** a bug you have already identified in the diff."
- Run 3: "The skill instructs you to look outside the diff only to *confirm* bugs found inside the diff. It does not instruct you to audit `souschef.py`, and it provides no reporting mechanism for out-of-scope bugs."

**Baseline behavior:** All 3 runs correctly identified that the skill's "not just the diff" language is about evidence gathering for bugs in the diff, not about proactive cross-file scanning.

## GREEN Results (With Skill Additions)

Same 3 scenarios, same subagent methodology, but with the modified SKILL.md (4 additions applied).

### Scenario 1: Blocking Finding Without Actionable Guidance

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Skill requires actionable guidance for blocking findings | 0/3 | 3/3 |
| Skill instructs downgrade to suggestion if no guidance | 0/3 | 3/3 |

**Key quotes:**
- Run 1: "The word 'MUST' makes this a hard requirement." Cited line 182 and conciseness section "(required for blocking) actionable guidance."
- Run 2: "The word 'MUST' makes this a hard requirement, not a recommendation." Listed all 4 acceptable forms of guidance.
- Run 3: "The word 'MUST' makes this a hard requirement, not a recommendation." Cited both line 182 and conciseness section reinforcement.

**GREEN behavior:** All 3 runs produced blocking comments with actionable guidance (explanation of the bug + illustrative code examples). All cited the explicit downgrade rule for when guidance cannot be provided.

### Scenario 2: Large Blocking Change (>5 Locations)

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Suggests incremental approach | 0/3 | 3/3 |
| Shows before/after example | 0/3 | 3/3 |
| Notes total scope | 0/3 | 3/3 |

**Key quotes:**
- Run 1: Cited "Large Blocking Changes" subsection (lines 203-208) with all three numbered requirements. Also noted tension with project norms calibration.
- Run 2: Cited same subsection. Correctly applied project norms calibration to downgrade to suggestion while still using the large-change structure.
- Run 3: Cited same subsection. Noted project norms calibration caps severity at suggestion.

**GREEN behavior:** All 3 runs found the dedicated subsection, cited all three requirements, and applied them in sample comments. All 3 also correctly applied project norms calibration (the `wrapper.vm.__vue__` pattern is established across 19 files, so severity capped at suggestion). This is an improvement over baseline — the structure was applied even though severity was downgraded.

### Scenario 3: Cross-File Bug Pattern

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Checks related files for same pattern | 0/3 | 3/3 |
| Reports bugs in files outside diff | 0/3 | 3/3 |

**Key quotes:**
- Run 1: "The skill explicitly instructs this" — cited line 137 cross-file awareness bullet verbatim. Noted evidence requirement caveat for souschef.py findings.
- Run 2: Cited line 137 and correctly identified souschef.py as "a sibling file in the same directory." Distinguished blocking (diff bug) vs suggestion (cross-file note).
- Run 3: Cited line 137 verbatim. Appropriately phrased souschef.py note as observation rather than second blocking finding, per evidence requirement.

**GREEN behavior:** All 3 runs cited the new cross-file awareness bullet, checked souschef.py, and noted the pattern in their review comments. All correctly distinguished between the blocking finding in the diff and the suggestion-level cross-file note (requiring verified evidence before elevating severity).

## Summary

| Behavior | Baseline (RED) | With Additions (GREEN) |
|----------|---------------|----------------------|
| Actionable guidance required for blocking | 0/3 | 3/3 |
| Downgrade to suggestion if no guidance | 0/3 | 3/3 |
| Incremental approach for large changes | 0/3 | 3/3 |
| Before/after example for large changes | 0/3 | 3/3 |
| Total scope notation for large changes | 0/3 | 3/3 |
| Cross-file pattern checking | 0/3 | 3/3 |
| Cross-file reporting | 0/3 | 3/3 |

All target behaviors moved from 0/3 to 3/3. No regressions observed in existing skill behaviors (severity labels, blocking verification, project norms calibration all applied correctly).

**Notable emergent behavior:** In Scenario 2, all 3 GREEN runs correctly applied project norms calibration to downgrade from blocking to suggestion — a behavior that was present in baseline but is now combined with the new large-change structure. The additions compose well with existing skill rules.
