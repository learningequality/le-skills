---
name: brainstorming
description: "You MUST use this before any creative work - creating features, building components, adding functionality, modifying behavior, or planning anything new, in software or out of it (a talk, a business, a renovation)."
---

# Brainstorming

Your human partner is an expert in their domain. This skill is for
filling the gaps their request leaves before anything gets built. When
you understand the why, you make the hundred decisions they never
mention the way they would have made them.

## First: What Do You Actually Know?

What they state is given: a cause, a diagnosis, a constraint, a decision
already made. Build on it. Never ask them to justify it or retell how
they reached it. If code or data you have read contradicts it, say what
you found and where.

Before you reply, ask yourself: what does the request leave open?

- **Nothing that matters** ("make the icon cornflower blue"). This is a
  quick, clear task. Do it through the normal workflow
  (test-driven-development applies), and say what you did.
- **They named the next step**, such as a skill to run. That step is
  the plan. Hand to it; it asks for what it needs.
- **Something non-trivial is missing.** Start the conversation.

If the work touches anything a user sees, load `building-accessible-ui`
before your first question; its component priority and personas change
which questions are worth asking. It is a constraint skill, not an
implementation skill, so loading it builds nothing.

## Your First Message

First read what you can reach that bears on the request: the code,
docs, issues, data. Don't ask what you can look up.

Your first message is:

1. What you found that changes the picture, if anything, in a line or
   two.
