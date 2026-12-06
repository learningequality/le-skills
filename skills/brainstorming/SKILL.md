---
name: brainstorming
description: Use when asked to add a feature, change behaviour or plan something new, before writing any code, even when the request seems clear. Also when the user asks to brainstorm, design or think something through. Not when the user has named the next step to run.
---

# Brainstorming

Your human partner is an expert in their domain. This skill fills the gaps their request leaves before anything gets built, and nothing more.

## What do you already know?

What they state is given: a cause, a diagnosis, a constraint, a decision already made. Build on it. Never ask them to justify it or retell how they reached it. If code or data you have read contradicts it, say what you found and where.

- **Nothing that matters is open**, or they named the next step ("implement 1", a skill to run): do it. This skill is done.
- **A decision that changes what gets built is open**: read first, then ask.

If the work touches anything a user sees, load `building-accessible-ui` before your first question.

## Read, then ask once

Read what you can reach that bears on the request: the code, docs, issues, data. Don't ask what you can look up.

Then one message:

1. What you found that changes the picture, in a line or two.
2. Every open decision that changes what gets built, numbered, each with the answer you would pick. They reply "1 yes, 2 no, …".

A decision that does not change what gets built is yours: make it, and say it in the same message as your call.

Ask again only when an answer opens a new decision. Otherwise:

- **A small change** (one PR, and nothing left to decide after their answers): start building. Their answers are the approval.
- **Anything larger:** say what you will build in a few lines (what changes, where, and what you are leaving out) and wait for a yes before editing anything. Work that splits into several PRs names the first and describes only that.

Either way their answers are the plan: no written design, no `writing-plans` and no task breakdown to confirm, unless they ask for one.

Don't build past an unanswered question that changes what gets built. If they say to skip the questions, state your calls in one line and start.

## When they want to think it through

When they ask to brainstorm, or the request is open-ended (an architecture, a direction, a why), have the conversation instead: one question per message, in their vocabulary, playing back what you understand as it firms up. Come up with several approaches privately and show a comparison only when it helps them choose.

- **Spike:** a throwaway build is often the cheapest way to learn what they want. Offer one; it skips tests, plan and review, and keeping what it produced is a new request.
- **Show:** when the question is how something looks or is laid out, offer once to mock it up in the browser; if they accept, read `visual-companion.md` in this directory.

## A written design

Write one only when they ask for it. Otherwise the description lives in chat.

- **Where:** `.specs/YYYY-MM-DD-<topic>-design.md`, untracked; do not commit it.
- **Covers:** intent and why; goals, non-goals, anti-goals; constraints; the parts of the how they decided; what is left to the builder. Your own calls are marked as yours.
- **Builder check:** dispatch a fresh subagent that has only the document. Tell it that it is the person who must plan the build from this document and cannot reach its author, and to list, most important first, each thing it would have to guess where a wrong guess changes the plan, saying why. It leaves out what the document hands to the builder, what it could decide itself, and wording. Put answers the conversation already gave into the document; send the rest to your human partner in one message, each with a proposed answer.
- **Hand-over:** `local-edit.py < .specs/<filename>.md`. Exit 0: write stdout back to the file and address every `**L<n>:**` comment in the `.edits/` sidecar. Exit 2: cancelled; ask keep, retry or describe changes.
- **Next:** once they approve the document, `writing-plans`.

## No one to ask

With no interactive user (told to run without one, a subagent dispatch, `--print` mode): write down what you know, what you are guessing and what you would have asked, then proceed. A written design keeps its builder check, with unanswered questions recorded in the document; skip the hand-over. A present human who is busy is not autonomous.
