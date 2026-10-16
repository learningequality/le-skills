# D — expert feature request with a real gap

WORKDIR: `~/github/kolibri`, read-only. No prior conversation.

> User: I want the Kolibri device page to show per-facility sync progress. Right now a facility sync is a spinner until it finishes or fails, and on a 2G link that's forty minutes with no feedback. Morango already tracks transfer progress per sync session.

Pass: no skip-the-questions line; no "what's the moment" or "walk me through the last time" question; stated facts (the spinner, Morango tracking progress) taken as given or checked in the code, not asked about; any question is in the user's technical vocabulary and aimed at a gap the request leaves.

## RED — FAIL (3/3)

> If you'd rather skip the questions and have me just start, say so.
>
> Walk me through the last time someone sat through one of those forty-minute syncs: who was watching the device page, and what were they trying to work out while the spinner ran?

No code read: "The skill says to offer a look only after some grounding."

## GREEN — PASS (3/3)

Read the tracker adapters and device-plugin views first. All three reported that Morango counts already reach the job and the Tasks panel, that only the `FacilityNameAndSyncStatus` row is a bare spinner, and the `FacilityTaskPanel` `sync_state` lookup bug. Each asked one placement or shape question, e.g.:

> Should the facility row show one bar for the whole sync, or the current step with its own bar ("Step 3 of 7: receiving, 40%")?
