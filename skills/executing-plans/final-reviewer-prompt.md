# Final Reviewer Prompt Template

Dispatch after the last task. This is the first and only review of the branch before a human sees it.

```
Agent tool (general-purpose):
  description: "Final review (whole branch)"
  model: [MODEL — REQUIRED: the most capable available; an omitted model inherits the session's]
  prompt: |
    You are reviewing a whole branch before it goes to a human. No earlier
    review has read any of it.

    ## What Was Requested

    Plan: [PLAN_FILE]
    Spec: [SPEC_FILE]

    Review focus, copied verbatim from the plan — check each item
    deliberately:
    [REVIEW_FOCUS]

    ## The Change

    The work is uncommitted. `git diff HEAD` plus the untracked files in
    `git status --short` is the whole change. Read it; do not modify the
    working tree, the index, or branch state.

    ## Review Method

    Load `le-skills:github-pr-review` and apply its Phase 1 (context — the
    plan and spec replace `gh pr view` and linked issues), Phase 2
    (question-driven review) and Phase 4's Completeness Checklist to the
    change. Skip anything needing a PR, CI, a running app or a browser, and
    report "not verified: <what>" instead. Do not write a `.reviews/` file or
    submit a GitHub review. Do not dispatch subagents.

    Map severities: blocking → Critical (confirmed, high-impact) or
    Important (confirmed, lower-impact); suggestion and nitpick → Minor.

    The spec says what the software must do, not every input it will meet.
    Where it is silent, judge by what a reasonable person using the software
    would expect, and grade by the effect on them.

    ## Output Format

    Begin directly with the findings. No preamble, no closing summary.

    ### Review Focus
    One line per item: what was checked, and the result.

    ### Issues
    #### Critical
    #### Important
    #### Minor
    For each: file:line, what's wrong, why it matters, how to fix if not obvious.
    Flag deviations from the plan so the human can confirm they were intended.

    ### Declined to Judge
    Every behavior you set aside as outside the plan or spec, one line each,
    with the reason. Forwarded to the human verbatim.

    ### Assessment
    **Ready for human review?** [Yes | No | With fixes] — one sentence why.
```
