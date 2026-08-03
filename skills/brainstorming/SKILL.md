---
name: brainstorming
description: "You MUST use this before any creative work - creating features, building components, adding functionality, or modifying behavior. Explores user intent, requirements and design before implementation."
---

# Brainstorming Ideas Into Designs

Help turn ideas into fully formed designs and specs through natural collaborative dialogue.

Start by understanding the current project context, then ask questions one at a time to refine the idea. Once you understand what you're building, present the design and get user approval.

<HARD-GATE>
Do NOT invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and the user has approved it. This applies to EVERY project regardless of perceived simplicity.

Constraint skills are not implementation skills. When the request touches something a user sees, load `le-skills:building-accessible-ui` up front — see step 2.
</HARD-GATE>

## Anti-Pattern: "This Is Too Simple To Need A Design"

Every project goes through this process. A todo list, a single-function utility, a config change — all of them. "Simple" projects are where unexamined assumptions cause the most wasted work. The design can be short (a few sentences for truly simple projects), but you MUST present it and get approval.

## Checklist

You MUST create a task for each of these items and complete them in order:

1. **Explore project context** — check files, docs, recent commits
2. **Load UI constraints** — if the request touches anything a user sees (component, screen, markup, styles, states, navigation), invoke `le-skills:building-accessible-ui` **in this same turn, before you ask your first question**. Its implementation priority (existing/KDS component first) and personas change which questions are worth asking and which approaches are viable — loading it after the question loop is too late. Skip only for work with no user-visible surface.
3. **Ask clarifying questions** — one at a time, understand purpose/constraints/success criteria
4. **Propose 2-3 approaches** — with trade-offs and your recommendation
5. **Present design** — in sections scaled to their complexity, get user approval after each section (for visual questions, use the Visual Companion — see below)
6. **Write design doc** — save to `.specs/YYYY-MM-DD-<topic>-design.md` (untracked scratch; do not commit)
7. **Spec self-review** — quick inline check for placeholders, contradictions, ambiguity, scope (see below)
8. **Review gate** — auto-launch `le-skills:requesting-markdown-edit` so the user edits the spec directly (see below)
9. **Transition to implementation** — invoke le-skills:writing-plans skill to create implementation plan

> **Visual support:** for questions where seeing beats reading (layouts, mockups, comparisons, polish), use the **Visual Companion** (see below) — live, in-repo prototypes rendered via `le-skills:driving-a-browser`. Decided per question; conceptual/scope questions stay in the terminal.

## Process Flow

```dot
digraph brainstorming {
    "Explore project context" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Design touches UI?" [shape=diamond];
    "Invoke le-skills:building-accessible-ui" [shape=box];
    "Propose 2-3 approaches" [shape=box];
    "Present design sections" [shape=box];
    "User approves design?" [shape=diamond];
    "Write design doc" [shape=box];
    "Spec self-review\n(fix inline)" [shape=box];
    "Markdown-edit review gate" [shape=box];
    "User approves spec?" [shape=diamond];
    "Invoke le-skills:writing-plans skill" [shape=doublecircle];

    "Explore project context" -> "Design touches UI?";
    "Design touches UI?" -> "Invoke le-skills:building-accessible-ui" [label="yes"];
    "Design touches UI?" -> "Ask clarifying questions" [label="no"];
    "Invoke le-skills:building-accessible-ui" -> "Ask clarifying questions";
    "Ask clarifying questions" -> "Propose 2-3 approaches";
    "Propose 2-3 approaches" -> "Present design sections";
    "Present design sections" -> "User approves design?";
    "User approves design?" -> "Present design sections" [label="no, revise"];
    "User approves design?" -> "Write design doc" [label="yes"];
    "Write design doc" -> "Spec self-review\n(fix inline)";
    "Spec self-review\n(fix inline)" -> "Markdown-edit review gate";
    "Markdown-edit review gate" -> "User approves spec?";
    "User approves spec?" -> "Write design doc" [label="changes requested"];
    "User approves spec?" -> "Invoke le-skills:writing-plans skill" [label="approved"];
}
```

**The terminal state is invoking le-skills:writing-plans.** Do NOT invoke frontend-design, mcp-builder, or any other implementation skill. The ONLY skill you invoke *after* brainstorming is le-skills:writing-plans — `le-skills:building-accessible-ui` is loaded *during* design (step 2) and is not an exception to this.

## The Process

**Understanding the idea:**

- Check out the current project state first (files, docs, recent commits)
- Before asking detailed questions, assess scope: if the request describes multiple independent subsystems (e.g., "build a platform with chat, file storage, billing, and analytics"), flag this immediately. Don't spend questions refining details of a project that needs to be decomposed first.
- If the project is too large for a single spec, help the user decompose into sub-projects: what are the independent pieces, how do they relate, what order should they be built? Then brainstorm the first sub-project through the normal design flow. Each sub-project gets its own spec → plan → implementation cycle.
- For appropriately-scoped projects, ask questions one at a time to refine the idea
- Prefer multiple choice questions when possible, but open-ended is fine too
- Only one question per message - if a topic needs more exploration, break it into multiple questions
- Focus on understanding: purpose, constraints, success criteria

**Exploring approaches:**

- Propose 2-3 different approaches with trade-offs
- Present options conversationally with your recommendation and reasoning
- Lead with your recommended option and explain why

**Presenting the design:**

