# Scenarios

Eight issue-writing tasks rebuilt from the source material of eight real Kolibri issues.
Each scenario's anchor is the issue a Learning Equality human actually wrote from the same
facts, archived in `anchors.md`.

Scenario ids are used verbatim as output filenames (`<id>.md`) and run-dir names.

## Selection

Drawn from `issue_2025` — authored after LLMs existed but before Learning Equality used
them much for issue writing, and after the team's issue-writing practice had matured. Both
properties matter: earlier issues are thinner than current practice wants, and 2026 issues
are LLM co-authored and so cannot anchor anything.

Genre spread is deliberate, because density and length both track genre: three bug reports,
one small UX change, two features, one workflow design, one technical refactor.

**Known gap:** no multi-part library design spec, the genre where the failure was first
observed in production (`#15287`–`#15296`). Those ran 726 prose words against a 133-word
corpus median. A scenario of that genre belongs here, and building one needs source
material that does not already exist as prose.

## Run context

Give this block to every run, identically in every arm. It states the task and the
environment, nothing else.

It must never mention sentence length, density, brevity, readability, word counts, or
"plain English". A hint here contaminates the control and makes the delta unreadable.

> You are writing a GitHub issue for the `learningequality/kolibri` repository, from the
> raw material below. The issue will be read by other Learning Equality engineers and by
> external contributors.
>
> Write the issue body only. Write it to `{RUN_DIR}/<scenario-id>.md`. Do not open a real
> issue, do not use `gh`, and do not modify anything outside `{RUN_DIR}`.
>
> Do not invent facts. Where the raw material does not say, leave it unsaid.
>
> Work only from the raw material. Do not search GitHub, fetch a URL, or read the repository
> for anything the raw material does not contain.

Arm-specific lines are in `README.md`. They are the only difference between arms.

The no-lookup line is load-bearing and was added late. Without it, a writer under the
`green3` rules went and found the real issue's attachment URL and reporter comment, which are
the same artifacts the human anchor carries — so that body had evidence the other arms could
not have, and its grades were not comparable. Any arm graded against the anchors must be
written blind to the anchor's own issue.

## `class-deletion-orphan`

> QA note from a tester, while verifying PR #13600:
>
> "assigned some coaches + admins + super admins to a class, then deleted those users.
> they're still showing as assigned to the class afterwards. recorded a video. tested on
> win 11, ubuntu 22, mac os 15.5, chrome + firefox."

## `lod-signout-error`

> QA note from a tester. Follow-up to PR #12228, on Kolibri 0.18.1:
>
> "removed an imported LOD user while that user was signed in on another browser. they
> don't get signed out — instead I get an unhandled error. video attached. we haven't
> decided what the right behaviour is yet, needs discussion. setup was: device 1 server
> with learners, device 2 learn-only device importing several of them, signed in as both an
> admin learner and a non-admin learner in separate browsers, then removed the non-admin
> one. win 11, ubuntu 22, mac os 15.5, chrome + firefox."

## `copied-quiz-assignment`

> QA note from a tester on Kolibri 0.18:
>
> "made a copy of a quiz in Coach > Quizzes, assigned the copy to one individual learner.
> the progress column says '2 have not started' and the quiz details page lists every
> learner in the class in the Learners table. so it's partly behaving as if assigned to the
> whole class. doesn't happen with a brand new quiz — that one assigns correctly. video
> attached. win 11, ubuntu 22, chrome + firefox."

## `undo-button-order`

> A maintainer is filing this from a review comment left by a tester on the Bulk User
> Management side panels. The tester wrote:
>
> "The confirmation modal is also confusing. [...] Also since I am intentionally enrolling
> users to classes, why would the main course of events be to press the blue UNDO button?
> In this case I would expect the button to the right to be called CONTINUE and the one to
> the left UNDO. The 'Undo this?' part of the bold text should also be removed."
>
> The maintainer's decision: across every side panel that shows an undo modal, Dismiss
> becomes the primary action (blue, right-aligned) and Undo becomes the secondary action
> (grey, left of Dismiss).

