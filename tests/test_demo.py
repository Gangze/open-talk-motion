#!/usr/bin/env python3
"""Check the supplied example against the timeline, without creating new media."""
import array
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.check_output(args, cwd=ROOT)


def streams(name):
    return json.loads(run("ffprobe", "-v", "error", "-of", "json", "-show_streams", name))["streams"]


def read_audio(name):
    samples = array.array("f")
    samples.frombytes(run("ffmpeg", "-v", "error", "-i", name, "-vn", "-f", "f32le", "-ar", "48000", "-ac", "1", "-"))
    return samples


def main():
    config = json.loads((ROOT / "demo.json").read_text(encoding="utf-8"))
    movie = "examples/demo.mp4"
    tracks = streams(movie)
    assert len(tracks) == 2 and [s["codec_name"] for s in tracks] == ["h264", "aac"]
    assert int(tracks[0]["nb_frames"]) == 960
    assert all(abs(float(s["duration"]) - 32) < 0.04 for s in tracks)
    for layer in config["overlays"]:
        track, = streams(layer["file"])
        assert (track["width"], track["height"], track["pix_fmt"]) == (1920, 1080, "rgba")
        assert int(track["nb_frames"]) == 120 and track["r_frame_rate"] == "30/1"
    audio = read_audio(movie)
    assert max(map(abs, audio)) < 1.0
    for cue in config["sfx"]:
        clip = read_audio(cue["file"])
        start = round(cue["at"] * 48000)
        section = audio[start:start + len(clip)]
        norm = math.sqrt(sum(x * x for x in clip) * sum(y * y for y in section))
        corr = sum(x * y for x, y in zip(clip, section)) / norm
        assert corr > 0.9, (cue["file"], cue["at"], corr)
    print("Demo OK:", len(config["overlays"]), "layers,", len(config["sfx"]), "audio cues")


if __name__ == "__main__":
    main()
