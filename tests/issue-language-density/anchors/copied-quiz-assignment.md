## Observed behavior

When I make a `copy` of a quiz and I chose to assign it to an individual learner then it's partially treated as if it's assigned to the entire class. For example in the progress column I see `2 have not started `and when I open the quiz details page I see all learners in the `Learners` table.

Note that this issue is not observed when creating a brand new quiz where the quiz is correctly assigned only to the individual users.

https://github.com/user-attachments/assets/f594f3da-9a52-4ce6-9ddd-eea307c49f58

## Expected behavior

If a quiz is assigned to individual learners then only the learners to whom it's assigned should be present in the `Quizzes` and `Learners` tables

## Steps to reproduce the issue

1. Install Kolibri 0.18
2. Go to `Coach > Quizzes` and make a copy of a quiz
3. Assign the quiz to individual learners

## Usage Details
Kolibri 0.18
Windows 11, Ubuntu 22  - Chrome, Firefox
