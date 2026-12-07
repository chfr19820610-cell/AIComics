#!/usr/bin/env python3
"""motion-gate — AI 视频运动质量判定（自包含，可单独拷走）

判四类问题，每类给可调阈值：
  FROZEN   静止崩坏：静止帧占比 >= 40%
  STALLED  后半段停滞：后半段静止 >= 60%
  JUMPY    跳切崩坏：单帧差 > 20 的次数 > 12
  BLANK    空镜：帧差均值 < 0.8

依赖：python3 + numpy + ffmpeg（系统装有 ffmpeg 即可）

用法：
    python motion_gate.py video.mp4
    python motion_gate.py shot.mp4 --json
    python motion_gate.py ./videos/            # 目录批量
    python motion_gate.py video.mp4 --frozen 35 --jumpy 15

退出码：0 = 全部通过；1 = 有异常
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("需要 numpy：pip install numpy", file=sys.stderr)
    sys.exit(2)

# ── 可调阈值（命令行可覆盖）───────────────────────────────
DEFAULTS = {
    "frozen_pct": 40.0,   # 静止帧占比 >= 此值 → FROZEN
    "tail_pct": 60.0,     # 后半段静止 >= 此值 → STALLED
    "jumpy_cnt": 12,      # 跳变次数 > 此值 → JUMPY
    "jump_diff": 20.0,    # 单帧差 > 此值算跳变
    "static_diff": 0.5,   # 单帧差 < 此值算静止
    "blank_mean": 0.8,    # 帧差均值 < 此值 → BLANK
}


def frame_diffs(path: str, gw: int = 160, gh: int = 120):
    """解码为 160x120 灰度近似，返回相邻帧平均差数组 + 帧数。"""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
         "-vf", f"scale={gw}:{gh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    buf = r.stdout
    n = len(buf) // (gw * gh * 3)
    if n < 2:
        return None, n
    fr = np.frombuffer(buf[:n * gw * gh * 3], dtype=np.uint8).reshape(n, gh, gw, 3).astype(np.float32)
    d = np.array([float(np.abs(fr[i] - fr[i - 1]).mean()) for i in range(1, n)])
    return d, n


def judge(d, n, th: dict):
    """返回 (flags, metrics)"""
    flags = []
    static = int((d < th["static_diff"]).sum())
    jumps = int((d > th["jump_diff"]).sum())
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
    if m["static_pct"] >= th["frozen_pct"]:
        flags.append("FROZEN")
    if jumps > th["jumpy_cnt"]:
        flags.append("JUMPY")
    if m["tail_static_pct"] >= th["tail_pct"]:
        flags.append("STALLED")
    if m["mean"] < th["blank_mean"]:
        flags.append("BLANK")
    return flags, m


def check_one(path: Path, th: dict) -> dict:
    if not path.exists():
        return {"file": str(path), "error": "not found"}
    d, n = frame_diffs(str(path))
    if d is None:
        return {"file": str(path), "error": f"too few frames ({n})"}
    flags, m = judge(d, n, th)
    return {"file": str(path), "flags": flags, **m}


def verdict(flags) -> str:
    return "PASS" if not flags else "FAIL(" + ",".join(flags) + ")"


def main():
    ap = argparse.ArgumentParser(description="AI 视频运动质量判定")
    ap.add_argument("target", help="视频文件或目录")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    for k in DEFAULTS:
        ap.add_argument(f"--{k.replace('_', '-')}", type=float, default=DEFAULTS[k])
    a = ap.parse_args()

    th = {k: getattr(a, k) for k in DEFAULTS}
    tgt = Path(a.target)

    if tgt.is_dir():
        files = sorted(list(tgt.glob("*.mp4")) + list(tgt.glob("*.mov")) + list(tgt.glob("*.webm")))
        if not files:
            print(f"目录里没有视频：{tgt}", file=sys.stderr)
            return 2
    elif tgt.is_file():
        files = [tgt]
    else:
        print(f"路径不存在：{tgt}", file=sys.stderr)
        return 2

    rows = [check_one(f, th) for f in files]

    if a.json:
        print(json.dumps({"thresholds": th, "rows": rows}, ensure_ascii=False, indent=1))
    else:
        print(f"{'文件':40} {'静%':>6} {'跳':>4} {'后半静%':>8} {'帧差':>6}  结果")
        print("-" * 82)
        for r in rows:
            if "error" in r:
                print(f"{Path(r['file']).name:40} {'-':>6} {'-':>4} {'-':>8} {'-':>6}  ERROR({r['error']})")
            else:
                print(f"{Path(r['file']).name:40} {r['static_pct']:>6.1f} {r['jumps']:>4} "
                      f"{r['tail_static_pct']:>8.1f} {r['mean']:>6.2f}  {verdict(r['flags'])}")
        bad = sum(1 for r in rows if r.get("flags"))
        print()
        print(f"共 {len(rows)} 个，通过 {len(rows)-bad}，异常 {bad}")

    return 0 if all(not r.get("flags") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
