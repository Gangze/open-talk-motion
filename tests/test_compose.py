#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent if HERE.name == "tests" else HERE
COMPOSE = PACKAGE / "scripts/compose.py"
if not COMPOSE.is_file():
    COMPOSE = PACKAGE / "compose.py"


def run(*args, check=True):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and result.returncode:
        raise AssertionError(f"command failed: {args}\n{result.stderr}")
    return result


def probe(path):
    result = run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path))
    return json.loads(result.stdout)


def pixel(path, seconds, width=320, x=60, y=60):
    result = subprocess.run(
        (
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", str(seconds), "-i", str(path),
            "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
        ),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise AssertionError(result.stderr.decode(errors="replace"))
    offset = (y * width + x) * 3
    return tuple(result.stdout[offset:offset + 3])


def existing_sfx():
    return PACKAGE / "assets/sfx/S003.wav"


def make_media(root):
    source = root / "source.mp4"
    run(
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=24:d=10",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(source)
    )
    overlay = root / "overlay.png"
    run(
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "color=c=red@0.7:s=80x60,format=rgba",
        "-frames:v", "1", "-c:v", "png", str(overlay)
    )
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "color=c=red@0.75:s=80x60:r=24:d=4,format=rgba",
        "-c:v", "png", "-an", str(root / "test.mov"))
    return source, overlay


def main():
    with tempfile.TemporaryDirectory(prefix="compose-test-") as temp:
        root = Path(temp)
        source, overlay = make_media(root)
        timeline = root / "timeline.json"
        sfx = existing_sfx()
        # This copies an already-existing project S003.wav only for test isolation.
        # The test never synthesizes or modifies any audio.
        shutil.copy2(sfx, root / "S003.wav")
        timeline.write_text(
            json.dumps(
                {
                    "source": "source.mp4",
                    "overlays": [
                        {"file": "overlay.png", "start": 0.75, "end": 1.25, "x": 20, "y": 30, "width": 80},
                        {"file": "test.mov", "start": 5, "end": 8, "x": 20, "y": 30, "width": 80}
                    ],
                    "sfx": [{"file": "S003.wav", "at": 0.8, "gain": 0.4}],
                }
            ),
            encoding="utf-8",
        )
        output = root / "output.mp4"
        checked = run(sys.executable, str(COMPOSE), str(timeline), "-o", str(output), "--check")
        assert "检查通过" in checked.stdout
        run(sys.executable, str(COMPOSE), str(timeline), "-o", str(output))
        assert output.is_file() and output.stat().st_size > 0
        info = probe(output)
        audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
        assert abs(float(audio["duration"]) - 10) < 0.04, audio
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
        assert int(video["width"]) == 320 and int(video["height"]) == 240
        assert float(info["format"]["duration"]) > 1.8
        assert audio["codec_type"] == "audio"
        before = pixel(output, 0.5)
        during = pixel(output, 0.9)
        after = pixel(output, 1.3)
        assert before[2] > before[0], (before, during, after)
        assert during[0] > during[2], (before, during, after)
        assert after[2] > after[0], (before, during, after)

        for t in [4.9, 5, 7.9, 8]:
            red, _, blue = pixel(output, t)
            assert (red > blue) == (5 <= t < 8), (t, red, blue)
        no_force = run(sys.executable, str(COMPOSE), str(timeline), "-o", str(output), check=False)
        assert no_force.returncode == 2 and "已存在" in no_force.stderr

        hardlink = root / "same-input.mp4"
        os.link(source, hardlink)
        blocked = run(
            sys.executable, str(COMPOSE), str(timeline), "-o", str(hardlink), "--force", check=False
        )
        assert blocked.returncode == 2 and "输入" in blocked.stderr
        assert source.stat().st_size > 0 and hardlink.stat().st_size == source.stat().st_size

        bad = root / "bad.json"
        bad.write_text(json.dumps({"source": "../source.mp4"}), encoding="utf-8")
        rejected = run(sys.executable, str(COMPOSE), str(bad), "-o", str(root / "bad.mp4"), check=False)
        assert rejected.returncode == 2 and "越过" in rejected.stderr

        bad.write_text(
            json.dumps(
                {
                    "source": "source.mp4",
                    "overlays": [{"file": "overlay.png", "start": 1.0, "end": 1.0, "x": 0, "y": 0, "width": 80}],
                }
            ),
            encoding="utf-8",
        )
        rejected = run(sys.executable, str(COMPOSE), str(bad), "-o", str(root / "bad.mp4"), check=False)
        assert rejected.returncode == 2 and "end > start" in rejected.stderr
        for file_value in ["https://invalid.example/a.mp4", "file:source.mp4", "pipe:0"]:
            bad.write_text(json.dumps({"source": file_value}), encoding="utf-8")
            rejected = run(sys.executable, str(COMPOSE), str(bad), "-o", str(root / "bad.mp4"), check=False)
            assert rejected.returncode == 2 and "本地" in rejected.stderr
        symlink = root / "symbolic.mp4"
        symlink.symlink_to(source)
        blocked = run(sys.executable, str(COMPOSE), str(timeline), "-o", str(symlink), "--force", check=False)
        assert blocked.returncode == 2 and "输入" in blocked.stderr
        bad.write_text(json.dumps({"source": "source.mp4", "overlays": [
            {"file": "overlay.png", "start": 1, "end": 2, "width": 81}
        ]}), encoding="utf-8")
        odd = run(sys.executable, str(COMPOSE), str(bad), "-o", str(root / "bad.mp4"), "--check", check=False)
        assert odd.returncode == 2 and "偶数" in odd.stderr
        ffhelp = run("ffmpeg", "-hide_banner", "-h", "full").stdout
        if "-display_rotation" in ffhelp:
            run("ffmpeg", "-hide_banner", "-loglevel", "error", "-display_rotation", "90",
                "-i", str(source), "-c", "copy", str(root / "phone.mp4"))
            bad.write_text(json.dumps({"source": "phone.mp4"}), encoding="utf-8")
            run(sys.executable, str(COMPOSE), str(bad), "-o", str(root / "portrait.mp4"))
            portrait = probe(root / "portrait.mp4")["streams"]
            assert len(portrait) == 1 and (portrait[0]["width"], portrait[0]["height"]) == (240, 320)
        assert not list(root.glob(".*.tmp.mp4"))
    print("compose tests passed")


if __name__ == "__main__":
    main()
