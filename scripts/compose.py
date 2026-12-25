#!/usr/bin/env python3
"""Offline talking-head compositor using local media and ffmpeg."""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import shutil
import sys
import tempfile
from urllib.parse import urlsplit
from pathlib import Path
from typing import Any


VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
AUDIO_EXTENSIONS = {".wav", ".m4a", ".mp3", ".aac", ".flac", ".ogg", ".opus"}
MAX_OVERLAYS = 64
MAX_SFX = 64
MAX_OUTPUT_SECONDS = 60 * 60 * 4


class ComposeError(Exception):
    """A user-facing validation or ffmpeg error."""


def fail(message: str) -> None:
    raise ComposeError(message)


def as_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{label} 必须是数字。")
    number = float(value)
    if not math.isfinite(number):
        fail(f"{label} 必须是有限数字。")
    return number


def as_nonnegative(value: Any, label: str, integer: bool = False) -> float | int:
    number = as_number(value, label)
    if number < 0:
        fail(f"{label} 不能小于 0。")
    if integer:
        if not number.is_integer():
            fail(f"{label} 必须是整数。")
        return int(number)
    return number


def local_file(root: Path, value: Any, label: str, extensions: set[str]) -> Path:
    if not isinstance(value, str) or not value.strip():
        fail(f"{label} 必须是相对文件名。")
    raw = value.strip()
    parsed = urlsplit(raw)
    if parsed.scheme or parsed.netloc or raw.startswith(("~", "/", "\\\\")):
        fail(f"{label} 必须是本地相对路径，不能使用网络地址或绝对路径。")
    candidate = Path(raw)
    if candidate.is_absolute() or any(part == ".." for part in candidate.parts):
        fail(f"{label} 不能越过 timeline.json 所在目录。")
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        fail(f"{label} 必须位于 timeline.json 所在目录内。")
    if not resolved.is_file():
        fail(f"{label} 不存在：{raw}")
    if resolved.suffix.lower() not in extensions:
        allowed = "、".join(sorted(extensions))
        fail(f"{label} 的扩展名不支持：{resolved.suffix or '无扩展名'}。支持 {allowed}。")
    try:
        with resolved.open("rb") as handle:
            handle.read(1)
    except OSError as exc:
        fail(f"{label} 无法读取：{exc}")
    return resolved


def run_json(command: list[str], label: str) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False
        )
    except FileNotFoundError:
        fail(f"找不到 {label}。请先安装 ffmpeg 和 ffprobe，并确认它们在 PATH 中。")
    if completed.returncode:
        detail = completed.stderr.strip().splitlines()
        fail(f"{label} 失败：{detail[-1] if detail else '没有额外错误信息。'}")
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError:
        fail(f"{label} 返回了无法读取的结果。")


def probe(path: Path) -> dict[str, Any]:
    return run_json(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_streams", "-show_format", "-of", "json", str(path)],
        f"读取媒体 {path.name}",
    )


def first_stream(info: dict[str, Any], kind: str) -> dict[str, Any] | None:
    return next((stream for stream in info.get("streams", []) if stream.get("codec_type") == kind), None)


def rotation_degrees(stream: dict[str, Any]) -> int:
    raw: Any = stream.get("tags", {}).get("rotate")
    for side_data in stream.get("side_data_list", []):
        if "rotation" in side_data:
            raw = side_data["rotation"]
    try:
        return int(round(float(raw or 0))) % 360
    except (TypeError, ValueError):
        return 0


def display_dimensions(stream: dict[str, Any]) -> tuple[int, int]:
    width, height = int(stream.get("width") or 0), int(stream.get("height") or 0)
    if rotation_degrees(stream) in (90, 270):
        return height, width
    return width, height


