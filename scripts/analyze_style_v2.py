#!/usr/bin/env python3
"""基于真实画面的动漫风格检测（替代 analyze_style.py 的文案猜测）。

为什么重写（SOP §30）：
旧 analyze_style.py 的 classify_shot() 只看分镜表文本
（shot_type/scene/characters），根本不解码画面——
「wide → CG」「closeup+材质词 → REALISTIC」全是文案启发式。
E01 v2 的 70 镜明明全是赛璐璐，它却报 59%，因为规则还是按旧版经验写的。

本脚本直接分析成片像素，判据：
  1. 边缘密度（Sobel）：赛璐璐有粗黑描边 → 边缘密度高且峰锐
  2. 颜色丰富度：3D CG 有大量渐变中间色 → 唯一色数多
  3. 平坦区域占比：赛璐璐大片平涂 → 局部方差小
  4. 饱和度分布：动漫常用高饱和平涂

综合得分 → ANIME / CG

用法：
  python3 scripts/analyze_style_v2.py E01
  python3 scripts/analyze_style_v2.py E01 --samples 14
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"
FFMPEG = "ffmpeg"
W, H = 384, 288      # 分析用的降采样尺寸


def probe_dur(p: Path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(p)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3)) if m else 0.0


def grab(p: Path, t: float):
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}",
         "-i", str(p), "-frames:v", "1",
         "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    if len(r.stdout) < W*H*3:
        return None
    return np.frombuffer(r.stdout[:W*H*3], dtype=np.uint8).reshape(H, W, 3).astype(np.float32)


def sobel_mag(gray):
    """Sobel 梯度幅值。"""
    kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32)
    ky = kx.T
    from numpy.lib.stride_tricks import sliding_window_view
    win = sliding_window_view(gray, (3, 3))
    gx = (win * kx).sum(axis=(2, 3))
    gy = (win * ky).sum(axis=(2, 3))
    return np.hypot(gx, gy)


def analyse_frame(img):
    """返回该帧的风格特征。"""
    gray = img.mean(axis=2)

    # 1) 边缘：Sobel 峰值（赛璐璐描边会产生很强的边缘）
    mag = sobel_mag(gray)
    edge_strong = float((mag > 60).mean())        # 强边缘占比
    edge_mean = float(mag.mean())

    # 2) 颜色丰富度：量化到 5 bit/通道后的唯一色数
    q = (img // 8).astype(np.uint8)
    flat = q[:, :, 0].astype(np.int32)*1024 + q[:, :, 1].astype(np.int32)*32 + q[:, :, 2]
    uniq = len(np.unique(flat))
    colorful = uniq / (W*H) * 100                  # 唯一色占比 %

    # 3) 平坦区域：3x3 局部方差（赛璐璐大片平坦）
    from numpy.lib.stride_tricks import sliding_window_view
    win = sliding_window_view(gray, (3, 3))
    lv = win.var(axis=(2, 3))
    flat_ratio = float((lv < 4).mean())            # 平坦区占比

    # 4) 饱和度
    mx = img.max(axis=2); mn = img.min(axis=2)
    sat = np.where(mx > 0, (mx-mn)/(mx+1e-6), 0)
    sat_mean = float(sat.mean())

    # 评分：赛璐璐特征 = 强边缘多 + 唯一色少 + 平坦多
    score = 0.0
    score += min(edge_strong / 0.06, 1.0) * 35     # 强边缘占比 6% 满分
    score += max(0, 1 - colorful / 2.2) * 35       # 唯一色占比 <2.2% 满分
    score += min(flat_ratio / 0.6, 1.0) * 20       # 平坦区 60% 满分
    score += min(sat_mean / 0.35, 1.0) * 10        # 饱和度

    return {
        "score": round(score, 1),
        "edge_strong": round(edge_strong, 4),
        "edge_mean": round(edge_mean, 2),
        "uniq_pct": round(colorful, 2),
        "flat": round(flat_ratio, 3),
        "sat": round(sat_mean, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--samples", type=int, default=14)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    ep = args.ep
    mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    if not mp4.exists():
        mp4 = D / "runs" / ep / "cut" / f"{ep}_v2_final.mp4"
    if not mp4.exists():
        print(f"❌ 找不到成片")
        return 1

    dur = probe_dur(mp4)
    n = args.samples
    times = [dur * (i + 0.5) / n for i in range(n)]

    rows = []
    for t in times:
        img = grab(mp4, t)
        if img is None:
            continue
        rows.append((t, analyse_frame(img)))

    if not rows:
        print("❌ 抽帧全失败")
        return 1

    scores = [r[1]["score"] for r in rows]
    anime = sum(1 for s in scores if s >= 55)
    cg = sum(1 for s in scores if s < 55)
    avg = sum(scores) / len(scores)

    if args.json:
        print(json.dumps({"ep": ep, "anime": anime, "cg": cg,
                          "avg": round(avg,1), "frames": [
                              {"t": round(t,1), **f} for t, f in rows]},
                         ensure_ascii=False, indent=1))
        return 0

    print(f"  {ep}  成片 {mp4.name}  时长 {dur:.1f}s  抽样 {len(rows)} 帧")
    print(f"  {'时间':<8}{'得分':<7}{'强边缘':<9}{'唯一色%':<9}{'平坦':<8}{'饱和':<7}判定")
    print("  " + "-"*62)
    for t, f in rows:
        verdict = "动漫 ✅" if f["score"] >= 55 else "CG ❌"
        print(f"  {t:<8.1f}{f['score']:<7.1f}{f['edge_strong']:<9.4f}"
              f"{f['uniq_pct']:<9.2f}{f['flat']:<8.3f}{f['sat']:<7.3f}{verdict}")
    print("  " + "-"*62)
    print(f"  动漫 {anime}/{len(rows)} = {anime/len(rows)*100:.0f}%   平均分 {avg:.1f}")
    print(f"  {'✅ 整体是动漫' if anime/len(rows) >= 0.8 else '⚠️ 混有 CG 风格帧'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
