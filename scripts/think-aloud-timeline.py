#!/usr/bin/env -S uv run --script
"""
Merge a recorded think-aloud session into one timeline.

    think-aloud-timeline.py build RECORDING_JSON ACTIONS_JSON [--model small] [--pause 3]
    think-aloud-timeline.py frame RECORDING_JSON SECONDS [SECONDS ...]
    think-aloud-timeline.py transcribe AUDIO [--model small]

RECORDING_JSON is `drive-browser.py stop-recording --raw` output; ACTIONS_JSON is `record --snapshots` output,
with its .snapshots.json beside it. `build` writes timeline.md, transcript.json and frames/ beside RECORDING_JSON.
Times are seconds from the session's start.
"""

# /// script
# requires-python = ">=3.10"
# dependencies = ["faster-whisper", "imageio-ffmpeg"]
# ///

from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
from pathlib import Path

PAUSE_SECONDS = 3.0
UTTERANCE_GAP_SECONDS = 1.0
MAX_PAGE_LINES = 20


def transcribe(audio: Path, model_name: str) -> list[dict]:
    """faster-whisper 1.2.1 decodes through PyAV with an argument PyAV 19 removed, so ffmpeg decodes instead."""
    import numpy
    from faster_whisper import WhisperModel

    pcm = subprocess.run(
        [
            _ffmpeg(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(audio),
            "-f",
            "f32le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(numpy.frombuffer(pcm, numpy.float32), word_timestamps=True, vad_filter=True)
    return [{"start": w.start, "end": w.end, "word": w.word.strip()} for s in segments for w in s.words]


def utterances(words: list[dict], breaks: list[float] = ()) -> list[dict]:
    groups: list[dict] = []
    last_start = None
    for w in words:
        if (
            groups
            and w["start"] - groups[-1]["end"] < UTTERANCE_GAP_SECONDS
            and not any(last_start < b <= w["start"] for b in breaks)
        ):
            groups[-1]["end"] = w["end"]
            groups[-1]["text"] += " " + w["word"]
        else:
            groups.append(dict(start=w["start"], end=w["end"], text=w["word"]))
        last_start = w["start"]
    return groups


def _plain(line: str) -> str:
    return re.sub(r"( focused)?( -> .*)?$", "", line, count=1)


def _page_change(previous: dict | None, snapshot: dict, scrolled: bool = False) -> list[str]:
    new_page = not previous or previous["url"] != snapshot["url"]
    before = [] if new_page else [_plain(line) for line in previous["tree"].splitlines()]
    shown = ("+ ",) if scrolled else ("+ ", "- ")
    lines = [
        line
        for line in difflib.ndiff(before, [_plain(line) for line in snapshot["tree"].splitlines()])
        if line.startswith(shown) and line[2:].strip()
    ]
    if previous and previous["focus"] != snapshot["focus"]:
        lines.append(f"focus: {_plain(snapshot['focus'])}")
    if new_page:
        lines.insert(0, snapshot["url"])
    if len(lines) > MAX_PAGE_LINES:
        lines = lines[:MAX_PAGE_LINES] + [f"… {len(lines) - MAX_PAGE_LINES} more"]
    return lines


def build_timeline(
    recording: dict, words: list[dict], actions: list[dict], snapshots: list[dict], pause: float = PAUSE_SECONDS
) -> list[dict]:
    """Events as {t, end, kind, lines}, t and end in seconds from the session's start."""
    t0 = min(recording["video_started"], recording["audio_started"])
    audio = (recording["audio_started"] - t0) / 1000
    breaks = [(a["t"] - recording["audio_started"]) / 1000 for a in actions]
    events = [
        dict(t=audio + u["start"], end=audio + u["end"], kind="SAY", lines=[u["text"]])
        for u in utterances(words, breaks)
    ]
    for action in actions:
        kind, value = next((k, v) for k, v in action.items() if k != "t")
        t = (action["t"] - t0) / 1000
        events.append(
            dict(t=t, end=t, kind=kind.upper(), lines=[json.dumps(value) if isinstance(value, list) else value])
        )
    previous = None
    for snapshot in snapshots:
        last_action = max((a for a in actions if a["t"] <= snapshot["t"]), key=lambda a: a["t"], default={})
        if lines := _page_change(previous, snapshot, scrolled="scroll" in last_action):
            t = (snapshot["t"] - t0) / 1000
            events.append(dict(t=t, end=t, kind="PAGE", lines=lines))
        previous = snapshot
    events.sort(key=lambda e: e["t"])

    quiet_since = 0.0
    pauses = []
    for e in events:
        if e["kind"] == "PAGE":
            continue
        if e["t"] - quiet_since >= pause:
            pauses.append(dict(t=quiet_since, end=e["t"], kind="PAUSE", lines=[f"{e['t'] - quiet_since:.1f} s"]))
        quiet_since = max(quiet_since, e["end"])
    return sorted(events + pauses, key=lambda e: e["t"])


def _clock(seconds: float) -> str:
    return f"{int(seconds // 60):02d}:{seconds % 60:04.1f}"


def render(events: list[dict]) -> str:
    out = []
    for e in events:
        first, *rest = e["lines"]
        out.append(f"{_clock(e['t'])}  {e['kind']:<6} {first}")
        out.extend(f"{'':15}{line}" for line in rest)
    return "\n".join(out) + "\n"


def _ffmpeg() -> str:
    if system := shutil.which("ffmpeg"):
        return system
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def extract_frame(recording: dict, seconds: float, out_dir: Path) -> Path | None:
    """The video frame at `seconds` from the session's start; None before the video began."""
    t0 = min(recording["video_started"], recording["audio_started"])
    offset = seconds - (recording["video_started"] - t0) / 1000
    if offset < 0:
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{_clock(seconds).replace(':', '-')}.png"
    subprocess.run(
        [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{offset:.2f}", "-i", recording["video"]]
        + ["-frames:v", "1", str(path)],
        check=True,
    )
    return path if path.exists() else None


def build(recording_path: Path, actions_path: Path, model: str, pause: float) -> Path:
    recording = json.loads(recording_path.read_text())
    out_dir = recording_path.parent
    transcript = out_dir / "transcript.json"
    if not transcript.exists():
        transcript.write_text(json.dumps(transcribe(Path(recording["audio"]), model)))
    snapshots_path = actions_path.with_suffix(".snapshots.json")
    events = build_timeline(
        recording,
        json.loads(transcript.read_text()),
        json.loads(actions_path.read_text()),
        json.loads(snapshots_path.read_text()) if snapshots_path.exists() else [],
        pause,
    )
    for e in events:
        if e["kind"] == "PAUSE" and (frame := extract_frame(recording, (e["t"] + e["end"]) / 2, out_dir / "frames")):
            e["lines"][0] += f"  {frame.relative_to(out_dir)}"
    timeline = out_dir / "timeline.md"
    timeline.write_text(render(events))
    return timeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build", help="Transcribe and write timeline.md with a frame at each pause")
    build_parser.add_argument("recording", type=Path)
    build_parser.add_argument("actions", type=Path)
    build_parser.add_argument("--model", default="small", help="faster-whisper model (default: small)")
    build_parser.add_argument("--pause", type=float, default=PAUSE_SECONDS, help="Seconds without speech or action")
    frame_parser = sub.add_parser("frame", help="Save the video frame at each time, in seconds from the start")
    frame_parser.add_argument("recording", type=Path)
    frame_parser.add_argument("seconds", type=float, nargs="+")
    transcribe_parser = sub.add_parser("transcribe", help="Print the speech in an audio file")
    transcribe_parser.add_argument("audio", type=Path)
    transcribe_parser.add_argument("--model", default="small", help="faster-whisper model (default: small)")
    args = parser.parse_args()

    if args.command == "build":
        print(build(args.recording, args.actions, args.model, args.pause))
    elif args.command == "transcribe":
        print(" ".join(u["text"] for u in utterances(transcribe(args.audio, args.model))) or "no speech heard")
    else:
        recording = json.loads(args.recording.read_text())
        for s in args.seconds:
            print(extract_frame(recording, s, args.recording.parent / "frames") or f"{s}: before the video began")


if __name__ == "__main__":
    main()