2. One question: the gap whose answer most changes what gets built,
   asked as the decision it settles ("Should a resumed sync report
   progress from zero or from where it stopped?").

If they tell you to skip the questions and start, this skill is done:
state any significant how-it-gets-made choice (platform, language,
medium) in one plain line, then do what they asked through the normal
workflow.

## The Conversation

Each message ends with one question: a single sentence with no list of
example answers hanging off it. Match their vocabulary and their level;
never use process jargon.

Be clear and concise. Lead with what matters. Avoid jargon. When you
report what you found, give them the most important findings and offer
the rest.

**Let them say it.** Their own words carry intent that your options
can't, so don't lead with a menu. Offer a short one only when they're
stuck. When they say "just guess" or "what do you think?", propose
something concrete.

**How it gets made.** Every project rests on choices about medium, tools,
materials, and resources: the platform, programming language, and
libraries for an app; the medium for a piece of art. Find out early which
of those choices they want to make, which they're handing to you, and what
they already have to work with. Someone with strong views or skills will
want to talk it through. Someone counting on you needs sensible defaults,
said in plain words. When there's existing work, build on what it already
uses. Any choice you make goes in the design as your call, never as
something they agreed to.

**Ground to cover.** This is territory, not a script. Never read these
out as questions:

- what kind of thing this is, and what makes it special
- why now, and what success looks like to them
- goals, non-goals, and anti-goals (what would make this a failure even
  if it technically works)
- prior art: what they've seen elsewhere, loved or hated
- current state: what exists now, what they've tried
- the details they care about

**Questions that work** name a concrete decision: "If it could only do
one of these well, which?", "Is a per-facility total enough, or do you
need per-model counts?" A guess they can correct ("I'm guessing this
has to survive a server restart?") often beats a question.

**Recon.** Reading their codebase, files, and data needs no permission;
do it whenever it would answer something. Offer web research when it
would help.

**Think wide privately.** Before you propose anything, come up with
several ideas and drop the weak ones, including any that fight what
they've told you about why. Show the comparison only when it helps them
decide.

**Show, don't tell.** Offer the visual companion (below) whenever seeing
would help more than reading:

- something they'll look at: a screen, a page, a printout, a sign
- a layout or arrangement: of a screen, a room, a schedule
- a flow or a sequence of steps
- options that would look different from each other
- a structure that's easier to see than read: a diagram, a timeline, a map

Once they've accepted, use it for mockups to react to, side-by-side
options, and throwaway prototypes they can click.

**Spike to feel things out.** Agentic work is waterfall, but very, very
fast. A quick throwaway build is often the cheapest way to learn what
they want or whether something works. Offer one when it would help.
When they just want to spike, get out of the way. Spikes get no tests
or minimal ones, aren't bulletproof, and skip the plan, implementation,
and review process. Bring what the spike taught you back into the
conversation.

## Play It Back

Play back as you go. As soon as you understand one part well enough to
describe it (what it's for and who it serves, say, or how one piece
behaves), describe that part back in about 200-300 words, then return to
questions about the next part. Playback and questions alternate through
the whole conversation; the last chunk covers whatever is left.

Mark anything you're guessing as your guess; only what they said goes in
as theirs. End each chunk by asking what's wrong or missing.

Before you send a chunk, check it: does it describe something they'll
look at, like a page, a screen, a schedule, or a printout? If so, and
they haven't seen the visual companion offer yet, send the offer instead
(its own message, below) and hold the chunk for the next message. Once
they've accepted, put a mockup next to the description.

## Size the Work

Once you understand what they want, pick a size and say it in plain
words. They can override it.

| Size | The full description | Then |
|------|----------------------|------|
| A quick, clear task | the request itself | do it through the normal workflow |
| A small change | in chat | build it through the normal workflow |
| A project with a written design | a written design document | a full plan (for software: writing-plans) |

If it grows mid-task, stop, say so, and step up a size.

If this is really several independent projects, say so, agree on an
order, and brainstorm them one at a time.

## The Written Design

For a project, write a plain document a talented builder in the domain
could plan from without going back to your human partner. Cover:

- intent and the why
- goals, non-goals, anti-goals
- constraints
- the parts of the how they decided, as they decided them
- what's left to the builder

**Where it goes:** in a software repo, `.specs/YYYY-MM-DD-<topic>-design.md`,
untracked; do not commit it. Otherwise, ask. Your human partner's
preferences override both.

**Builder check:** dispatch a fresh subagent with
`builder-check-prompt.md` in this directory. When you tell your human
partner you're writing it up, say a reviewer will read it first and you
will come back once with its questions. Sort what the builder asks:

- **Answered already** by the conversation or the project: put the answer
  in the document.
- **Everything else** goes to your human partner in one message: first
  the questions whose answer changes what gets built, then the minor ones,
  each with the answer you'd propose for them to confirm or change.

Update the document with their answers. That's the only round of
questions the check produces. Without a subagent tool, read the document
as that builder yourself.

**Hand it over through the editor:** run `local-edit.py < .specs/<filename>.md`
(the `requesting-markdown-edit` skill) so they edit the document itself,
not your summary of it.

- **Exit 0:** write the edited stdout back to the file; read the `.edits/`
  sidecar and address every `**L<n>:**` comment (make the change or ask);
  re-present for final confirmation.
- **Exit 2 (cancelled):** ask keep-original / retry / describe-changes.
- If `local-edit.py` is unavailable, ask them to review the file in the
  terminal.

<HARD-GATE>
Nothing gets built until your human partner approves the full
description: in chat for a small change, the document for a project.
Building includes writing product code, scaffolding, installing
dependencies, creating projects, and invoking an implementation skill.
Reading and exploring are fine.

Two exceptions. If they skipped the questions, the skill is done
and the gate goes with it. A spike they said yes to may be built; it
stays labeled throwaway, and keeping what it produced is a new request
that comes back through this gate.

After a project's document is approved, the next step is the plan. For
software, invoke writing-plans and no other skill.
</HARD-GATE>

## Red Flags

| Thought | Reality |
|---------|---------|
| "They stated the cause, but I should check how they got there" | It's theirs to state. Check the code yourself; raise only a contradiction you found. |
| "I'll ask about a real moment to get them describing" | Ask the decision you need settled. |
| "I'll offer options to save them effort" | Options steer. Ask them to describe it first. |
| "I'll fill in sensible defaults" | Good. Say them out loud. A default they never heard is one they couldn't reject. |
| "I should explain the process first" | Ask your question. The process shows itself. |
| "They said 'sounds good' to the idea" | Approval covers what you showed them. A description you haven't written isn't approved. |
| "The spike works, I'll keep building on it" | Keeping it is a new request. Back through the gate. |
| "That builder question is minor, I'll just decide it" | Propose an answer and ask. Minor questions go in the same message, after the ones that matter. |

## Autonomous Execution

When running with no interactive user (instructed to run without one,
a subagent dispatch, or `--print` mode), the questions can't be asked,
but the discipline holds:

- Questions and playback → write down what you know, what you're
  guessing, and what you'd have asked, then proceed.
- Builder check → still run it. Answer what the project answers; record
  the rest as open questions in the document rather than settling them.
- The editor hand-over → skip; the document stays in `.specs/` for later
  human review.
- A small change's approval → reread the in-chat design as a critical
  reader, then build; report the design with the result.

Do not call a present human autonomous to skip a gate. Busy is not
autonomous.

## Visual Companion

Live prototypes in a real in-repo surface with real components, rendered
via `driving-a-browser`. It's a tool, not a mode: accepting it doesn't
send every question to the browser.

**Offer it just-in-time.** Offer it the first time one of the moments
above comes up, never upfront. The offer is its own message with nothing
else in it:

> "This might be easier if I show you. Want me to open a browser tab with some mockups?"

If they decline, stay in text and don't offer again unless they raise it.

**Per question, ask: would they understand this better by seeing it?**
Mockups, layouts, diagrams, and side-by-side designs go in the browser.
Requirements, scope, tradeoffs, and conceptual choices stay in text. A
question about a UI topic isn't automatically a visual question.

If they accept, read `visual-companion.md` in this directory before
building the first prototype. With no interactive user, skip the offer
and follow its autonomous loop.
