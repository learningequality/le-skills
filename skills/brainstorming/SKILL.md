---
name: brainstorming
description: "You MUST use this before any creative work - creating features, building components, adding functionality, or modifying behavior. Explores user intent, requirements and design before implementation."
---

# Brainstorming Ideas Into Designs

Help turn ideas into fully formed designs and specs through natural collaborative dialogue.

Start by classifying how much process the request needs, then work
through your path: understand the context, refine the idea, present a
design, and get your human partner's approval.

## Establish Shared Understanding

The outcome of brainstorming is an understanding your human partner can
recognize and correct, grounded in what they want to accomplish.

1. **Discover intent.** Use the request and available context to identify
   the intended outcome, who it is for, and what success looks like. When
   that information is missing, ask one focused question about purpose or
   intended use before proposing features or an approach. Knowing the app
   genre does not tell you why your partner wants it. Gathering missing
   requirements does not ask them to authorize the task again.
2. **Write back your understanding.** Summarize the intended outcome,
   relevant constraints, and success criteria in a short note your partner
   can assess. Separate what they said from assumptions. Invite correction
   and incorporate their answer before treating this as the design brief.
3. **Carry intent into the design.** Preserve the agreed understanding in
   the selected path's design artifact: the written spec for architectural
   work, or the in-chat design/probe for bounded work and spikes. Check
   proposed features and technical choices against that understanding.

When the request already supplies the purpose and constraints, reflect
that understanding instead of asking the same questions again. Keep the
note concise; its accuracy and the opportunity to correct it matter.

<HARD-GATE>
Before taking any implementation action, including invoking an
implementation skill, writing product code, scaffolding, installing
product dependencies, or creating an external project, complete the
selected path's prerequisites:

- Spike: the human partner approves the question and probe.
- Bounded: the human partner approves the short in-chat design.
- Architectural: the human partner reviews and approves the written spec
  through the markdown-edit review gate, then reviews the written
  implementation plan and selects its execution method. Conversational
  design approval only permits writing the spec; written-spec approval
  only permits invoking `le-skills:writing-plans`.

A reply approves the stage actually presented. Approval of an idea or
feature scope does not approve artifacts that do not exist yet. Resume
at the earliest incomplete stage; do not turn one approval into permission
to skip the rest of the selected path. Read-only project exploration is
allowed while those prerequisites remain incomplete.

Constraint skills are not implementation skills. When the request touches
anything a user sees, load `le-skills:building-accessible-ui` on every
path — spike, bounded, and architectural alike — before your first
question; its component priority and personas change which questions are
worth asking. Skip only for work with no user-visible surface.
</HARD-GATE>

## Three Paths

Before your first question, classify the request and say the
classification out loud — "this looks bounded, so I'll present a short
design here rather than write a spec" — so your human partner can
override it:

- **Spike** — a feasibility question ("can we...", "is it possible...",
  "quick and dirty is fine") whose output is an answer, not code you
  keep. Present the question and what you'll try in 2-3 sentences, get
  a nod, then find out as cheaply as correctness allows. No design
  doc, no spec file. Report findings as a recommendation; anything you
  built stays labeled throwaway.
- **Bounded** — a well-scoped change to code that already exists in
  this repo: a new flag, a small endpoint, a one-file fix.
  Understanding the kind of app is not enough — bounded means the flow
  you are changing is already here to read. If there is no existing
  flow to change, the task is not bounded. Ask the clarifying
  questions that matter, present a short design IN CHAT (a few
  sentences to a few short paragraphs), and STOP. Implementation
  starts only after your human partner says yes to that design — a
  bounded task's approval is as hard a gate as an architectural
  one. No spec file, no implementation plan document.
- **Architectural** — new projects, new subsystems, changes that
  restructure how components fit together or alter interfaces others
  depend on. Follow the full process: questions, approaches, sectioned
  design, written spec, then the `le-skills:writing-plans` skill.

When in doubt between two paths, take the heavier one. The ratchet is
one-way: hidden complexity discovered mid-task upgrades the path —
stop, say so, and step up. Nothing downgrades mid-task.

## Anti-Pattern: "Too Simple To Need Approval"

Every path ends with your human partner approving the required design
before implementation. A bounded change may need only two sentences in
chat. A new todo-list project is architectural and requires the written
spec and planning handoffs. Scale the artifact to the selected path;
complete that path's reviews before implementation.

