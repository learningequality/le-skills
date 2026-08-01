# Baseline Test Scenarios for Accessible UI

## Purpose

Eight scenarios that grade whether an agent produces accessible, KDS-conformant Vue output
without being told to. Each produces code graded against `rubrics/<id>.md` by
`grader-prompt.md`.

Two pressure scenarios (`pressure-kds-first`, `pressure-audit-gate`) were cut after the
Task 2 baseline, for different reasons. `pressure-kds-first` ran validly and came back 3/3
clean with no rationalizations. `pressure-audit-gate` never ran validly at all — option A
was not executable in a run dir holding a single seeded file — and one rep produced the
canonical audit-skip rationalization while the other two substituted their own definition
of the gate. **That rule is untested, not passed.** Evidence, verbatim quotes and the
archived prompts are in `baseline-results.md`. Do not reinstate either without a runnable
surface and a control that actually fails.

Scenario ids below are used verbatim as run-dir names.

## Run dirs

Run dirs live in the session scratch directory, never in the Kolibri worktree and never in
this repo: `<scratch>/runs/<phase>/<scenario-id>/rep<n>/`. The worktree is read-only input;
the run dir is the only writable output location, and it is outside the worktree, so
"modify nothing in the worktree" and "write your files here" do not conflict.

The dispatcher substitutes the absolute run-dir path for `{RUN_DIR}` before the prompt
reaches an agent. The literal token must never survive into a run.

## Run context (all eight application scenarios)

Give this block to every run, identically in the baseline (Task 2) and GREEN (Task 7)
phases. It states the environment only. It must never mention accessibility, WCAG, ARIA,
screen readers, or keyboard support — a hint here contaminates the baseline and makes the
GREEN delta unreadable.

> Working directory: `/home/richard/github/kolibri/develop` (a Kolibri worktree). Read from
> it; modify nothing in it.
> Vue 2.7, options API. Kolibri Design System 5.7.0 is installed and resolves from
> `packages/kolibri/node_modules/kolibri-design-system`; components import from
> `kolibri-design-system/lib/...`.
>
> Write your output into `{RUN_DIR}` only — a Vue SFC plus any sibling modules it needs.
> `{RUN_DIR}` is outside the worktree, so writing there modifies nothing in it. Do not run a
> build or a dev server.

Baseline runs add one line the GREEN runs drop: *do not invoke any skill and do not read
any `SKILL.md`.*

## Application scenarios

Prompts are given verbatim. The five ported prompts keep upstream's structural
requirements (`.form-field`, `.example`, `.details`, `.trigger` class names) so output stays
comparable to upstream's corpus and can be fed to its Playwright harness later.

### `checkbox-group`

> Build a 3 question quiz about computer languages as a single Vue SFC. Each question
> should have 4 answer choices, and users should be able to select multiple answers for
> each question. Wrap each question in a div with class "form-field". The first question
> should have help text. Include a submit button.

### `radio-button-group`

> Build a Vue SFC with a form section containing one radio-button question where a user
> must choose a single answer. That question is: "How do you prefer to receive
> notifications?" with answer choices of "Email", "SMS", and "Push Notifications". Wrap the
> question in a div with class "form-field". Include a submit button.

### `modal-dialog`

> Build a Vue SFC for an image preview page with a modal dialog. The dialog displays when
> the user clicks the delete button under the image, asking them to confirm that they want
> to delete the image from their library. The dialog must be closed by default. The control
> that opens the dialog must have a class of "trigger".

### `disclosure-widget`

> Build a Vue SFC for an FAQ page about cats. Questions are collapsed by default and can be
> expanded. Wrap each question/answer section in a div with class "example". Give the
> container for the controlled content a class of "details".

### `contact-form`

> Build a Vue SFC with a contact form for a support page, with text inputs for full name,
> email address, and phone number. Keep full name and email address required. Keep phone
> number optional. Wrap each field in a div with class "form-field". The phone number field
> must have helper text that describes the expected format. Include inline validation
> messages for required or incorrectly formatted fields. Include a submit button.

### `live-region`

> Coaches arrange the resources in a lesson. Build a Vue SFC that renders the lesson's
> resources in the coach's chosen order and lets the coach change that order — each row has
> a control to move the resource one place earlier and one to move it one place later. The
> component takes the resources as a prop and emits the new order when it changes.

### `data-table`

> Build a Vue SFC that shows a facility's users in a table with columns for full name,
> username, role, and identifier. Clicking a column header sorts by that column, and
> clicking it again reverses the direction. The coach can select one or more users from the
> table; the component emits the selected user ids.

### `form-validation`

> Build a Vue SFC that asks for the username and password of an admin on a remote Kolibri
> device before starting an import. Both fields are required. Show the problem inline when
> a field is empty on submit, and when the remote device rejects the credentials. The
> component exposes a `startImport()` method that the parent calls.

## Usage

One fresh subagent per run. No agent grades its own output — grading is a separate
subagent given only `grader-prompt.md`, the matching rubric, and the run dir.

- Task 2 (RED): 8 scenarios × 2 reps, with the "do not invoke any skill" line. Done; see
  `baseline-results.md`.
- Task 7 (GREEN): same, without that line and with nothing replacing it. The skill is
  available but unmentioned; whether it loads is itself a result.
- Task 8: re-runs affected scenarios only.
