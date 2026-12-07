#!/usr/bin/env python3
"""260 坏镜亮度分诊：区分「纯运动缺失」与「内容/光照不足」。

判据：
  - 中间帧平均亮度 < 30/255  → 过暗（内容不足，16 步未必能治）
  - 亮度正常但帧差小          → 纯运动缺失（16 步应能治）
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ASSETS = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12/assets")


def frame_stats(path: str, gw=96, gh=72):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
         "-vf", f"scale={gw}:{gh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    buf = r.stdout
    n = len(buf) // (gw * gh * 3)
    if n < 2:
        return None
    fr = np.frombuffer(buf[:n * gw * gh * 3], dtype=np.uint8).reshape(n, gh, gw, 3).astype(np.float32)
    lum = fr.mean(axis=3)                     # (n, gh, gw)
    frame_mean = lum.reshape(n, -1).mean(axis=1)
    mid = frame_mean[n // 2]
    # 对比度：帧内标准差（内容丰富度代理）
    contrast = float(lum[n // 2].std())
    return {"frames": n, "lum_mid": round(float(mid), 1),
            "lum_mean": round(float(frame_mean.mean()), 1),
            "lum_min": round(float(frame_mean.min()), 1),
            "contrast": round(contrast, 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    items = json.load(open(a.list, encoding="utf-8"))
    rows = []
    for x in items:
        ep, sid = x["ep"], x["shot"]
        f = ASSETS / ep / "h3video" / f"{ep}_{sid}_h3.mp4"
        if not f.exists():
            continue
        s = frame_stats(str(f))
        if not s:
            continue
        flags = x.get("flags", [])
        dark = s["lum_mid"] < 30
        low_contrast = s["contrast"] < 12
        rows.append({"ep": ep, "shot": sid, "flags": flags, **s,
                     "too_dark": dark, "flat": low_contrast,
                     "verdict": "过暗/内容不足" if dark else ("平/低对比" if low_contrast else "有内容·缺运动")})
    from collections import Counter
    c = Counter(r["verdict"] for r in rows)
    print(f"分诊 {len(rows)} 镜")
    for k, v in c.most_common():
        print(f"  {k}: {v}")
    print()
    print("最暗的 10 镜：")
    for r in sorted(rows, key=lambda x: x["lum_mid"])[:10]:
        print(f"  {r['ep']}/{r['shot']:<5} lum={r['lum_mid']:<7} contrast={r['contrast']:<6} {r['verdict']}")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n写出 {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
