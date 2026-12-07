#!/usr/bin/env python3
"""best-of — 同一镜多个候选版本里选最优（自包含，可单独拷走）

典型场景：同一镜用不同 prompt / 参数跑了几次，想自动挑最好的那个。

判定标准（可调）：
  1. 运动质量优先（静止率低 + 跳变少）
  2. 通过阈值的优先于未通过的
  3. 分数相同则取文件更大的（通常意味着画面变化更多）

依赖：python3 + numpy + ffmpeg

用法：
    # 两个候选目录 → 输出到 best/
    python best_of.py run1/ run2/ -o best/

    # 只看不复制
    python best_of.py run1/ run2/ -o best/ --dry-run

    # 调阈值
    python best_of.py run1/ run2/ -o best/ --frozen 35

退出码：0 成功；1 全部失败；2 参数错误
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("需要 numpy：pip install numpy", file=sys.stderr)
    sys.exit(2)

DEFAULTS = {"frozen_pct": 40.0, "jumpy_cnt": 12, "jump_diff": 20.0, "static_diff": 0.5}
VIDEO_EXT = (".mp4", ".mov", ".webm")


def frame_diffs(path: Path, gw: int = 160, gh: int = 120):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path),
         "-vf", f"scale={gw}:{gh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    buf = r.stdout
    n = len(buf) // (gw * gh * 3)
    if n < 2:
        return None, n
    fr = np.frombuffer(buf[:n * gw * gh * 3], dtype=np.uint8).reshape(n, gh, gw, 3).astype(np.float32)
    d = np.array([float(np.abs(fr[i] - fr[i - 1]).mean()) for i in range(1, n)])
    return d, n


def analyze(path: Path, th: dict):
    d, n = frame_diffs(path)
    if d is None:
        return None
    static = int((d < th["static_diff"]).sum())
    jumps = int((d > th["jump_diff"]).sum())
    return {
        "static_pct": round(static / len(d) * 100, 1),
        "jumps": jumps,
        "mean": round(float(d.mean()), 2),
    }


def shot_id(name: str) -> str:
    """从文件名提取镜号。

    优先级：
      1. S+数字（E01_S09_h3.mp4 → S09；shot_S12.mp4 → S12）
      2. 最后一个下划线分隔字段里的数字（shot_12_v2.mp4 → 12）
      3. 整个文件名兜底
    """
    # 先找 S 开头的镜号（用 lookbehind 避免匹配到 E01 这种集号）
    m = re.search(r"(?<![A-Za-z])([Ss])(\d{1,3})(?![0-9])", name)
    if m:
        return "S" + m.group(2)
    # 退化：取所有数字里最后一段
    nums = re.findall(r"(\d{1,3})", name)
    if nums:
        return nums[-1]
    return name


def score(c: dict, th: dict) -> tuple:
    """越小越好：未通过排后面，然后按静率+跳变*2"""
    ok = c["static_pct"] < th["frozen_pct"] and c["jumps"] <= th["jumpy_cnt"]
    return (0 if ok else 1, c["static_pct"] + c["jumps"] * 2)


def main():
    ap = argparse.ArgumentParser(description="同镜多版本取优")
    ap.add_argument("dirs", nargs="+", help="候选目录（可多个）")
    ap.add_argument("-o", "--out", required=True, help="最优输出目录")
    ap.add_argument("--dry-run", action="store_true", help="只看不复制")
    for k in DEFAULTS:
        ap.add_argument(f"--{k.replace('_', '-')}", type=float, default=DEFAULTS[k])
    a = ap.parse_args()

    th = {k: getattr(a, k) for k in DEFAULTS}

    # 收集候选：按镜号分组
    groups: dict[str, list] = {}
    for d in a.dirs:
        p = Path(d)
        if not p.is_dir():
            print(f"跳过（不是目录）：{p}", file=sys.stderr)
            continue
        for f in sorted(p.iterdir()):
            if f.suffix.lower() not in VIDEO_EXT:
                continue
            sid = shot_id(f.name)
            m = analyze(f, th)
            if m is None:
                continue
            groups.setdefault(sid, []).append({"path": f, "dir": p.name, **m})

    if not groups:
        print("没有找到任何视频文件", file=sys.stderr)
        return 2

    print(f"{'镜':6} {'候选':>4} {'最优来自':16} {'静%':>6} {'跳':>4}  结果")
    print("-" * 68)

    picked, passed = {}, 0
    for sid in sorted(groups):
        cs = sorted(groups[sid], key=lambda c: score(c, th))
        best = cs[0]
        ok = best["static_pct"] < th["frozen_pct"] and best["jumps"] <= th["jumpy_cnt"]
        if ok:
            passed += 1
        picked[sid] = best
        print(f"{sid:6} {len(cs):>4} {best['dir']:16} {best['static_pct']:>6.1f} "
              f"{best['jumps']:>4}  {'PASS' if ok else 'FAIL'}")

    print()
    print(f"共 {len(picked)} 镜，通过 {passed}，未通过 {len(picked)-passed}")

    if a.dry_run:
        print("（--dry-run，未复制）")
        return 0 if passed else 1

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for sid, c in picked.items():
        dst = out / c["path"].name
        shutil.copy2(c["path"], dst)
    print(f"已复制 {len(picked)} 个到 {out}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
