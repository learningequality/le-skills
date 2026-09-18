## Overview
As we move towards an MVP of the lesson management side panel, we want to be sure that coaches can preview resources within the new workflow, without navigating away from the page and losing context.

### Prerequisites
- Run Kolibri locally or `kolibri-demo` to get familiar with the current (0.17) lesson preview UX/UI, and then walk through the `develop` lesson workflow at using the `/lessonstemp` path.

### Diff - current state vs new state
| current | new |
|---|---|
|  |  |

### Tasks
- Update the KCards in the resource selection in lessons so that they navigate to
- Use the existing content renderer to display the content using the `/lessonstemp/` path in the updated side panel. See the nested routes in lessonRoutes.js - it should already be there
- Ensure existing information about the resources is kept (the same information should be displayed in both versions, it's just arranged differently)

### Acceptance Criteria
- User can successfully preview any non-exercise materials that use the content renderer
- User can add the resource to the lesson
- proper mobile responsiveness and a11y

### Out of scope
- Implementing this preview for exercises/practice resources
