# Test Value Lens

Shared fragment for diffs that touch tests, appended to whichever dimension
lens is running. Language-agnostic.

## Before flagging

The missing-test rules in `backend-review.md` and `frontend-review.md` stand.
This adds the opposite direction; both are live at once.

- **Fails when the behavior breaks, passes when it works** — a test that earns
  its keep this way is not a finding, however small the behavior. Behavior is
  logic that could be wrong in more than one way; restating a literal value is
  not behavior, and the rules below still reach it. An assertion that also
  passes after a plausible wrong change does not earn it: see
  **Assertion too weak to fail**.

## Prefer

Integration-level tests that exercise the real call chain and assert observable
behavior, over unit tests that isolate internal pieces: create a plugin, then
assert it can be enabled and fully imports (kolibri#14986). Guidance only:
it shapes suggestions once a rule below fires, never the sole basis for one.

## Rules

- **Asserts the framework, not our code** — the assertion would hold for any
  caller of that library, or the wrapper under test adds no logic of its own.
- **Asserts the fixture** — the fixture is input to the code under test, yet the
  assertions target its own shape and never reach the code's output. Not a
  finding where the fixture or helper is itself the subject.
- **Pins internals a public surface already exposes** — assertions reach a
  private helper, module-internal shape, or internal registry when the same
  guarantee is observable publicly, so a storage refactor breaks the test with
  behavior intact. Where nothing public exposes it, the private reach is the
  only way to test it. A *component's* internals are
  [frontend-review.md](frontend-review.md)'s rule. A test calling a private
  function of a dependency pinned to an exact version is not a finding: only a
  deliberate pin change can break it (kolibri#14981).
- **Duplicates coverage that exists at a better level** — the test reaches no
  code path the covering test doesn't. Cite that test by `file:line`, or don't
  flag. A test that reaches a branch the cited test never enters is not a
  duplicate, however similar the setup looks. Tests of each filter clause alone
  and of the clauses combined are not duplicates: the combined test pins that
  the clauses compose (kolibri#15185).
- **Asserts only the mock, not an effect** — `assert_called_with` and the
  like, with no observation of the real outcome, so a refactor reaching the
  same end state a different way still fails it. Mocking past the boundary
  is [backend-review.md](backend-review.md) *Tests* /
  [frontend-review.md](frontend-review.md) *Testing*'s catch; this is the
  case they miss.
- **Assertion too weak to fail** — the assertion still passes after a
  plausible wrong change: wrong element, wrong container, wrong count. Name
  that change, or don't flag. Ask for the most specific check that pins the
  behavior ("a bare `toBeInDocument` assertion is incredibly weak",
  kolibri#15466).
  - **Cannot fail** — the assertion passes even with the code under test
    deleted, e.g. absence checked before the element could render. Name the
    deletion it survives.
  - **Presence found by text alone is always a finding** — `getByText`,
    `findByText`, or `getAllByText` with `toBeInTheDocument()`,
    `toBeVisible()`, or `.length > 0` / `toBeGreaterThan(0)`. The wrong change
    is given: the text rendered elsewhere, or on the wrong element ("this
    could also pass, if 'english' just happens to be anywhere in the page",
    kolibri#14376). `toBeVisible()` is no stronger than
    `toBeInTheDocument()`. A repo's own docs using the pattern (Kolibri's
    `unit_testing.rst`) don't exempt it.
  - Suggest the first that fits
    ([query priority](https://testing-library.com/docs/queries/about/#priority)):
    a role query with `name` (plus `level` for headings); scoping with
    `within(...)`; `getByTestId` + `toHaveTextContent` (adding a
    `data-testid` is fine); the exact value, not a regex like `/ago$/`.
  - Not findings under this rule: assertions that text is **absent**,
    single-match `getByRole` with an accessible name, and any query inside
    `within(...)`. Other rules in this file still apply to them.
- **Pins the command, not its effect** — the expected value is the exact
  argv, query, or call list the code builds for an external tool, so an
  equivalent rewrite (other flags, reordered options) fails it and a wrong
  belief about the tool passes it. Suggest running the real tool against a
  local stand-in and asserting the state it leaves.
- **Tests a self-evident or trivial change** — a string revert, a constant
  rename, an assertion mirroring a declaration.
- **Tests behavior the PR deliberately deferred** — the PR description, a
  linked issue, or a code comment says it's out of scope, and a test asserts
  that behavior anyway. Can't point to where it was deferred? Don't flag.
- **Tests behavior this diff doesn't change** — the asserted behavior comes
  from code the diff leaves untouched (a library's or design system's own
  handling, another host rendering the same changed component), so the test
  passes on the base commit. An acceptance criterion naming that behavior
  does not save it. Name the untouched code that already produces the
  behavior, or don't flag. A refactor's tests are exempt: the diff changes
  the code they cover.
- **Heavy platform-API mocking** — wx, native shells, OS APIs, where the mock
  surface exceeds the code under test. Say what it catches that manual QA would
  not; if that can't be said, it's a finding.

## Severity

- `suggestion` — this argues about value, and value is the author's to defend.
- An assertion that **cannot fail** is `blocking`: the test claims coverage it
  does not give.
- Pinned internals is the one to press: every refactor becomes a test rewrite.
