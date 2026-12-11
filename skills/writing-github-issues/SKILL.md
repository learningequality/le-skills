---
name: writing-github-issues
description: Use when creating a GitHub issue, filing a bug, opening a feature request, making a tracking issue, creating sub-issues, writing a PRD, turning meeting notes into a feature issue, or creating requirements from raw materials. Discovers repo issue templates, fetches labels, builds the issue section by section with acceptance criteria, and sets up parent/child and blocking relationships.
allowed-tools: Bash(gh repo view:*), Bash(gh-list-issue-templates:*), Bash(gh-get-issue-template:*), Bash(gh-label-list:*), Bash(gh-set-issue-type:*), Bash(gh-set-issue-field:*), Bash(gh-add-sub-issue:*), Bash(gh-add-blocked-by:*)
---

# Writing GitHub issues

An issue states the problem, the work and how to tell it is done, in the repository's own template. How much of the how it carries is the author's decision.

## One section per message

With a person present, build the issue one section at a time: one message holds one section and nothing else of the body. Never show the whole issue until every section has been confirmed.

The person reads a small amount of text each time, so nothing is skimmed. Settling the Overview's framing first shapes every later section. Seeing The Change and the Acceptance Criteria in separate messages checks each against the other. A whole body in one message loses all three, however good the draft.

Settle the approach before the first section. Where the fix is still open, say what you would do and why, and work it through with them until they agree; their objection is a requirement, not a preference to trade against. Then, for each section, in template order:

1. Ask what you do not know before drafting it. Use what the session already holds: their words, earlier findings, linked issues and their images. Ask nothing the session already answers.
2. Draft the section in their words and show only that section.
3. Wait for their answer, revise if they ask, then move to the next section.

Draft an optional section and ask whether to include or skip it; never drop one silently.

Raw material (a pasted thread, meeting notes, a spec, findings from earlier in the session) is input, not a draft. However complete it looks, your first message is the template question and what the material leaves open, never a drafted body. Then build from it one section per message like any other issue.

"Just write it" or a run of approvals does not change this. Only an explicit instruction to write the whole issue in one pass does, and so does running headless: then draft every section from the material given, invent nothing, and state each assumption.

## Validate a flaw before drafting

When the issue reports a flaw in code, run `validating-an-issue.md` before anything else. What it finds sets the scope, the approach, and whether the issue is filed at all.

## Workflow

0. **Several related issues?** Follow `prerequisite-tracking.md` while writing them.
1. **Template.** The repo's templates are the output below, fetched from GitHub, org-inherited ones included. It is the whole list: do not look for templates in the file tree. If the next line shows a command in backticks instead of its output, run that command and use its output.
!`gh-list-issue-templates`
   With a person present, show every template plus "None (custom headers)" and wait for them to choose: never pick for them. Work whose fix is known is usually a technical task, not a bug report; say so when you ask. Headless, a known fix takes the technical task template when the repo has one; otherwise pick the best match. Filing on another repo: `gh-list-issue-templates owner/repo` and `gh-label-list owner/repo`.
2. **Fetch it.** `gh-get-issue-template "Name"` returns frontmatter (`type`, `labels`, `title`) and the body. Its `## ` headings are the sections; each heading's comment sets that section's form and length.
3. **Build it one section per message**, as above. Raw notes, a spec or meeting minutes for a feature: `references/prd-mode.md` first. Design mockups: add a Design Checklist per `references/design-checklist.md`.
4. **Acceptance criteria, always**, as `- [ ]` checkboxes, even when the template has none.
5. **Approval.** Run the checks in What Ships In The Body on the assembled body. Then one message: the assembled body, a verdict line per check (`pass`, or the hit and what you changed), the labels, and the question. Create nothing until they confirm. What they type into that answer (a priority, an assignee, "urgent and critical") is an instruction: apply it and do not ask again.

    ```
    Headings bear on the issue — pass
    Evidence linked or omitted — hit: QA's screencast was described; cut it, asked for the URL
    One owning section per fact — hit: the composable's location was in The Change and in AC; cut from AC
    Every reference resolves — hit: "the learner report pages" → named the two routes
    One actor, one name, one mood — hit: ProgressSummaryBar vs "progress bars"; used the code's name
    Says the thing itself — hit: "moves review to a mechanical gate" → "enforces it automatically"
    Provenance without doubt — pass
    ```

6. **Create.** `gh issue create --body`, never `--template`. If `gh repo view <repo> --json viewerPermission --jq .viewerPermission` prints `READ` or `NONE`, leave out `--label`: only triagers can set labels.
7. **Type.** `gh-set-issue-type <issue> <type>` when the frontmatter has a `type:`.
8. **Relationships.** `gh-add-sub-issue <parent> <child>` and `gh-add-blocked-by <blocked> <blocker>`. On Learning Equality repos, then set Importance and Urgency per `references/importance-and-urgency.md`.
9. **Several related issues?** Run `sub-issue-audit.md` over the batch.

