# Vendored skills

Several planning/quality skills here are vendored from the **superpowers** plugin
and adapted for le-skills (cross-references repointed to le-skills equivalents,
save paths changed to `.specs/` / `.plans/`, `writing-plans` commit behavior and
verbosity adjusted, brainstorming's visual companion retired pending redesign).

Dropped: `writing-plans/plan-document-reviewer-prompt.md` and
`brainstorming/spec-document-reviewer-prompt.md`. Both dispatch a subagent to
review a document you just wrote, and upstream replaced that with an inline
checklist ("This is a checklist you run yourself — not a subagent dispatch")
without deleting the files — so they are unreferenced upstream too. Do not
restore them on the next vendor sync.

`subagent-driven-development` further diverges: it never commits or stages.
Each task's work is captured as an incremental patch in `<git-dir>/.scratch/`
(via `scripts/review-package`), which is both the durable progress record and
the reviewer's read-once diff — upstream's per-task commit model is not used.

## Upstream

- Project: superpowers
- Version vendored from: 6.0.2 (planning skills originally vendored at 5.1.0)
- Author: Jesse Vincent
- License: MIT

Vendored skills:
`brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`,
`dispatching-parallel-agents`, `test-driven-development`, `systematic-debugging`,
`verification-before-completion`, `writing-skills`.

## MIT License (superpowers)

```
MIT License

Copyright (c) 2025 Jesse Vincent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Original work (not vendored)

- `gh-worktree` — original le-skills skill wrapping the
  [`gh-worktree`](https://github.com/bjester/gh-worktree) CLI (Blaine Jester, MIT).
