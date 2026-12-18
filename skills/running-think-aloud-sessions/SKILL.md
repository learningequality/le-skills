---
name: running-think-aloud-sessions
description: Use when the user wants to be observed using a web app while thinking aloud, to run a think-aloud or usability session, to watch someone try a UI Claude built, or to analyse a recorded think-aloud session for usability problems.
allowed-tools: Bash(drive-browser.py:*), Bash(think-aloud-timeline.py:*)
---

# Running Think-Aloud Sessions

The user, or someone with them, uses a web app in a browser Claude opens, saying what they think as they go. Claude records the browser, the microphone, every action and page snapshots on one clock, then has a fresh subagent find the usability problems.

Only the browser window and the microphone are recorded, never the whole screen. Say so before recording starts.

## Before the session

Ask for anything not already given:

- The app's URL.
- The task: the goal the participant would have, not the steps or labels to click. If it comes as steps, propose it as a goal and confirm that with the user.

Put the session in `~/think-aloud-sessions/<YYYY-MM-DD-HHMM>/` (`S` below); create it with `mkdir -p`.

## Recording

Check the microphone first: a dead one loses everything the participant says.

```bash
drive-browser.py start --session think-aloud --headful
drive-browser.py start-recording --session think-aloud --audio-only -o S/mic-check.wav
```

- If it fails with a flat signal, the microphone is muted or is not the default input; have them fix that, then run it again.
- Ask the participant to say a sentence and tell you in the chat when they have. Then:

```bash
drive-browser.py stop-recording --session think-aloud
think-aloud-timeline.py transcribe S/mic-check.wav
```

Show them what was heard. Go on only once they confirm it matches what they said.

```bash
drive-browser.py start-recording --session think-aloud --audio -o S/session.webm
drive-browser.py open --session think-aloud URL --snapshot none
drive-browser.py record --session think-aloud -o S/actions.json --snapshots
```

`start-recording` replaces the browser window, so it comes while the window is still blank. A sign-in the app needs goes after `open`, with `auth`.

Then brief the participant, and wait for them to say in the chat that they are done. Claude cannot prompt them while they work, so the briefing is the only reminder to keep talking through silences. Then:

```bash
drive-browser.py stop-record --session think-aloud
drive-browser.py stop-recording --session think-aloud --raw > S/recording.json
drive-browser.py stop --session think-aloud
```

`--raw` is required: still-trimming would put the video out of step with the audio and actions.

## Timeline

```bash
think-aloud-timeline.py build S/recording.json S/actions.json
```

- Writes `S/timeline.md`: speech, actions, page changes and pauses of 3 s or more without speech or action, in seconds from the start, with a frame at each pause in `S/frames/`.
- `think-aloud-timeline.py frame S/recording.json SECONDS...` saves frames at other moments.
- The first run downloads faster-whisper and its `small` model (about 500 MB). `--model` takes another size; whisper detects the language.
- Page snapshots list elements with a role (controls, headings, landmarks, list items, cells), not plain paragraph text; look at a frame for that.
- Not captured: drag-and-drop, file uploads, and actions inside iframes.

## Findings

Dispatch a fresh subagent with only:

- The participant's task and the app's URL.
- The paths to `S/timeline.md`, `S/frames/` and `S/recording.json`, and the `frame` command above.

Leave out the code, the design reasoning and this conversation: an analyst who knows what the UI was meant to do reads the participant's confusion through that intent.

Each finding it returns cites the timeline times it rests on. Relay the findings to the user with `S`'s path.
