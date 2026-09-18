## Observed behavior

This is a follow-up to https://github.com/learningequality/kolibri/pull/12228

If I remove an imported LOD user while the user is signed in, that user doesn't get automatically signed out, instead I am seeing an unhandled error:

https://github.com/user-attachments/assets/da3a7e14-5306-43ce-aed0-e7c2d61f3aaa

## Expected behavior

To be further discussed.

## Steps to reproduce the issue

1. Install the build from https://github.com/learningequality/kolibri/pull/12228
2. On device 1 setup a server with learners
3. On device 2 setup a Learn-only device and import several learners
4. Sign in with both the admin learner and the non admin learner in separate browsers
5. Remove the non admin learner while still being signed in

## Usage Details
Kolibri 0.18.1
Windows 11, Ubuntu 22, Mac OS 15.5  - Chrome, Firefox