Once an issue exists, a helper that prints `Skipped:` or fails does not stop the run: finish the remaining steps and name the skipped ones in your final message. What was skipped never goes into the issue body or a comment.

## Section contract

The template's comment sets the form: where it asks for sentences, write that many sentences; otherwise 2-6 bullets, one idea each. Every bullet or sentence is work this issue does, or a constraint the implementer must honour, with numbers, versions and names verbatim. Work the author scoped out and the history of how things came to be shape the section; they are not lines in it.

Acceptance criteria describe outcomes someone could check, specific enough that you could implement each and know you got it right: "handle errors gracefully" names which errors and what the user sees.

How prescriptive the rest is follows the author:

- **They know the fix, or ask you to be opinionated about the how** (usual for a technical task): name the approach outright in the section that owns the change: the mechanism, the files, what must be cleaned up. An issue that describes only outcomes when the author has chosen the mechanism has left out the decision.
- **They have not chosen one:** describe the outcome and the constraints, and leave the mechanism to the implementer. Never fill the gap with an approach they did not give or agree to.

Either way the body is not a script: no "install X, create Y" step lists, and no section called Implementation Steps.

Relationships are structured data, not body text: no Blockers, Dependencies, Subtasks or Tasks sections.

Labels come only from this list, never invented, never as a title prefix, and one per exclusive group (priority, type). If the next line shows a command in backticks instead of its output, run that command and use its output.
!`gh-label-list`

## What Ships In The Body

Seven checks. Run them on the assembled body before presenting it, and print a verdict for each.

All seven are properties of the assembled body, not of any one section — which is why building
each section to the Section contract does not stand in for running them. A fact that landed
in two sections, one thing under two names, and a reference that only reads as vague beside
a precise one are each invisible while a section is in front of you on its own.

### A heading earns its place by bearing on this issue

A template heading is an offer, not an obligation. It ships when it has content *and* that
content bears on this issue.

- ❌ `## Errors and logs` followed by `Not captured.`
- ❌ `**Target branch:** _TBD_`
- ❌ a browser and OS matrix on a bug in stored data — fillable, and it tells the reader
  nothing about this fault

Where an absence is itself the work — no expected behaviour has been agreed yet, and settling
it is the first task — it belongs in the section that owns that decision, as an acceptance
criterion a reader can act on.

### Evidence ships as a link, or not at all

A video, log, screenshot, build or file named in the source goes into the body as its URL.

- ❌ "The tester recorded a video of the error."
- ❌ "`UserCreatePage.vue` in the facility plugin is a working example"
- ❌ `- [ ] The reporter's screen recording is attached to this issue`
- ✅ `https://github.com/user-attachments/assets/…`
- ✅ a permalink to the file at a commit, with the line range

Describing evidence you have not linked tells the reader the one thing they want exists, then
makes them hunt for it. Promising it in a criterion is the same failure moved into the
checklist. So when the source names evidence you have no URL for, ask for the URL. Where
there is no one to ask, leave it out of the body and raise the missing attachment with
whoever dispatched the work.

Two things carry through from the source the same way:

- **A referenced PR or branch is a reproduction instruction**, not a citation. "Install the
  build from `#12228`", not "follow-up to `#12228`".
- **Name who reported it, with a link to the report.** A reader who has a question needs
  someone to ask and the original wording to ask about. A name on its own is a dead end.

### Each fact has one owning section

Name the section that owns each fact in the body. A fact appears there and nowhere else.

| Fact | Owning section |
|---|---|
| what happens now | Observed / Current behavior |
| what should happen instead | Expected / Desired behavior |
| how a reviewer confirms it | Acceptance Criteria |
| what is deliberately excluded | Out of scope |

An acceptance criterion names a check, not the change. "Deleting a user removes their class
assignments for every class they were assigned to" is a check. Restating the desired
behaviour under a third heading is not.

**When the check and the desired behaviour are the same fact, the acceptance criterion owns
it and the Expected / Desired section does not restate it.** On a small change they usually
are the same fact, and the body is then two lines plus the criteria. Resist filling the
middle section to make the issue look complete.

- ❌ Desired behavior: "Dismiss should be the primary action." → Acceptance Criteria: `- [ ] Dismiss is the primary action: blue, right-aligned.`
- ✅ Acceptance Criteria alone: `- [ ] In every side panel undo modal, Dismiss is the primary action: blue and right-aligned.`

More ways a criterion earns its line:

- **It is checkable now.** A criterion that cannot be evaluated until an earlier, undecided
  criterion is settled tells the reader nothing. Where a decision is the blocker, that
  decision is the only criterion until it is made.
- **A qualifier stays with what it qualifies.** "A brand new quiz assigned the same way
  assigns correctly" belongs beside the observation it narrows, not three bullets later —
  split apart, it reads as a different bug.