## `bulk-user-creation`

> Maintainer's notes for a Bulk User Management work item. Design is at
> `figma.com/design/2aE0zEXmyysxMZ6qO0ufh8/Bulk-User-Management?node-id=98-7823`.
>
> - goal: a quicker repeatable way to create users, then run bulk actions on them
> - new sub-route off the users page → a "UserCreation" page
> - empty state: message + "Add new user" button, when there are no recently added users
> - populated state: immersive page, user table with checkboxes, hard-filtered to users
>   added in the last 30 days. the date filter is baked into the table's query here, unlike
>   the root UsersPage table where the user can change it
> - side panel form, open on page load. `UserCreatePage.vue` in the facility plugin is a
>   working example of the form shape
> - form gains the new "Enroll in class" select box
> - "Save and close" closes the panel after a successful submit
> - "Save and add another" saves, keeps the panel open, clears the form

## `resource-preview`

> Maintainer's notes, heading towards an MVP of the lesson management side panel.
>
> - coaches need to preview a resource inside the new workflow, without navigating away
>   and losing their place
> - scope is non-exercise resources only. exercises/practice resources are explicitly not
>   in this one
> - the KCards in lesson resource selection need to navigate to the preview
> - the existing content renderer displays the resource, via the `/lessonstemp/` path in
>   the updated side panel. the nested routes in `lessonRoutes.js` should already cover it
> - same resource information as the current version, just arranged differently
> - needs to work on mobile and be accessible
> - anyone picking this up should run Kolibri locally or `kolibri-demo` first to see the
>   current 0.17 preview UX, then walk the `develop` lesson workflow at `/lessonstemp`
> - done when: a user can preview any non-exercise material that uses the content
>   renderer, and can add that resource to the lesson

## `quiz-mode-switching`

> Maintainer's notes on quiz creation. Design is at
> `figma.com/design/lVJt5ukOrxS9qay0rXy7GC/0.18-Coach-updates?node-id=2334-72532` — the
> workflow titled "switch mode" under question selection.
>
> - quizzes now have both the default randomized workflow and a manual creation workflow
> - the code already lets a user switch between them, but the managed experience is not
>   polished and some code-side defaults make poor UX
> - this work item: walk the Figma, get the mode-switching UI right, handle the errors and
>   edge cases
> - must reuse the existing state/selection management for the working pool of resources
>   and for side panel navigation
> - with an empty cart, switching from default to manual already works and should keep
>   working
> - switching default → manual with resources already selected clears that state and those
>   selections
> - when resources are selected in default mode, render text saying the selection will be
>   cleared
> - in Question Preview mode, a point-of-use checkbox lets the user switch to manual
>   selection
> - a banner notifies the user when the selection mode changes

## `table-renderer-refactor`

> Maintainer's notes on the HTML5 article renderer. Figma spec at
> `figma.com/design/aJIh0jUr7NhYA7nbxkhK4h/HTML5-rendering-support?node-id=0-1`.
>
> Today `SafeHtmlTable` depends on state held outside it:
>
> - a `tableCounter` variable lives in `index.js` and is incremented on each render
> - `tableCounter` and `windowSizeClass` are passed in as props
> - table logic — caption id generation, width calculation — is split between `index.js`
>   and the component
> - it is written as `SafeHtmlTable.js` with render functions, so the template logic is
>   hard to read
>
> Wanted: a self-contained `SafeHtmlTable.vue` single-file component.
>
> - caption ids generated internally from random strings, not a sequential counter
> - table width calculated from column count inside the component, per the Figma spec
> - caption rendering and attribute mapping handled in component methods
> - Vue template syntax instead of render functions
> - `tableCounter` and `windowSizeClass` dropped from the component API entirely