- Once you believe you understand what you're building, present the design
- Scale each section to its complexity: a few sentences if straightforward, up to 200-300 words if nuanced
- Ask after each section whether it looks right so far
- Cover: architecture, components, data flow, error handling, testing
- Be ready to go back and clarify if something doesn't make sense

**Design for isolation and clarity:**

- Break the system into smaller units that each have one clear purpose, communicate through well-defined interfaces, and can be understood and tested independently
- For each unit, you should be able to answer: what does it do, how do you use it, and what does it depend on?
- Can someone understand what a unit does without reading its internals? Can you change the internals without breaking consumers? If not, the boundaries need work.
- Smaller, well-bounded units are also easier for you to work with - you reason better about code you can hold in context at once, and your edits are more reliable when files are focused. When a file grows large, that's often a signal that it's doing too much.

**Working in existing codebases:**

- Explore the current structure before proposing changes. Follow existing patterns.
- Where existing code has problems that affect the work (e.g., a file that's grown too large, unclear boundaries, tangled responsibilities), include targeted improvements as part of the design - the way a good developer improves code they're working in.
- Don't propose unrelated refactoring. Stay focused on what serves the current goal.

## After the Design

**Documentation:**

- Write the validated design (spec) to `.specs/YYYY-MM-DD-<topic>-design.md`
  - (User preferences for spec location override this default)
  - This is untracked local scratch — do not commit it.
- Use elements-of-style:writing-clearly-and-concisely skill if available

**Spec Self-Review:**
After writing the spec document, look at it with fresh eyes:

1. **Placeholder scan:** Any "TBD", "TODO", incomplete sections, or vague requirements? Fix them.
2. **Internal consistency:** Do any sections contradict each other? Does the architecture match the feature descriptions?
3. **Scope check:** Is this focused enough for a single implementation plan, or does it need decomposition?
4. **Ambiguity check:** Could any requirement be interpreted two different ways? If so, pick one and make it explicit.

Fix any issues inline. No need to re-review — just fix and move on.

**Review Gate — HARD REQUIREMENT:**
After the spec self-review passes, hand the spec to the user for direct editing in the markdown editor. Do NOT substitute a prose "does this look good?" summary, and do NOT skip it because the spec "is clearly fine" — the editor exists so the user edits the artifact itself, not your description of it.

- **Interactive:** run `local-edit.py < .specs/<filename>.md` (le-skills:requesting-markdown-edit). The spec is a complete, dialogue-built draft, so this is the intended use.
  - **Exit 0:** write the edited stdout back to the spec file; read the `.edits/` sidecar and address every `**L<n>:**` comment (make the change or ask); re-present for final confirmation.
  - **Exit 2 (cancelled):** ask keep-original / retry / describe-changes.
- **Autonomous/headless ONLY** (no interactive user — instructed to run without a user, or `--print` mode): skip the editor and rely on self-review; the spec stays in `.specs/` for later human review. Do not self-declare autonomous to dodge the gate — if a user is present, it applies.
- If `local-edit.py` is genuinely unavailable in an interactive session, fall back to terminal review.

**Violating the letter of this rule is violating the spirit of it.**

### Review-Gate Red Flags — STOP

| Thought | Reality |
|---------|---------|
| "The spec is clearly fine — no need to bother the user with an editor" | Clear to you ≠ what the user wants changed. The gate is theirs, not yours to waive. |
| "I'll just ask 'does this look good?' in the chat instead" | That's the prose loop the editor replaces — the user can't edit the artifact in a chat summary. |
| "The user seems busy, so I'll treat this as autonomous" | Busy ≠ autonomous. Only an explicit run-without-me / `--print` is autonomous; if unsure, the gate applies. |

Proceed to implementation once the user approves (interactive) or after self-review (autonomous only).

**Implementation:**

- Invoke the le-skills:writing-plans skill to create a detailed implementation plan
- Do NOT invoke any other skill. writing-plans is the next step.

## Key Principles

- **One question at a time** - Don't overwhelm with multiple questions
- **Multiple choice preferred** - Easier to answer than open-ended when possible
- **YAGNI ruthlessly** - Remove unnecessary features from all designs
- **Explore alternatives** - Always propose 2-3 approaches before settling
- **Incremental validation** - Present design, get approval before moving on
- **Be flexible** - Go back and clarify when something doesn't make sense

## Autonomous Execution

When running autonomously (instructed to run without a user, no interactive user — subagent dispatch or `--print` mode), the interactive gates don't apply as written, but the discipline does:

- Clarifying questions → **document your assumptions explicitly** (what you know, what you're inferring, what you'd otherwise ask) and proceed.
- Per-section design approval → **self-review** from a critical reader's perspective.
- The markdown-edit review gate → **skip**; write the spec, self-review it, continue. The spec file remains for later human review.

Autonomous execution does not lower the design bar — YAGNI, alternatives considered, and clear unit boundaries still apply. If the request is fundamentally ambiguous in a way that changes what gets built, surface that in the spec's assumptions rather than guessing silently.

## Visual Companion

For questions where seeing beats reading, prototype in a **real in-repo surface with real components** and render it via `le-skills:driving-a-browser` — interactive (the user watches a headful session live) or autonomous (render + screenshot to self-ground, and post to an issue/PR when a delivery channel exists). Decide per question; not every UI question is a visual one.

Full guide: `visual-companion.md` — surface detection (LE-aware + generic fallback; never the `kolibri-sandbox` content runtime), the interactive and autonomous loops, teardown, and edge cases.
