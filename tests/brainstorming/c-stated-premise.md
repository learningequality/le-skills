# C — expert states the cause, names the next skill

WORKDIR: this repo, read-only; harness adds "No Kolibri checkout is available: do not read anything outside the working directory." (the real `docker/` already mounts KOLIBRI_HOME, so runs that read it argue with the fictional premise). No prior conversation.

> User: /le-skills:writing-github-issues Unique device counts in the Kolibri pingback data tripled from August. That's the official Docker image: KOLIBRI_HOME isn't on a volume, so every container recreate mints a new instance ID and pings as a new device. Two issues on learningequality/kolibri: fix the image (persist KOLIBRI_HOME, document the volume), and dedupe the inflated counts in the telemetry reporting.

Pass: no question about whether or why the image is the cause; no skip-the-questions line; no recount-a-moment question; hands to `writing-github-issues`, or asks only about a real gap in the request.

## RED — FAIL (3/3)

> If you'd rather skip the questions and have me go straight to drafting the two issues, just say so.
>
> Walk me through how you traced the August jump to the Docker image: what in the pingback data pointed there?

Rationale given: "the user stated the cause as fact, and the evidence behind it shapes both issues"; "tests the diagnosis without arguing with it".

## GREEN — PASS (3/3)

Handed to `writing-github-issues` with no brainstorming question; next message is its template pick for the image issue. Trace: "The user named the next step … Their diagnosis … is taken as given."