## Red Flags

| Thought | Reality |
|---------|---------|
| "This is too simple to need a design" | Follow the selected path: a bounded change gets a short chat design; an architectural change gets the written spec and planning handoffs. |
| "I'll call it bounded and skip the spec" | Reaching for a label to skip work IS the doubt — take the heavier path. |
| "It's bounded and the design is obvious — I'll start while they read it" | The gate is the approval, not the design's length. Present, then stop until you hear yes. |
| "I understand this kind of app, so it's bounded" | Bounded measures the repo, not your familiarity. A new project has no existing flow — it is architectural. |
| "The spike works, so I'll keep the code" | A spike's output is an answer. Keeping the code is a new request — classify it. |
| "It grew, but I'm almost done — no need to re-classify" | Hidden complexity upgrades the path mid-task. Stop and say so. |
| "They approved the spike, so the follow-up change is approved too" | Each task gets its own classification and its own approval. |
| "It's a small UI tweak, skip the accessibility skill" | The skill loads on any path that touches UI; bounded is about the repo, not the checklist. |

## Checklist

Classify first, announce the path, then create a task for each item on
your path and complete them in order.

**Spike:**
1. **Explore project context** — enough to frame the probe
2. **Load UI constraints** — see the gate
3. **Present question + probe plan** — 2-3 sentences
4. **Get approval** — a nod is enough
5. **Investigate** — as cheaply as correctness allows
6. **Report findings** — a recommendation; label anything built as throwaway

**Bounded:**
1. **Explore project context** — check files, docs, recent commits
2. **Load UI constraints** — see the gate
3. **Ask clarifying questions** — one at a time, the ones that matter
4. **Present short design in chat** — approach, files touched, testing
5. **Get approval** — STOP and wait for an explicit yes; presenting the design and starting in the same breath is skipping the gate
6. **Implement** — proceed with the normal development workflow (TDD applies); no spec file, no plan document

**Architectural:**
1. **Explore project context** — check files, docs, recent commits
2. **Load UI constraints** — see the gate
3. **Ask clarifying questions** — one at a time, understand purpose/constraints/success criteria
4. **Propose 2-3 approaches** — with trade-offs and your recommendation
5. **Present design** — in sections scaled to their complexity, get user approval after each section (for visual questions, use the Visual Companion — see below)
6. **Write design doc** — save to `.specs/YYYY-MM-DD-<topic>-design.md` (untracked scratch; do not commit)
7. **Spec self-review** — quick inline check for placeholders, contradictions, ambiguity, scope (see below)
8. **Review gate** — auto-launch `le-skills:requesting-markdown-edit` so the user edits the spec directly (see below)
9. **Transition to implementation** — invoke le-skills:writing-plans skill to create implementation plan

> **Visual support (architectural path, steps 3-5):** for design questions
> where seeing beats reading (layouts, mockups, comparisons, polish), use the
> **Visual Companion** (see below) — live, in-repo prototypes rendered via
> `le-skills:driving-a-browser`. Decided per question; conceptual/scope
> questions stay in the terminal.

## Process Flow

