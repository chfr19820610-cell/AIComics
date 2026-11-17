#!/usr/bin/env python3
"""⚠️ 实验性脚本，**不可用于生产判定**（2026-11-18 实测证伪）

检测生成视频里模型"自绘假字幕"（§23 类伪影）。

背景：H3 会在画面底部画出带描边的汉字状纹理，与真实字幕重叠。§23 已记录
prompt 元语言（speaking / lips moving 等）会触发；但 2026-11-18 实测发现
**即使 prompt 干净**，紧张场景的 closeup 也会自发出现（E03/S22）。

判据（对每一帧）：
  画面底部带（默认 y 下 30%）的"文字状纹理强度" = 该带内高频边缘像素占比，
  再除以中段同名指标。文字是密集的高对比细笔画，比值会明显高于自然纹理。
  比值超阈值且底部绝对强度也高 → 疑似假字幕。

只看底部而不看整幅，是为了避免把"雨丝、锁链、纹饰"这类合法高细节误判。

用法:
    python scripts/detect_fake_subs.py                 # 扫全部已生成
    python scripts/detect_fake_subs.py E03             # 只扫某集
    python scripts/detect_fake_subs.py E03 --frames 4  # 每镜抽 4 帧

## 为什么不可用（实测）

用"底部最密行梯度"作判据，在 E03 上检出 26/70 镜，人工复核发现**绝大部分是误报**：

| 镜 | peak | 底部实际内容 | 判定 |
|---|---|---|---|
| S35 | 20.4 | 手抓栏杆 + 石头纹理 | 误报 |
| S44 | 9.7 | 金黑二气旋柱特效 | 误报 |
| S29 | 未检出 | 平滑皮肤/衣袍 | 正确 |
| S22 | 9.39 | **真实假字幕** | 真阳性 |

根因：**文字笔画的梯度强度远低于手指、石纹、特效**，所以"底部高梯度"无法
区分文字与细节纹理，阈值无论怎么调都会在漏检与误报之间摆动。

**若要真正自动化**，必须用 OCR（识别文字）或 VLM（语义判断），成本显著高于
人工抽检。当前策略：**每集完成后人工抽 10 镜复核**（E01/E02/E03 已做）。

保留本脚本仅作记录，避免后人重复踩同一个坑。
"""

import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "state", "projects", "xianxia-12")
FFMPEG = "/Users/eric/.local/bin/ffmpeg"
if not os.path.exists(FFMPEG):
    FFMPEG = "ffmpeg"

W, H = 512, 384
# 只用画面最低 15% 的"最密行强度"作判据。
# 实测校准（E03）：已知假字幕 S22 底部最密行 = 9.4，无字幕对照 S29 = 2.3。
# 原先用"底部边缘密度占比"（0.005 vs 0.003）区分度太差，会漏检。
BOTTOM_START = 0.85        # 从画面高度的 85% 处开始算
ROW_THRESHOLD = 6.0        # 最密行平均梯度幅值超过此值即疑似


def grab_frames(path, count):
    """以恒定间隔抽 count 帧，返回灰度 ndarray 列表。

    走临时文件而不是 image2pipe：实测 `-f image2pipe -vcodec png -` 在本机
    返回空 stdout（ffmpeg 退出码 0 但管道无数据），导致整个检测恒为 0 命中。
    """
    import glob as _glob
    import tempfile

    # 必须用默认 loglevel：`-loglevel error` 会把 Duration 这类 info 级输出一起吞掉，
    # 导致 dur 恒为 0、整个检测静默返回空结果（2026-11-18 踩过，排查了两轮）。
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path],
                       capture_output=True, text=True)
    dur = 0.0
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            dur = int(h) * 3600 + int(m) * 60 + float(s)
            break
    if dur <= 0:
        return []

    tmpdir = tempfile.mkdtemp(prefix="fakesub_")
    outs = []
    try:
        for i in range(count):
            ts = dur * (i + 0.5) / count
            dst = os.path.join(tmpdir, f"f{i:02d}.png")
            subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                            "-ss", f"{ts:.3f}", "-i", path, "-frames:v", "1", dst],
                           capture_output=True)
            if not os.path.exists(dst) or os.path.getsize(dst) < 1000:
                continue
            try:
                im = Image.open(dst).convert("L")
                outs.append(np.asarray(im.resize((W, H)), dtype=np.float32))
            except Exception:
                continue
    finally:
        for f in _glob.glob(os.path.join(tmpdir, "*")):
            try:
                os.unlink(f)
            except Exception:
                pass
        try:
            os.rmdir(tmpdir)
        except Exception:
            pass
    return outs


def edge_density(gray):
    """Sobel 幅值超过阈值的像素占比。"""
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    mag = np.hypot(gx, gy)
    return float((mag > 60.0).mean())


def frame_score(gray):
    """返回底部带内逐行梯度均值中的最大值（文字行会显著突出）。"""
    h = gray.shape[0]
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    mag = np.hypot(gx, gy)
    bot = mag[int(h * BOTTOM_START):, :]
    if bot.size == 0:
        return 0.0, 0.0
    rowd = bot.mean(axis=1)
    peak = float(rowd.max())
    # 峰值行在画面中的相对位置，便于人工复核
    pos = (int(h * BOTTOM_START) + int(rowd.argmax())) / h
    return peak, pos


def scan_episode(ep, per_shot=3):
    vid_dir = os.path.join(D, "assets", ep, "h3video")
    files = sorted(glob.glob(os.path.join(vid_dir, "*.mp4")))
    hits = []
    for f in files:
        frames = grab_frames(f, per_shot)
        if not frames:
            continue
        worst = None
        for g in frames:
            peak, pos = frame_score(g)
            if worst is None or peak > worst[0]:
                worst = (peak, pos)
        peak, pos = worst
        if peak >= ROW_THRESHOLD:
            hits.append((os.path.basename(f).replace(f"{ep}_", "").replace("_h3.mp4", ""),
                         round(peak, 1), round(pos, 2)))
    return files, hits


def main(argv):
    eps = [a for a in argv if a.startswith("E")]
    per = 3
    if "--frames" in argv:
        try:
            per = int(argv[argv.index("--frames") + 1])
        except Exception:
            pass
    if not eps:
        eps = [f"E{i:02d}" for i in range(1, 13)]

    total_hits = []
    for ep in eps:
        files, hits = scan_episode(ep, per)
        print(f"\n=== {ep}: 扫描 {len(files)} 镜，疑似 {len(hits)} 镜 ===")
        for sid, peak, pos in hits:
            print(f"  ⚠️ {ep}/{sid}  底部峰值梯度={peak}  行位置={pos:.2f}")
        total_hits += [(ep, h) for h in hits]
    print(f"\n合计疑似: {len(total_hits)} 镜")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