def duration_of(info: dict[str, Any], label: str) -> float:
    try:
        duration = float(info.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        fail(f"{label} 没有可读的时长。")
    if not math.isfinite(duration) or duration <= 0:
        fail(f"{label} 的时长无效。")
    return duration


def timeline_data(path: Path) -> tuple[dict[str, Any], Path]:
    if not path.is_file():
        fail(f"找不到 timeline 文件：{path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        fail("timeline 文件必须使用 UTF-8 编码。")
    except json.JSONDecodeError as exc:
        fail(f"timeline JSON 格式错误：第 {exc.lineno} 行，第 {exc.colno} 列。")
    if not isinstance(data, dict):
        fail("timeline 顶层必须是 JSON 对象。")
    if "source" not in data:
        fail("timeline 缺少 source。")
    return data, path.resolve().parent


def list_value(data: dict[str, Any], key: str, maximum: int) -> list[Any]:
    value = data.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list):
        fail(f"{key} 必须是数组。")
    if len(value) > maximum:
        fail(f"{key} 最多支持 {maximum} 项。")
    return value


def inspect_timeline(timeline_path: Path) -> dict[str, Any]:
    data, root = timeline_data(timeline_path)
    source = local_file(root, data["source"], "source", VIDEO_EXTENSIONS)
    source_info = probe(source)
    source_video = first_stream(source_info, "video")
    if not source_video:
        fail("source 没有视频轨。")
    src_width, src_height = display_dimensions(source_video)
    if src_width <= 0 or src_height <= 0:
        fail("source 的画面尺寸无效。")
    if src_width % 2 or src_height % 2:
        fail(f"source 的显示尺寸必须是偶数，当前为 {src_width}x{src_height}。")
    source_duration = duration_of({"format": source_video} if source_video.get("duration") not in (None, "N/A") else source_info, "source")
    if source_duration > MAX_OUTPUT_SECONDS:
        fail(f"source 不能超过 {MAX_OUTPUT_SECONDS // 3600} 小时。")
    overlays = []
    for index, raw in enumerate(list_value(data, "overlays", MAX_OVERLAYS), 1):
        if not isinstance(raw, dict):
            fail(f"overlays 第 {index} 项必须是对象。")
        file_value = raw.get("file")

        overlay = local_file(root, file_value, f"overlays 第 {index} 项 file", VIDEO_EXTENSIONS | IMAGE_EXTENSIONS)
        ext = overlay.suffix.lower()
        start = as_nonnegative(raw.get("start"), f"overlays 第 {index} 项 start")
        end = as_nonnegative(raw.get("end"), f"overlays 第 {index} 项 end")
        if end <= start:
            fail(f"overlays 第 {index} 项必须满足 end > start。")
        if end > source_duration + 0.001:
            fail(f"overlays 第 {index} 项 end 超过 source 时长 {source_duration:.3f} 秒。")
        x = as_nonnegative(raw.get("x", 0), f"overlays 第 {index} 项 x", integer=True)
        y = as_nonnegative(raw.get("y", 0), f"overlays 第 {index} 项 y", integer=True)
        width = as_nonnegative(raw.get("width"), f"overlays 第 {index} 项 width", integer=True)
        if width <= 0:
            fail(f"overlays 第 {index} 项 width 必须大于 0。")
        overlay_info = probe(overlay)
        overlay_video = first_stream(overlay_info, "video")
        if not overlay_video:
            fail(f"overlays 第 {index} 项没有视频或图像画面。")
        ow, oh = display_dimensions(overlay_video)
        if ow <= 0 or oh <= 0:
            fail(f"overlays 第 {index} 项画面尺寸无效。")
        if width % 2:
            fail(f"overlays 第 {index} 项 width 必须是偶数，当前为 {width}。")
        scaled_height = max(2, 2 * ((oh * width + ow) // (2 * ow)))
        if x + width > src_width or y + scaled_height > src_height:
            fail(f"overlays 第 {index} 项超出 source 画面。位置 {x},{y}，缩放后约 {width}x{scaled_height}，source 为 {src_width}x{src_height}。")
        overlays.append({
            "path": overlay, "start": float(start), "end": float(end),
            "x": int(x), "y": int(y), "width": int(width),
            "height": scaled_height, "is_image": ext in IMAGE_EXTENSIONS,
        })
    sfxs = []
    for index, raw in enumerate(list_value(data, "sfx", MAX_SFX), 1):
        if not isinstance(raw, dict):
            fail(f"sfx 第 {index} 项必须是对象。")
        sound = local_file(root, raw.get("file"), f"sfx 第 {index} 项 file", AUDIO_EXTENSIONS)
        at = as_nonnegative(raw.get("at"), f"sfx 第 {index} 项 at")
        if at >= source_duration:
            fail(f"sfx 第 {index} 项 at 必须小于 source 时长 {source_duration:.3f} 秒。")
        gain = as_number(raw.get("gain", 1.0), f"sfx 第 {index} 项 gain")
        if gain < 0 or gain > 8:
            fail(f"sfx 第 {index} 项 gain 必须在 0 和 8 之间。")
        if not first_stream(probe(sound), "audio"):
            fail(f"sfx 第 {index} 项没有音频轨。")
        sfxs.append({"path": sound, "at": float(at), "gain": float(gain)})
    return {
        "timeline": timeline_path.resolve(), "source": source, "source_info": source_info,
        "source_width": src_width, "source_height": src_height, "duration": source_duration,
        "has_audio": first_stream(source_info, "audio") is not None,
        "overlays": overlays, "sfx": sfxs,
    }


def ff_number(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def build_command(spec: dict[str, Any], output: Path, force: bool) -> list[str]:
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y" if force else "-n"]
    command += ["-protocol_whitelist", "file", "-i", str(spec["source"])]
    for overlay in spec["overlays"]:
        command += ["-protocol_whitelist", "file"]
        if overlay["is_image"]:
            command += ["-loop", "1", "-framerate", "30", "-i", str(overlay["path"])]
        else:
            command += ["-i", str(overlay["path"])]
    for sound in spec["sfx"]:
        command += ["-protocol_whitelist", "file", "-i", str(sound["path"])]

    graph = ["[0:v]setpts=PTS-STARTPTS[base0]"]
    current = "base0"
    for idx, overlay in enumerate(spec["overlays"], 1):
        start = ff_number(overlay["start"])
        graph.append(
            f"[{idx}:v]settb=AVTB,setpts=PTS-STARTPTS+{start}/TB,"
            f"scale={overlay['width']}:{overlay['height']}:flags=lanczos,setsar=1,format=rgba[ov{idx}]"
        )
        end = ff_number(overlay["end"])
        enable = f"enable='gte(t,{start})*lt(t,{end})'"
        next_label = f"base{idx}"
        graph.append(f"[{current}][ov{idx}]overlay={overlay['x']}:{overlay['y']}:eof_action=pass:format=auto:{enable}[{next_label}]")
        current = next_label
    graph.append(f"[{current}]format=yuv420p[vout]")


    audio_labels = []
    if spec["has_audio"]:
        graph.append("[0:a:0]aresample=48000,asetpts=PTS-STARTPTS[maina]")
        audio_labels.append("[maina]")
    for offset, sound in enumerate(spec["sfx"], 1):
        input_index = len(spec["overlays"]) + offset
        samples = int(round(sound["at"] * 48000))
        graph.append(
            f"[{input_index}:a:0]aresample=48000,asetpts=PTS-STARTPTS,"
            f"volume={ff_number(sound['gain'])},adelay={samples}S:all=1[sfx{offset}]"
        )
        audio_labels.append(f"[sfx{offset}]")
    if audio_labels:
        mix = ""
        if len(audio_labels) > 1:
            mix = f"amix=inputs={len(audio_labels)}:duration=longest:dropout_transition=0:normalize=0,"
        graph.append("".join(audio_labels) + mix + f"apad,atrim=duration={ff_number(spec['duration'])}[aout]")
    command += ["-filter_complex", ";".join(graph), "-map", "[vout]", "-map_metadata", "-1", "-map_chapters", "-1"]
    if audio_labels:
        command += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    command += ["-t", ff_number(spec["duration"]), "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-movflags", "+faststart", str(output)]
    return command


def print_summary(spec: dict[str, Any], output: Path | None = None) -> None:
    print(f"source: {spec['source'].name} {spec['source_width']}x{spec['source_height']} {spec['duration']:.3f}s")
    print(f"overlays: {len(spec['overlays'])}  sfx: {len(spec['sfx'])}")
    for index, item in enumerate(spec["overlays"], 1):
        print(f"  overlay {index}: {item['path'].name} {item['start']:.3f}–{item['end']:.3f}s at ({item['x']},{item['y']}) width={item['width']}")
    for index, item in enumerate(spec["sfx"], 1):
        print(f"  sfx {index}: {item['path'].name} at {item['at']:.3f}s gain={item['gain']}")
    if output:
        print(f"output: {output}")


def input_paths(spec: dict[str, Any]) -> list[Path]:
    return [
        spec["timeline"], spec["source"],
        *(item["path"] for item in spec["overlays"]),
        *(item["path"] for item in spec["sfx"]),
    ]


def reject_input_output_collision(spec: dict[str, Any], output: Path) -> None:
    resolved_output = output.resolve()
    for input_path in input_paths(spec):
        if resolved_output == input_path.resolve():
            fail(f"输出不能覆盖输入：{input_path.name}。")
        if output.exists():
            try:
                if output.samefile(input_path):
                    fail(f"输出与输入是同一个文件或硬链接，拒绝覆盖：{input_path.name}。")
            except OSError:
                pass


def temporary_output_path(output: Path) -> Path:
    file_descriptor, name = tempfile.mkstemp(
        prefix=f".{output.stem}.", suffix=".tmp.mp4", dir=str(output.parent)
    )
    os.close(file_descriptor)
    return Path(name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="使用本地口播视频、透明叠片和你提供的短音效完成离线合成。")
    parser.add_argument("timeline", type=Path, help="timeline JSON 文件")
    parser.add_argument("-o", "--output", type=Path, required=True, help="输出 MP4")
    parser.add_argument("--check", action="store_true", help="只检查，不渲染")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    args = parser.parse_args(argv)
    try:
        for name in ("ffmpeg", "ffprobe"):
            if not shutil.which(name):
                fail(f"找不到 {name}，请检查 FFmpeg 安装与 PATH。")
        spec = inspect_timeline(args.timeline)
        output = args.output.expanduser().absolute()
        if output.suffix.lower() != ".mp4":
            fail("输出文件必须使用 .mp4 扩展名。")
        reject_input_output_collision(spec, output)
        if output.is_symlink() or (output.exists() and not output.is_file()):
            fail("输出只能是普通文件，不能写入符号链接或目录。")
        if output.exists() and not args.force:
            fail(f"输出已存在：{output}。需要覆盖时加 --force。")
        parent = next(p for p in output.parents if p.exists())
        if not parent.is_dir() or not os.access(parent, os.W_OK):
            fail("输出目录不可写。")
        print_summary(spec, None if args.check else output)
        if args.check:
            print("检查通过，未执行渲染。")
            return 0
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = temporary_output_path(output)
        try:
            completed = subprocess.run(build_command(spec, temporary, True), check=False)
            if completed.returncode or temporary.stat().st_size == 0:
                fail("合成失败，临时输出已清理。请查看上方的 FFmpeg 提示。")
            reject_input_output_collision(spec, output)
            if args.force:
                os.replace(temporary, output)
            else:
                os.link(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
        print(f"合成完成：{output}")
        return 0
    except KeyboardInterrupt:
        print("合成已中断。", file=sys.stderr)
        return 130
    except (ComposeError, OSError, ValueError, RuntimeError, OverflowError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
