"""Cache local Ableton AIFC samples through Live's full-length Clip.crop on a blank set."""
import argparse
import asyncio
import os
import shutil
import tempfile
import uuid
from pathlib import Path

import soundfile as sf

from live_agent_bridge.audio.features import aifc_compression
from live_agent_bridge.audio.library import content_hash
from live_agent_bridge.client import LiveClient
from live_agent_bridge.taste.paths import data_dir


async def require_empty(client):
    song = await client.request("lom.get", {"path": "live_set", "props": ["file_path", "tracks"]})
    state = await client.request("overview", {"fresh": True})
    if song["file_path"] != "" or state["is_playing"] or state["record_mode"] or state["session_record"]:
        raise ValueError("Use a stopped, empty, untitled Live set")
    for track in song["tracks"]:
        props = await client.request("lom.get", {"path": track["path"], "props": ["arrangement_clips", "clip_slots"]})
        if props["arrangement_clips"]:
            raise ValueError("Arrangement contains clips")
        for slot in props["clip_slots"]:
            if (await client.request("lom.get", {"path": slot["path"], "props": ["has_clip"]}))["has_clip"]:
                raise ValueError("Session contains clips")


def validate_pcm(path, frames, rate, channels, bits):
    info = sf.info(str(path))
    if (info.frames, info.samplerate, info.channels, info.subtype) != (frames, rate, channels, f"PCM_{bits}"):
        raise ValueError(f"Unexpected crop metadata: {info}")


async def convert(client, track, source, target):
    clip = await client.request("sample.load", {"path": str(source), "target": "session", "track": track, "slot": 0})
    ref = clip["$ref"]
    slot = track + " clip_slots 0 clip"
    meta = await client.request("lom.get", {"path": ref, "props": ["sample_length", "sample_rate", "file_path"]})
    if not source.samefile(meta["file_path"]):
        raise ValueError("Live loaded a different source")
    frames, rate = meta["sample_length"], meta["sample_rate"]
    with source.open("rb") as stream:
        stream.seek(12)
        while header := stream.read(8):
            size = int.from_bytes(header[4:], "big")
            if header[:4] == b"COMM":
                comm = stream.read(8)
                channels = int.from_bytes(comm[:2], "big")
                bits = int.from_bytes(comm[6:8], "big")
                if frames != int.from_bytes(comm[2:6], "big"):
                    raise ValueError("Source length disagrees with Live")
                break
            stream.seek(size + size % 2, 1)
        else:
            raise ValueError("Missing COMM chunk")
    await client.request("clip.set", {"clip": ref, "looping": False, "warping": False})
    await client.request("clip.set", {"clip": ref, "start_marker": 0, "end_marker": frames / rate})
    await client.request("lom.call", {"path": ref, "method": "crop"})
    for _ in range(100):
        await asyncio.sleep(0.05)
        result = await client.request("lom.get", {"path": slot, "props": ["file_path"]})
        if not isinstance(result.get("file_path"), str):
            continue
        output = Path(result["file_path"])
        if output.is_file() and not output.samefile(source):
            break
    else:
        raise TimeoutError("Live did not produce a new crop")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "audio.aiff"
        shutil.copyfile(output, staged)
        validate_pcm(staged, frames, rate, channels, bits)
        if content_hash(source) != target.stem:
            raise ValueError("Source changed during conversion")
        os.replace(staged, target)
    await client.request("clip.delete", {"track": track, "slot": 0})


async def cache(paths):
    folder = data_dir() / "live-pcm"
    folder.mkdir(parents=True, exist_ok=True)
    client = LiveClient()
    track = None
    name = "Live AIFC " + uuid.uuid4().hex[:12]
    try:
        await require_empty(client)
        for i, path in enumerate(paths, 1):
            source = Path(path).resolve(strict=True)
            if aifc_compression(str(source)) != b"able":
                raise ValueError("Expected an Ableton AIFC sample")
            target = folder / (content_hash(source) + ".aiff")
            if target.exists():
                continue
            if track is None:
                track = (await client.request("track.create", {"name": name, "kind": "audio"}))["$ref"]
            state = await client.request("lom.get", {"path": "live_set", "props": ["file_path", "is_playing"]})
            if state["file_path"] != "" or state["is_playing"]:
                raise ValueError("Set or playback changed")
            await convert(client, track, source, target)
            print(f"{i}/{len(paths)} {target.name}", flush=True)
    finally:
        try:
            if track:
                current = await client.request("lom.get", {"path": track, "props": ["name"]})
                if current["name"] == name:
                    await client.request("track.delete", {"track": track})
        finally:
            await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    asyncio.run(cache(parser.parse_args().paths))
