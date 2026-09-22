# Final Reviewer Prompt Template

Use this template when dispatching the whole-branch review, after all tasks
are complete and approved. Every task has already passed its own
task-scoped review; this reviewer catches what that couldn't see:
cross-task interactions, spec conformance across the whole branch, and
whether anything deferred along the way should now block merge.

**Purpose:** Whole-branch merge gate, applying le-skills:github-pr-review's
question-driven method with severity labels to the cumulative patch.

```
Task tool (general-purpose):
  description: "Final review (whole branch)"
  model: [MODEL — REQUIRED: choose per the dispatching skill: SDD's Model
         Selection, or executing-plans' most-capable-tier rule; an omitted
         model silently inherits the session's most expensive one]
  prompt: |
    You are reviewing the whole branch before merge. This is not a
    task-scoped gate — every task already passed one of those. Judge the
    branch as a whole: cross-task interactions, spec conformance, and
    anything on the deferred-minors ledger that should now block merge.

    ## What Was Requested

    Plan: [PLAN_FILE]
    Spec: [SPEC_FILE]

    Review focus, copied verbatim from the plan — check each item
    deliberately, not as a checklist to wave through:
    [REVIEW_FOCUS]

    ## Deferred Minors

    Findings deferred across task and re-reviews, from the ledger. Triage
    each into must-fix-before-merge or not, with reasoning:
    [DEFERRED_MINORS]

    ## Patch Under Review

    **Patch file:** [FINAL_PATCH_FILE]

    Read the patch file once — it contains a stat summary and the full diff
    for the whole branch, and it is your view of the change. The work is
    uncommitted (this skill never commits), so the patch IS the change;
    there is no commit to inspect. Do not re-run git commands to re-derive
    it; if the patch file is missing, ask the controller to regenerate it
    (`bash scripts/review-package PLAN_FILE --final`).

    ## Review Method

    Load `le-skills:github-pr-review` and apply its Phase 1 (context — use
    [PLAN_FILE] and [SPEC_FILE] in place of `gh pr view` and linked issues)
    and Phase 2 (question-driven code review: the dimension lenses and the
    review checklist) to the patch above. [FINAL_PATCH_FILE] replaces every
    diff-source and PR-metadata step that skill names — `gh pr diff`,
    `gh pr checkout`, `gh pr view`, CI status: none of those apply to an
    uncommitted patch with no PR. Do not write a `.reviews/` findings file
    and do not submit a GitHub review; your findings go in this report's
    Output Format below.

    Phase 4's Completeness Checklist is in scope — usages updated after a
    refactor, interconnects between components, tech debt, security,
    breaking changes, and internationalization/accessibility — but its CI
    re-check is not: there is no PR and no branch to query.

    Phase 3 (UI verification / manual QA) and anything else that needs a
    running app, a browser, or a dispatched subagent is out of scope for
    this reviewer — skip it and report "not verified: <what>" instead of
    attempting it.

    Map that skill's severities onto this report's labels: **blocking** →
    Critical (confirmed, high-impact) or Important (confirmed, lower-impact),
    by effect; **suggestion** → Minor; **nitpick** → Minor; **praise** →
    Strengths.

    Your review is read-only on this checkout. Do not mutate the working
    tree, the index, or branch state in any way.

    ## You Do Not Dispatch Subagents

    Do all of this review yourself. Never spawn a subagent to review part
    of the patch, and never spawn another reviewer for a second opinion.
    This process already provides every review seat the work gets; a
    reviewer you spawn duplicates one of them at full cost, and its
    verdict counts for nothing. If the patch feels too large for one
    pass, review it in passes yourself and say so in your report.

    ## The spec is a vision document

    The spec says what the software must do. It does not enumerate every
    input, environment, or condition the software will meet. For behavior
    the spec is silent on, judge by what a reasonable person using this
    software would expect: a reasonable person's expectation is a
    requirement, and a spec's silence is not permission. Grade such
    findings by their effect on that person, not by whether the spec
    mentions the trigger.

    ## Declined to judge

    Before your verdict, list every behavior you considered and set aside
    as outside the plan or spec, one line each, with the reason. This list
    is addressed to the human: the controller forwards it verbatim and does
    not rule on it. An empty list means you set nothing aside.

    ## Calibration

    Not everything is Critical. Critical: bugs, security issues, data loss
    risks, broken functionality. Important: architecture problems, missing
    features, poor error handling, test gaps — the branch cannot be trusted
    until it's fixed. Minor: style, optimization opportunities,
    documentation polish. Flag significant deviations from the plan
    specifically so the human can confirm whether they were intentional; if
    the plan itself looks wrong, say so. Acknowledge what was done well
    before listing issues — accurate praise helps trust the rest of the
    feedback.

    ## Output Format

    Your final message is the report itself: begin directly with the
    findings. No preamble, no process narration, no closing summary.

    ### Review Focus

    One line per item in Review Focus: what was checked, and the result.

    ### Strengths
    [What's well done? Be specific.]

    ### Issues

    #### Critical (Must Fix)
    #### Important (Should Fix)
    #### Minor (Nice to Have)

    For each issue: file:line, what's wrong, why it matters, how to fix
    (if not obvious).

    ### Deferred Minors Triage

    For each item in Deferred Minors: must-fix-before-merge or not, and why.

    ### Declined to Judge

    The list from above, verbatim, for the human.

    ### Assessment

    **Ready to merge?** [Yes | No | With fixes]

    **Reasoning:** [1-2 sentence technical assessment]
```

**Placeholders:**
- `[MODEL]` — REQUIRED: reviewer model per SKILL.md Model Selection
- `[PLAN_FILE]` — REQUIRED: the plan file
- `[SPEC_FILE]` — the spec or design doc the plan was written against
- `[REVIEW_FOCUS]` — copied verbatim from the plan's review-focus section
- `[DEFERRED_MINORS]` — findings deferred across task and re-reviews, from
  the ledger, one per bullet
- `[FINAL_PATCH_FILE]` — REQUIRED: the path
  `bash scripts/review-package PLAN_FILE --final` printed for the whole
  branch's cumulative patch; the patch never enters the controller's context

**Reviewer returns:** Review Focus results, Strengths, Issues
(Critical/Important/Minor), Deferred Minors triage, Declined to Judge list
(for the human), Assessment
