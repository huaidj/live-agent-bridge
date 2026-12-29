import os
from pathlib import Path

import fake_live
import pytest

from live_agent_bridge import paths


@pytest.fixture
def core():
    song, app = fake_live.install()
    from AgentBridge.core import Core
    song.tracks[0].clip_slots[0].create_clip(4)
    return Core(lambda: song, lambda: app, port=0, live_version="13.0b32")


@pytest.mark.parametrize("kind", [1, 3, "0", False, None, "missing"])
def test_step_and_unknown_are_not_empty_piano_rolls(core, kind):
    from AgentBridge.lom import LomError
    from AgentBridge.ops import OPS
    c = core.song().tracks[0].clip_slots[0].clip
    if kind != "missing":
        c.midi_clip_type = kind
    c.remove_notes_extended = c.add_new_notes = lambda *_: pytest.fail("unexpected write")
    assert not OPS["clip.info"](core, track=0, slot=0)["notes_supported"]
    for op, args in [("notes.write", dict(name="changed", length=16, notes=[])),
                     ("notes.replace", dict(notes=[])), ("notes.add", dict(notes=[])),
                     ("notes.remove", {}), ("notes.get", {}), ("notes.modify", dict(changes=[])),
                     ("clip.edit", dict(action="all_notes"))]:
        with pytest.raises(LomError, match="piano roll"):
            OPS[op](core, track=0, slot=0, **args)
    with pytest.raises(LomError, match="piano roll"):
        core.lom.call("live_set tracks 0 clip_slots 0 clip", "remove_notes_extended", [0, 128, 0, 4])
    assert (c.name, c.loop_end, c.end_marker) == ("", 4, 4)


def test_live13_piano_and_version(core):
    from AgentBridge.ops import OPS
    c = core.song().tracks[0].clip_slots[0].clip
    c.midi_clip_type = 0
    assert OPS["notes.get"](core, track=0, slot=0)["count"] == 0
    assert core.build_snapshot()["target_live_major"] == 13


def test_live13_first_then_pin_or_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(paths.sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("ABLETON_LIVE_MAJOR", raising=False)
    root = tmp_path / "Library/Preferences/Ableton"
    new = root / "Live 13.0b32 Beta/Log.txt"
    old = root / "Live 12.4.17/Log.txt"
    for path in (old, new):
        path.parent.mkdir(parents=True)
        path.touch()
        if path == old:
            assert paths.latest_preference("Log.txt") == old
    os.utime(new, (1, 1))
    assert paths.latest_preference("Log.txt") == new
    monkeypatch.setenv("ABLETON_LIVE_MAJOR", "12")
    assert paths.latest_preference("Log.txt") == old
    monkeypatch.setenv("ABLETON_LIVE_MAJOR", "14")
    assert paths.latest_preference("Log.txt") is None
