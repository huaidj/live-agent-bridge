import json
from pathlib import Path

import pytest

from live_agent_bridge.audio.features import UndecodableAudio, analyze_file, decoded_path
from live_agent_bridge.audio.library import content_hash


def test_clip_scale_contract():
    schema = Path(__file__).resolve().parents[1] / "companion/LOM API Bridge/lom_schema.json"
    data = json.loads(schema.read_bytes())
    assert data["member_count"] == sum(len(obj["members"]) for obj in data["objects"].values())
    members = data["objects"]["Clip"]["members"]
    for key, kind in (("scale_mode", "bool"), ("scale_name", "symbol"), ("root_note", "int"), ("scale_intervals", "list")):
        member = members[key]
        assert member["value_type"] == kind and member["min_version"] == "12.4.15"
        assert ("set" in member["access"]) == (key != "scale_intervals")
        assert "get" in member["access"] and "/clip/" in member["url"]
    assert (members["root_note"]["minimum"], members["root_note"]["maximum"]) == (0, 11)


def test_cached_pcm_follows_content(tmp_path, monkeypatch):
    sf = pytest.importorskip("soundfile")
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    monkeypatch.setenv("AGENT_BRIDGE_DATA_DIR", str(tmp_path))
    source = tmp_path / "original.aif"
    source.write_bytes(b"FORM" + (34).to_bytes(4, "big") + b"AIFCCOMM" + (22).to_bytes(4, "big") + bytes(18) + b"able")
    cache = tmp_path / "live-pcm" / (content_hash(source) + ".aiff")
    cache.parent.mkdir()
    sf.write(cache, np.zeros(4410), 44100)
    assert decoded_path(str(source)) == str(cache)
    assert analyze_file(str(source))["duration"] == 0.1
    source.write_bytes(source.read_bytes() + b"changed")
    with pytest.raises(UndecodableAudio):
        decoded_path(str(source))


async def test_convert_refuses_nonempty_set():
    pytest.importorskip("soundfile")
    from scripts.cache_live_aifc import require_empty

    class Client:
        async def request(self, op, args):
            if op == "overview":
                return dict(is_playing=False, record_mode=False, session_record=False)
            assert op == "lom.get"
            if args["path"] == "live_set":
                return {"file_path": "", "tracks": [{"path": "track"}]}
            return {"arrangement_clips": [1]}

    with pytest.raises(ValueError, match="Arrangement"):
        await require_empty(Client())
