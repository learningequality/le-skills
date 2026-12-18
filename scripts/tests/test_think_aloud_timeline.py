import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

_script = Path(__file__).resolve().parent.parent / "think-aloud-timeline.py"
_loader = importlib.machinery.SourceFileLoader("think_aloud_timeline", str(_script))
_spec = importlib.util.spec_from_loader("think_aloud_timeline", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)

AUDIO_STARTED = 1_000_000
RECORDING = {"video": "session.webm", "video_started": AUDIO_STARTED + 500, "audio_started": AUDIO_STARTED}
WORDS = [
    {"start": 0.0, "end": 0.4, "word": "where's"},
    {"start": 0.5, "end": 0.9, "word": "save?"},
    {"start": 6.0, "end": 6.5, "word": "oh"},
]
ACTIONS = [{"click": 'text="Save"', "t": AUDIO_STARTED + 4500}, {"fill": ["#title", "Hi"], "t": AUDIO_STARTED + 5000}]
SNAPSHOTS = [
    {"t": AUDIO_STARTED + 500, "url": "http://app/", "focus": "none", "tree": '[button] "Save" -> text="Save"'},
    {
        "t": AUDIO_STARTED + 4700,
        "url": "http://app/",
        "focus": "none",
        "tree": '[button] "Save" -> text="Save"\n[heading] level=2 "Saved"',
    },
]


def test_timeline_merges_speech_actions_page_changes_and_pauses():
    events = mod.build_timeline(RECORDING, WORDS, ACTIONS, SNAPSHOTS)
    assert [(round(e["t"], 1), e["kind"], e["lines"]) for e in events] == [
        (0.0, "SAY", ["where's save?"]),
        (0.5, "PAGE", ["http://app/", '+ [button] "Save"']),
        (0.9, "PAUSE", ["3.6 s"]),
        (4.5, "CLICK", ['text="Save"']),
        (4.7, "PAGE", ['+ [heading] level=2 "Saved"']),
        (5.0, "FILL", ['["#title", "Hi"]']),
        (6.0, "SAY", ["oh"]),
    ]


def test_an_action_splits_continuous_speech():
    words = [{"start": i * 0.5, "end": i * 0.5 + 0.4, "word": w} for i, w in enumerate("this one then that".split())]
    actions = [{"click": "#a", "t": AUDIO_STARTED + 1200}]
    events = mod.build_timeline(RECORDING, words, actions, [])
    assert [(e["kind"], e["lines"]) for e in events] == [
        ("SAY", ["this one then"]),
        ("CLICK", ["#a"]),
        ("SAY", ["that"]),
    ]


def test_a_new_page_lists_only_what_it_shows():
    old = {"url": "http://app/a", "focus": "none", "tree": '[heading] level=1 "A"'}
    new = {"url": "http://app/b", "focus": "none", "tree": '[heading] level=1 "B"'}
    assert mod._page_change(old, new) == ["http://app/b", '+ [heading] level=1 "B"']


def test_a_focus_move_shows_only_on_the_focus_line():
    old = {"url": "http://app/", "focus": "none", "tree": '[link] "Maths" -> #m'}
    new = {"url": "http://app/", "focus": '[link] "Maths" focused -> #m', "tree": '[link] "Maths" focused -> #m'}
    assert mod._page_change(old, new) == ['focus: [link] "Maths"']


def test_a_scroll_lists_only_what_came_into_view():
    rows = ['[row] "1"', '[row] "2"', '[row] "3"']
    snapshots = [
        {"t": AUDIO_STARTED + 100, "url": "http://app/", "focus": "none", "tree": "\n".join(rows[:2])},
        {"t": AUDIO_STARTED + 900, "url": "http://app/", "focus": "none", "tree": "\n".join(rows[1:])},
        {"t": AUDIO_STARTED + 1900, "url": "http://app/", "focus": "none", "tree": rows[2]},
    ]
    actions = [{"scroll": "#list", "t": AUDIO_STARTED + 800}, {"scroll": "#list", "t": AUDIO_STARTED + 1800}]
    pages = [e["lines"] for e in mod.build_timeline(RECORDING, [], actions, snapshots) if e["kind"] == "PAGE"]
    assert pages == [["http://app/", '+ [row] "1"', '+ [row] "2"'], ['+ [row] "3"']]


def test_page_changes_do_not_break_a_pause():
    snapshots = SNAPSHOTS + [{**SNAPSHOTS[0], "t": AUDIO_STARTED + 2000}]
    pauses = [e for e in mod.build_timeline(RECORDING, WORDS, ACTIONS, snapshots) if e["kind"] == "PAUSE"]
    assert [p["lines"] for p in pauses] == [["3.6 s"]]


def test_render_indents_continuation_lines():
    events = [{"t": 65.25, "end": 65.25, "kind": "PAGE", "lines": ["http://app/", "+ [dialog]"]}]
    assert mod.render(events) == "01:05.2  PAGE   http://app/\n               + [dialog]\n"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_frames_come_from_the_video_s_own_clock(tmp_path):
    video = tmp_path / "session.webm"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=2:size=160x120:rate=10", str(video)],
        check=True,
    )
    recording = {**RECORDING, "video": str(video), "video_started": AUDIO_STARTED + 1000}
    assert mod.extract_frame(recording, 0.5, tmp_path / "frames") is None
    frame = mod.extract_frame(recording, 2.0, tmp_path / "frames")
    assert frame == tmp_path / "frames" / "00-02.0.png"
    assert frame.stat().st_size > 0


@pytest.mark.parametrize(("words", "printed"), [(WORDS, "where's save? oh\n"), ([], "no speech heard\n")])
def test_transcribe_prints_what_was_heard(monkeypatch, capsys, words, printed):
    monkeypatch.setattr(mod, "transcribe", lambda audio, model: words)
    monkeypatch.setattr("sys.argv", ["think-aloud-timeline.py", "transcribe", "mic-check.wav"])
    mod.main()
    assert capsys.readouterr().out == printed


def test_build_reuses_a_saved_transcript(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "transcribe", lambda audio, model: pytest.fail("transcribed again"))
    monkeypatch.setattr(mod, "extract_frame", lambda recording, seconds, out_dir: None)
    (tmp_path / "recording.json").write_text(json.dumps({**RECORDING, "audio": "session.wav"}))
    (tmp_path / "transcript.json").write_text(json.dumps(WORDS))
    (tmp_path / "actions.json").write_text(json.dumps(ACTIONS))
    (tmp_path / "actions.snapshots.json").write_text(json.dumps(SNAPSHOTS))
    timeline = mod.build(tmp_path / "recording.json", tmp_path / "actions.json", "small", 3.0)
    assert timeline.read_text().splitlines()[0] == "00:00.0  SAY    where's save?"
