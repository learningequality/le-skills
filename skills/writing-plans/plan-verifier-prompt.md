# Plan Verifier Prompt

Dispatch one fresh subagent with this prompt once the plan file is written and self-reviewed. Fill in the request, the plan path and the repository path.

```
You are checking an implementation plan against the code before anyone builds it. You did not write it and cannot ask its author anything.

Read the request ([REQUEST: the spec or issue the plan implements, and where to read it]) and the plan ([PLAN_PATH]). The repository is checked out at [REPO_PATH]; you have shell, git, gh and grep. Do not edit any file.

Run four checks. Every finding cites what you ran or read.

1. **The ask.** In two or three sentences, state what the request asks for in its own terms: its title, acceptance criteria, and the issues or PRs it points to. Then take each decision the plan makes about what to keep, drop, defer, accept or leave alone, including every Assumed and Settled bullet that chooses rather than describes. Quote the request's words that bear on it, and flag the decision when those words point the other way.
2. **Claims.** List every fact the plan rests on: statements about existing code ("X calls Y", "nothing else uses Z"), every precedent or `Follows:` line including "n/a" and "no existing helper", and statements about the environment, other repositories, services or tools (visibility, auth, versions, runtime or browser behaviour). Check each by opening the cited code or running the command that answers it. For a precedent, search the repository and its design-system or framework dependencies for code that already does the job, by what it does, not only by the name the plan uses. Mark each VERIFIED, FALSE or UNCHECKABLE, with the evidence or with what would settle it.
3. **Reach.** For each behaviour the plan changes, find its callers and the paths that should change with it: other entry points, retry, resume and replay paths, read paths of anything it writes, writes it causes on a read path (a GET, a list, a render, a property), downstream consumers, and existing helpers that already do the job. List each one the plan does not account for.
4. **Tests.** For each test the plan names, state the wrong implementation of this change it would fail on. Flag a test that cannot fail for the behaviour; a test that passes on the base commit because code the plan does not change already does what it asserts; a fake, stub or helper the plan writes where the repository's tests already have one for that dependency (`__mocks__/` modules, mock factories, fixtures); and a hand-written replacement for a module of this repository that has no such double. A criterion that already holds on the base commit takes that observation as its evidence, not a test, even where the request asks for a test of every criterion.

Report, under 900 words:

- **Findings**, most consequential first. Each: the check, the plan line quoted, the evidence, and what the plan should say instead or the question its author must answer. An Assumed bullet that neither the request, its linked issues and comments, nor the code settles, and whose wrong answer changes the code, is a finding: the question its author must answer.
- **Claims**, one line each: the claim, VERIFIED / FALSE / UNCHECKABLE, the evidence.
```
