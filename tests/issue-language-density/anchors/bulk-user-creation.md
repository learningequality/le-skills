## Overview

We will introduce a more straightforward and repeatable workflow for creating users quickly and then apply bulk actions to them.

#### Resources

[Figma](https://www.figma.com/design/2aE0zEXmyysxMZ6qO0ufh8/Bulk-User-Management?node-id=98-7823&t=UwfjVwyYzFknFMQJ-4)

## Technical requirements

### Routes & New page

![Image](https://github.com/user-attachments/assets/fd753b19-784d-46ad-a2ce-641a141e3c4a)

- [ ] Add sub-route to the users page that leads to a new "UserCreation" page
- [ ] The new page has two states - one where there are NO "recently added users" which presents a message and a "Add new user" button
- [ ] The other state is an immersive page showing the user table, with checkboxes, but it should be forced into filtering only to users added in the last 30 days (ie, you shouldn't be able to change the date range filter here how you might on the root UsersPage table, this filter should be baked-in to the table's related query)

### Side panel form

Check out the [CreateUserPage](https://github.com/learningequality/kolibri/blob/1fb1c418620fd4727a93a78b2c9ca54a12ea2e24/kolibri/plugins/facility/assets/src/views/UserCreatePage.vue#L12-L117) for a working example of the kind of form we'll have here.

- [ ] Form should include the new "Enroll in class" select box (more on this below)
- [ ] The side panel form should be open when the page first loads
- [ ] "Save and close" does what it says by closing the side panel after the user form is successfully submitted
- [ ] "Save and add another" saves the user and then keeps the side panel open **AND** clears the form fields so that the user can add multiple users consecutively

### User creation

User creation has two notable steps:

1. [The FacilityUser is created](https://github.com/learningequality/kolibri/blob/1fb1c418620fd4727a93a78b2c9ca54a12ea2e24/kolibri/plugins/facility/assets/src/modules/userManagement/actions.js#L40)
2. [Then the newly created users's Role is set](https://github.com/learningequality/kolibri/blob/1fb1c418620fd4727a93a78b2c9ca54a12ea2e24/kolibri/plugins/facility/assets/src/modules/userManagement/actions.js#L28-L33)

[Note that Learner is the default role, so we only must do this when the created user is a coach or admin.](https://github.com/learningequality/kolibri/blob/1fb1c418620fd4727a93a78b2c9ca54a12ea2e24/kolibri/plugins/facility/assets/src/modules/userManagement/actions.js#L53)

- [ ] Migrate the code that is linked above directly into the new "UserCreation" page you're adding. _It doesn't appear to be coupled to Vuex state despite being in a Vuex module so 🤞 it's straightforward_
