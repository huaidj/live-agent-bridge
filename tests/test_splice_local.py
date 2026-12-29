import os
from pathlib import Path
from xml.etree import ElementTree as ET

from live_agent_bridge import splice


def search(query="", key=None, limit=10, offset=0):
    return splice.search(query, None, 3, key, None, limit, offset)


def test_profile_roots_are_isolated_and_deduplicated(monkeypatch, tmp_path):
    pack = tmp_path / "Splice" / "Pack"
    pack.mkdir(parents=True)
    monkeypatch.setenv("SPLICE_SAMPLE_DIRS", os.pathsep.join(map(str, (pack, pack.parent, pack))))
    for name in ("kick_100bpm_Am.wav", "kick_101bpm_F.wav", "._kick.aiff", ".kick.wav", "kick.txt"):
        (pack / name).write_bytes(b"")
    outside = tmp_path / "kick.wav"
    outside.write_bytes(b"")
    try:
        (pack / "escape.wav").symlink_to(outside)
    except OSError:
        pass
    assert len(splice.sample_roots()) == 1
    assert search()["total"] == 2
    assert search("KICK", "Am")["total"] == 1
    assert search(limit=1, offset=1)["results"][0]["bpm"] == 101
    assert splice.search("", 92, 1, None, None, 10, 0)["total"] == 0
    monkeypatch.setenv("SPLICE_SAMPLE_DIRS", "")
    assert search()["total"] == 0


def test_live_download_parent_is_not_a_splice_library(monkeypatch, tmp_path):
    monkeypatch.delenv("SPLICE_SAMPLE_DIRS", raising=False)
    monkeypatch.delenv("SPLICE_ACTIVITY_HINTS", raising=False)
    monkeypatch.setenv("ABLETON_USER_LIBRARY", str(tmp_path / "User Library"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(splice, "_localappdata", lambda: tmp_path)
    monkeypatch.setattr(splice, "_appdata", lambda: tmp_path)
    monkeypatch.setattr(splice, "_scan_logs", lambda _: 1 / 0)
    cfg = tmp_path / "Library.cfg"
    monkeypatch.setattr(splice, "latest_preference", lambda _: cfg)
    plugin = tmp_path / "Ableton/Splice/1/SpliceAbletonLive.vst3"
    plugin.mkdir(parents=True)
    samples = tmp_path / "User Library/Samples"
    (samples / "Splice").mkdir(parents=True)
    (samples / "other.wav").touch()
    (samples / "Splice/snare.wav").touch()
    report = splice.status()
    assert report["integration_installed"] and report["downloaded_samples_on_disk"] == 1
    assert report["subscription"]["status"] == "unknown" and not report["activity"]
    assert search("other")["total"] == 0
    custom = tmp_path / "Other" / "Splice"
    custom.mkdir(parents=True)
    (custom / "bass.wav").touch()
    root = ET.Element("Live")
    ET.SubElement(root, "SpliceDownloadFolderModeMember", Value="Custom")
    ET.SubElement(root, "CustomSpliceDownloadPathMember", Value=str(custom))
    ET.ElementTree(root).write(cfg)
    assert splice.live_destination() == custom
    assert search()["results"][0]["name"] == "bass.wav"
    assert search("snare")["total"] == 0


def test_major_and_minor_stay_distinct(monkeypatch, tmp_path):
    monkeypatch.setenv("SPLICE_SAMPLE_DIRS", str(tmp_path))
    for name in ("kick_AM.wav", "hat_Am.wav", "bass_Fsharp_min.wav"):
        (tmp_path / name).touch()
    for label in ("AM", "A Major", "A MAJ", "a major"):
        assert [row["name"] for row in search(key=label)["results"]] == ["kick_AM.wav"]
    for label in ("Am", "A minor", "A MIN"):
        assert [row["name"] for row in search(key=label)["results"]] == ["hat_Am.wav"]
    assert search(key="F♯ Minor")["total"] == 1