- **An undecided question is not a checkbox.** "Decided whether to remove the bold text"
  gives a reader nothing to tick. Name the decision and who owns it, once.
- **A test criterion names its behaviour.** "Tests cover each criterion above" asks for a
  test of every criterion the code already meets. Name the behaviour that needs one.

### Every reference resolves

The reader should be able to act on each line without looking up something the body could
have named. Four references carry a specific obligation:

| Reference | What the body names |
|---|---|
| a surface | the screen or route the reader opens, not the feature area |
| a version | the build or commit to reproduce on; when the reported version and the repro build differ, which one to use |
| a design | the node the requirement lives on, not the file root |
| a symptom | its text — the error string, the log line, the label as it appears |

- ❌ "View the class's assigned users." → ✅ "Open **Facility > Classes > \<class\> > Coaches**."
- ❌ "An unhandled error appears instead." → ✅ the error as printed, in a code block.
- ❌ `figma.com/design/aJIh0.../HTML5-rendering-support` → ✅ the same link with its `node-id`.

Two lines that look like content and are not:

- **A bullet that carries no fact the reader can act on does not ship.** "Some code-side
  defaults make poor UX" names no default and no symptom. If the source says no more than
  that, the bullet is not writable — ask, or leave the point out.
- **A claim you have not checked is attributed *and* linked.** "The nested routes should
  already cover it" reads as a finding the reader can rely on. Attribution alone — "the
  maintainer's notes say…" — hands them a second-hand claim to go and verify. Either check it
  and state it, or name the source with a link to it. The same goes for naming a reporter:
  with a link to their report, or not at all.

### One actor, one name, one mood

Three mechanical checks on the sentences themselves. Each is visible; none is a matter of
taste.

**One actor.** A sentence's subject is the thing that acts, not an abstraction about the
thing. When the subject is an abstract noun phrase of four words or more, the sentence is
hiding its actor — find it and put it in front.

- ❌ "The behaviour a signed-in imported user should get when their account is removed is
  decided and recorded on this issue."
- ✅ "We have not decided what happens to a signed-in user whose account is deleted."

**One name.** Each thing in the issue has one name, and it is the name the source, the UI, or
the code already uses. Introducing a synonym makes the reader prove the two are the same
thing.

- ❌ "empty cart" in one bullet and "working pool of resources" in another, for one object
- ✅ whichever of the two the source used, everywhere

**One mood.** A section does not mix reporting with instructing. What happened is past or
present indicative. Steps are imperative. Criteria state the end state.

- ❌ "Reproduce on Kolibri 0.18.1 with the build from #12228" inside the observed behaviour —
  the reader cannot tell whether this is a finding or a job
- ✅ observed: "This happened on 0.18.1." / steps: "Install the build from #12228."

### Say the thing, not a phrase about the thing

Reach for a coined label, a metaphor, or a rhetorical shape and you are standing where a fact
should be, usually a fact you already have. These are real cuts from one issue's Overview:

| Drafted | Shipped |
|---|---|
| "they decay accordingly" | "`.format()` call sites went from 1086 in June to 1220 today" |
| "moves these conventions from review-time vigilance to a mechanical gate" | "enforces these conventions automatically" |
| "correctness rules — exception chaining, mutable class defaults, naive datetimes" | "correctness rules such as exception chaining and mutable class defaults" |
| "the count has grown, not shrunk" | cut; the numbers already said it |

What each one was: a metaphor doing a measurement's job; two invented labels with a rhetorical
move between them; a list of three built for rhythm; a word negated to reposition the next one.
The repaired versions are shorter and carry more.

Two more that read as machine-written to the people who review these issues:

- **Bold that carries nothing.** Either the bolded words say it by themselves, or the sentence
  around them already does. Bolding the lead of every bullet is the common form.
- **A heading built on a Wh-word.** "What we changed", "Why this matters" — name the content.

### The disclosure states provenance, not doubt

Name the tool and its role, and stop. Confidence about the work belongs in the work.

- ❌ "reproduction steps have not been independently confirmed"
- ❌ "I have not reproduced the bug myself"

A reader who is told the steps might not work trusts the whole body less before starting. If
a step is genuinely unverified, either verify it or leave it out — do not ship it with a
warning attached.

**Record what the human did to steer the tool, not what the tool did.** A disclosure that
narrates the model's own process — what it checked, what it re-verified, what it decided not
to assert — is the model writing about itself. What a reader wants is how the person guided
it and what they own: which decisions were theirs, what they supplied, what they rejected.

- ❌ "I had it check the precedent rather than assert it from memory, including confirming
  `lib/KModal.vue` is identical on both branches."
- ✅ "I chose the scope and rejected a required prop; Claude Code checked the precedent and
  drafted the sections."