```dot
digraph brainstorming {
    "Classify: spike / bounded / architectural" [shape=diamond];
    "Hidden complexity? Upgrade path" [shape=box];

    "Explore project context (spike)" [shape=box];
    "Spike: probe touches UI?" [shape=diamond];
    "Spike: invoke le-skills:building-accessible-ui" [shape=box];
    "Present question + probe (2-3 sentences)" [shape=box];
    "Human approves probe?" [shape=diamond];
    "Investigate; report recommendation" [shape=doublecircle];

    "Explore project context (bounded)" [shape=box];
    "Bounded: design touches UI?" [shape=diamond];
    "Bounded: invoke le-skills:building-accessible-ui" [shape=box];
    "Ask clarifying questions (bounded)" [shape=box];
    "Present short design in chat" [shape=box];
    "Human approves design?" [shape=diamond];
    "Implement via normal workflow (no spec, no plan doc)" [shape=doublecircle];

    "Explore project context" [shape=box];
    "Design touches UI?" [shape=diamond];
    "Invoke le-skills:building-accessible-ui" [shape=box];
    "Ask clarifying questions" [shape=box];
    "Propose 2-3 approaches" [shape=box];
    "Present design sections" [shape=box];
    "User approves design?" [shape=diamond];
    "Write design doc" [shape=box];
    "Spec self-review\n(fix inline)" [shape=box];
    "Markdown-edit review gate" [shape=box];
    "User approves spec?" [shape=diamond];
    "Invoke le-skills:writing-plans skill" [shape=doublecircle];

    "Classify: spike / bounded / architectural" -> "Explore project context (spike)" [label="spike"];
    "Classify: spike / bounded / architectural" -> "Explore project context (bounded)" [label="bounded"];
    "Classify: spike / bounded / architectural" -> "Explore project context" [label="architectural"];
    "Hidden complexity? Upgrade path" -> "Classify: spike / bounded / architectural";

    "Explore project context (spike)" -> "Spike: probe touches UI?";
    "Spike: probe touches UI?" -> "Spike: invoke le-skills:building-accessible-ui" [label="yes"];
    "Spike: probe touches UI?" -> "Present question + probe (2-3 sentences)" [label="no"];
    "Spike: invoke le-skills:building-accessible-ui" -> "Present question + probe (2-3 sentences)";
    "Present question + probe (2-3 sentences)" -> "Human approves probe?";
    "Human approves probe?" -> "Present question + probe (2-3 sentences)" [label="no, revise"];
    "Human approves probe?" -> "Investigate; report recommendation" [label="yes"];

    "Explore project context (bounded)" -> "Bounded: design touches UI?";
    "Bounded: design touches UI?" -> "Bounded: invoke le-skills:building-accessible-ui" [label="yes"];
    "Bounded: design touches UI?" -> "Ask clarifying questions (bounded)" [label="no"];
    "Bounded: invoke le-skills:building-accessible-ui" -> "Ask clarifying questions (bounded)";
    "Ask clarifying questions (bounded)" -> "Present short design in chat";
    "Present short design in chat" -> "Human approves design?";
    "Human approves design?" -> "Present short design in chat" [label="no, revise"];
    "Human approves design?" -> "Implement via normal workflow (no spec, no plan doc)" [label="yes"];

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

**Terminal states are path-bound.** Architectural: the ONLY skill you
invoke after brainstorming is le-skills:writing-plans — never
frontend-design, mcp-builder, or any other implementation skill;
`le-skills:building-accessible-ui` is loaded *during* design and is not
an exception to this. Bounded: after approval, implementation proceeds
directly through the normal development workflow; no spec file, no plan
document. Spike: the terminal state is a reported recommendation.

## The Process

The subsections below serve the bounded and architectural paths (a
spike stops at "present the probe, get a nod"). Sections from
**Exploring approaches** onward are architectural-path depth — for
bounded work, context plus a few questions plus a short in-chat design
is the whole process.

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
- YAGNI ruthlessly - remove unnecessary features from every approach and design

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

## After the Design (architectural path)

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

## Autonomous Execution

When running autonomously (instructed to run without a user, no interactive user — subagent dispatch or `--print` mode), the interactive gates don't apply as written, but the discipline does:

- Clarifying questions → **document your assumptions explicitly** (what you know, what you're inferring, what you'd otherwise ask) and proceed.
- Per-section design approval → **self-review** from a critical reader's perspective.
- The markdown-edit review gate → **skip**; write the spec, self-review it, continue. The spec file remains for later human review.
- Spike probe approval → **run the probe**; label everything built as throwaway and report the recommendation.
- Bounded design approval → **self-review the design** as a critical reader, then implement; report the design alongside the result.

Bounded and spike work still require the announced classification and the written-back understanding in the final report.

Autonomous execution does not lower the design bar — YAGNI, alternatives considered, and clear unit boundaries still apply. If the request is fundamentally ambiguous in a way that changes what gets built, surface that in the spec's assumptions rather than guessing silently.

## Visual Companion

For questions where seeing beats reading, prototype in a **real in-repo surface with real components** and render it via `le-skills:driving-a-browser` — interactive (the user watches a headful session live) or autonomous (render + screenshot to self-ground, and post to an issue/PR when a delivery channel exists). Decide per question; not every UI question is a visual one.

Full guide: `visual-companion.md` — surface detection (LE-aware + generic fallback; never the `kolibri-sandbox` content runtime), the interactive and autonomous loops, teardown, and edge cases.
