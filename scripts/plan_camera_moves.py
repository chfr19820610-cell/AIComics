#!/usr/bin/env python3
"""给 35 镜分配运镜 —— 把 fixed camera 换成具体机位运动。

根因：E01 35/35 镜全部写死 fixed camera，零运镜 = 呆板。
本脚本按景别分配运镜，dry-run 先看不改。

用法：
    python scripts/plan_camera_moves.py E01            # dry-run 打印方案
    python scripts/plan_camera_moves.py E01 --apply    # 落盘
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PROMPTS = BASE / "state" / "projects" / "xianxia-12" / "prompts"

# 按景别分配运镜（越强烈的镜头用越明显的运镜）
MOVES = {
    "wide": [
        "camera slowly dollies in toward the scene",
        "camera pans slowly left to right across the scene",
        "camera slowly pushes in",
    ],
    "medium": [
        "camera slowly pushes in toward the subject",
        "camera slowly dollies in on the subject",
        "camera tracks slowly leftward past the subject",
    ],
    "close": [
        "camera slowly pushes in on the face",
        "camera slowly dollies closer",
        "camera slowly tilts up the face",
    ],
    "unmarked": [
        "camera slowly pushes in",
    ],
}


def shot_kind(text: str) -> str:
    low = text.lower()
    if re.search(r"(extreme close-up|close-up|close up|macro|medium close-up)", low):
        return "close"
    if re.search(r"(medium shot|medium-wide|medium wide|full shot|two-shot)", low):
        return "medium"
    if re.search(r"(wide shot|long shot|establishing)", low):
        return "wide"
    return "unmarked"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--apply", action="store_true", help="落盘（默认只 dry-run）")
    a = ap.parse_args()

    p = PROMPTS / f"{a.ep}_35_en_v2.json"
    if not p.exists():
        print(f"找不到 {p}", file=sys.stderr)
        return 2

    d = json.loads(p.read_text(encoding="utf-8"))
    plan = {}
    for i, sid in enumerate(sorted(d)):
        t = d[sid]
        if "fixed camera" not in t:
            plan[sid] = {"kind": shot_kind(t), "move": None, "changed": False}
            continue
        kind = shot_kind(t)
        pool = MOVES[kind]
        # 轮换分配，避免 35 镜全用同一个运镜
        move = pool[i % len(pool)]
        plan[sid] = {"kind": kind, "move": move, "changed": True}

    print(f"{'镜':6} {'景别':10} {'新机位'}")
    print("-" * 70)
    for sid in sorted(plan):
        e = plan[sid]
        if e["changed"]:
            print(f"{sid:6} {e['kind']:10} {e['move']}")
        else:
            print(f"{sid:6} {e['kind']:10} (保持原样)")

    n = sum(1 for v in plan.values() if v["changed"])
    print()
    print(f"共 {len(d)} 镜，需改机位 {n} 镜")

    if not a.apply:
        print("（dry-run，未落盘；加 --apply 才写）")
        return 0

    for sid, e in plan.items():
        if e["changed"]:
            # 2026-12-10：替换时补逗号分隔。
            # 原句形如 "... his arm fixed camera, muted light."
            # 直接 replace 会得到 "... his arm camera pushes in ..., muted light."
            # 少了逗号，模型可能把 "arm camera" 当词组（S16 实测出现过这个瑕疵）
            before = d[sid]
            d[sid] = d[sid].replace(", fixed camera", ", " + e["move"])
            if d[sid] == before:
                # 没有前置逗号的写法，退化为加逗号
                d[sid] = d[sid].replace(" fixed camera", ", " + e["move"])
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已落盘 {n} 镜到 {p.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
