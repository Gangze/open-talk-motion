#!/usr/bin/env python3
"""Rebuild the offline catalog snapshots and Markdown from the public JSON/CSV."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references"


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def between(text, left, right, value):
    a = text.index(left) + len(left)
    b = text.index(right, a)
    return text[:a] + value + text[b:]


def handbook(shots):
    lines = [
        f"# {len(shots)} 个镜头的拍法与剪法", "",
        "[打开可筛选的镜头库](../index.html) · [原片六段复盘](making-of.md) · [拍前示范](shooting.md)", "",
        "每个时间区间对应原片中的一个镜头。画面变化用镜内相对帧记录，按每秒 30 帧计。新片优先找口播重音、接触帧和状态变化，按需要平移或拉伸间隔。带「改字」入口的镜头配有可编辑图层。其余镜头提供拍法、动作顺序和替代方案。", "",
    ]
    for category in dict.fromkeys(s["category"] for s in shots):
        links = [f"[{s['id']} {s['title']}](#{s['id']})" for s in shots if s["category"] == category]
        lines.extend([f"**{category}**　" + "　".join(links), ""])
    for s in shots:
        key = s["id"]
        edit = f"　·　[改字](../assets/editor.html#{s['template']})" if s["template"] else ""
        lines.extend([
            f'<a id="{key}"></a>', f"## {key}　{s['title']}", "",
            f"{s['category']}　·　{s['original_in']}–{s['original_out']}　·　{s['duration_frames']} 帧" + edit, "",
            f"- **拍摄**　{s['shoot']}", f"- **触发**　{s['trigger']}",
            f"- **退场**　{s['exit']}", f"- **替代**　{s['fallback']}", "",
            "| 第几帧 | 镜内秒 | 画面动作 |", "|---:|---:|---|"
        ])
        lines.extend(f"| {b['frame']} | {b['frame']/30:.2f} | {b['action']} |" for b in s["beats"])
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="用公开数据更新网页和镜头手册")
    parser.add_argument("--check", action="store_true", help="只核对内嵌数据是否一致")
    args = parser.parse_args()
    shots = json.loads((REF / "patterns.json").read_text(encoding="utf-8"))
    keys = set()
    for s in shots:
        if not re.fullmatch(r"[0-9]{2}[A-Z]", s["id"]) or s["id"] in keys:
            raise ValueError("镜号无效或重复")
        keys.add(s["id"])
        if any(not 0 <= b["frame"] < s["duration_frames"] for b in s["beats"]):
            raise ValueError("镜内帧越界 " + s["id"])
    cues = {}
    with (REF / "sound-cues.csv").open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            sec = float(row["镜内秒"])
            if row["镜号"] not in keys or not math.isfinite(sec) or sec < 0:
                raise ValueError("声音时间表中存在无效记录")
            cues.setdefault(row["镜号"], []).append([sec, row["动作声类别"], row["留白段内"] == "是"])
    home = ROOT / "index.html"
    planner = ROOT / "assets" / "plan.html"
    page = home.read_text(encoding="utf-8")
    for key, data in (("db", shots), ("cues", cues)):
        page = between(page, f'<script type="application/json" id="{key}">', "</script>", encode(data))
    fields = ("id", "title", "shoot", "trigger", "exit", "fallback", "template", "category")
    rows = [encode([s[k] for k in fields]) for s in shots]
    plan = between(planner.read_text(encoding="utf-8"), "const library=[\n", "\n];", ",\n".join(rows))
    results = [(home, page), (planner, plan), (REF / "patterns.md", handbook(shots))]
    for p, content in results:
        if not p.exists() or content != p.read_text(encoding="utf-8"):
            if args.check:
                raise SystemExit("需要同步 " + p.name)
            p.write_text(content, encoding="utf-8")
    print(len(shots), "镜头 /", sum(len(s["beats"]) for s in shots), "动作 /",
          sum(map(len, cues.values())), "声音记录")


if __name__ == "__main__":
    main()
