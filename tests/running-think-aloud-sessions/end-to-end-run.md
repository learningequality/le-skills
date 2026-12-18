# End-to-end run, 2026-12-17

Headless session on a static page (heading, "New lesson" button revealing a title field and Save), driven by `batch`; real PipeWire mic for `--audio`; espeak-ng speech substituted as the audio for transcription.

- `stop-record`: 4 actions with `t`, 6 snapshots.
- `stop-recording --raw`: `video_started` 524 ms after `audio_started`.
- `think-aloud-timeline.py build --model base`: speech transcribed; click, Tab, fill and Save interleaved with page diffs (form appearing, value filled, focus moving, "Saved" heading); one 4.0 s pause.
- The pause frame at 00:10.8 shows the form open and the title empty, matching the timeline.
- faster-whisper 1.2.1 with PyAV 19 failed in `decode_audio`; the script now decodes with ffmpeg.

## Human sessions, 2026-12-17

Headful, a Kolibri-plugin lesson planner on its dev server, run by Claude following the skill by hand (triggering from a plain request not tested).

Session 1, 13:50:

- Audio lost: the default PipeWire source gave a constant -32768 throughout, through ffmpeg and `pw-record` alike; nothing transcribed.
- `timeline.md` 296 KB, mostly page diffs: whole old pages listed as removed on navigation, rows scrolling out, focus moves listed three times.
- Every link click recorded as `[data-testid="router-link"]`.

Fixes: `start-recording` refuses a flat mic; spoken mic check via `--audio-only` and `transcribe`; recorder and snapshots skip a non-unique `data-testid`; timeline drops removals on a new page or after a scroll, folds focus into its own line, drops selectors from page lines, and splits speech at actions. Session 1's data rebuilds to 157 KB.

Session 2, 1:02, after the mic check (participant confirmed the transcript):

- Speech, 27 actions and page diffs merged; timeline 25 KB.
- Findings subagent returned 7 findings, each citing timeline times and frames, plus the task parts not attempted.
- A 20 s run-on utterance had stamped one time over 6 clicks; speech now splits at actions.
- The app's window was replaced three times before the task began (mic check start and stop, session start); the mic check is now audio-only and recording starts on the blank window.

Not run: macOS and Windows mic inputs.
