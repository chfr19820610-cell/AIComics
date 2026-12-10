#!/usr/bin/env python3
"""运动质量检测：补上验收链的最大盲区。

背景（2026-11-25 事故）：
整季 840 镜用 --steps 8（官方默认 16），导致成片出现两类崩坏，
而 accept_one / qc_episode / analyze_style 全都查不出来——
它们只看时长、字幕、音频、单帧色彩，**没有任何帧间运动指标**。
结果 70% 静止帧的成片能"9 项全过"。

本脚本检测四类问题：
  1. FROZEN    静止崩坏：静止帧占比过高（8 步典型症状，S27 达 70%）
  2. JUMPY     跳切崩坏：帧差 >20 的跳变次数过多（运镜词/首帧不匹配导致）
  3. STALLED   后半段停滞：动作只在前半段，后段泄气
  4. BLANK     空镜：整段几乎无内容变化

用法：
  python3 scripts/check_motion.py E01                 # 检整集成片
  python3 scripts/check_motion.py E01 --shots         # 逐镜检 h3video/
  python3 scripts/check_motion.py E01 --json          # 机器可读
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")

# 阈值（2026-12-07 起从 skills/motion-gate 导入，单一真相源）
# 此前硬编码在这里，拆 skill 后两份会漂移
_SKILL_DIR = Path(__file__).parent.parent / "skills" / "motion-gate" / "scripts"
if _SKILL_DIR.exists():
    sys.path.insert(0, str(_SKILL_DIR))
    from motion_gate import DEFAULTS as _MG
    FROZEN_PCT = _MG["frozen_pct"]
    TAIL_PCT = _MG["tail_pct"]
    JUMPY_CNT = int(_MG["jumpy_cnt"])
    JUMP_DIFF = _MG["jump_diff"]
    STATIC_DIFF = _MG["static_diff"]
else:
    # 回退：skill 缺失时用原值（保证脚本单文件也能跑）
    FROZEN_PCT = 40
    TAIL_PCT = 60
    JUMPY_CNT = 12
    JUMP_DIFF = 20.0
    STATIC_DIFF = 0.5


def frame_diffs(path: str, gw=160, gh=120):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
         "-vf", f"scale={gw}:{gh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    buf = r.stdout
    n = len(buf) // (gw * gh * 3)
    if n < 2:
        return None
    fr = np.frombuffer(buf[:n*gw*gh*3], dtype=np.uint8).reshape(n, gh, gw, 3).astype(np.float32)
    return np.array([float(np.abs(fr[i]-fr[i-1]).mean()) for i in range(1, n)]), n


def judge(d, n):
    """返回 (flags, metrics)"""
    flags = []
    static = int((d < STATIC_DIFF).sum())
    jumps = int((d > JUMP_DIFF).sum())
    half = len(d) // 2
    tail_static = float((d[half:] < 0.6).mean()) if len(d) > half else 0.0
    m = {
        "frames": n,
        "mean": round(float(d.mean()), 2),
        "max": round(float(d.max()), 1),
        "static_pct": round(static / len(d) * 100, 1),
        "jumps": jumps,
        "tail_static_pct": round(tail_static * 100, 1),
    }
    if m["static_pct"] >= FROZEN_PCT:
        flags.append("FROZEN")
    if jumps > JUMPY_CNT:
        flags.append("JUMPY")
    if m["tail_static_pct"] >= TAIL_PCT:
        flags.append("STALLED")
    if m["mean"] < 0.8:
        flags.append("BLANK")
    return flags, m


def check_shots(ep):
    vdir = D / "assets" / ep / "h3video"
    files = sorted(vdir.glob(f"{ep}_S*_h3.mp4"))
    if not files:
        print(f"❌ 无镜头: {vdir}")
        return 1
    rows = []
    for f in files:
        sid = f.stem.split("_")[1]
        r = frame_diffs(str(f))
        if not r:
            continue
        flags, m = judge(r[0], r[1])
        rows.append({"shot": sid, **m, "flags": flags})
    return rows


def check_episode(ep):
    mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    if not mp4.exists():
        mp4 = D / "runs" / ep / "cut" / f"{ep}_v2_final.mp4"
    if not mp4.exists():
        print(f"❌ 无成片")
        return 1
    r = frame_diffs(str(mp4), 192, 144)
    if not r:
        print(f"❌ 解码失败")
        return 1
    flags, m = judge(r[0], r[1])
    return [{"shot": "ALL", **m, "flags": flags}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = check_shots(args.ep) if args.shots else check_episode(args.ep)
    if isinstance(rows, int):
        return rows

    bad = [r for r in rows if r["flags"]]

    if args.json:
        print(json.dumps({"ep": args.ep, "total": len(rows),
                          "bad": len(bad), "rows": rows},
                         ensure_ascii=False, indent=1))
        return 0 if not bad else 2

    print(f"  {args.ep} 运动质量检测（{len(rows)} 项）")
    print(f"  {'项':<6}{'帧':<5}{'静止%':<8}{'跳变':<6}{'后半静止%':<11}{'帧差':<7}问题")
    print("  " + "-" * 62)
    for r in rows:
        f = ",".join(r["flags"])
        print(f"  {r['shot']:<6}{r['frames']:<5}{r['static_pct']:<8}"
              f"{r['jumps']:<6}{r['tail_static_pct']:<11}{r['mean']:<7}{f}")
    print("  " + "-" * 62)
    print(f"  异常 {len(bad)}/{len(rows)}")
    if bad:
        from collections import Counter
        c = Counter(fl for r in bad for fl in r["flags"])
        print(f"  类型分布: {dict(c)}")
        print("  ❌ 不合格")
        return 2
    print("  ✅ 运动质量通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
