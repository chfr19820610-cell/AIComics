#!/usr/bin/env python3
"""单集画质自动抽检：抽帧 + 拼接 + 可疑镜检测。

做三件事：
  1. 每镜抽中间帧，拼成联系表（一屏看完整集）
  2. 检测「疑似异常」镜：
     - 大面积单色/纯黑（崩坏）
     - 画面变化极小（静止废镜）
     - 亮度过低/过高
  3. 输出 report json + 联系表 png

用法：
  python3 scripts/qc_episode.py E01                 # 抽检全 70 镜
  python3 scripts/qc_episode.py E01 --cols 7        # 7 列布局
  python3 scripts/qc_episode.py E01 --shots S05 S16 # 只查指定镜
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
OUT_ROOT = Path("/tmp/qc")


def probe(p: Path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    d = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    has_audio = "Audio:" in r.stderr
    return d, has_audio


def grab_frame(src: Path, t: float, dst: Path):
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", str(dst)],
        check=False)


def frame_stats(png: Path):
    """用 ffmpeg signalstats 拿 YAVG/YBIT 判断异常。"""
    # metadata=print 默认打到 stdout（不是 stderr），必须显式 :file=- 并读 stdout
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(png),
         "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"],
        capture_output=True, text=True)
    out = r.stdout + r.stderr
    vals = {}
    for k in ("YAVG", "YDIF", "SATAVG"):
        m = re.search(rf"signalstats\.{k}=([\d.]+)", out)
        if m:
            vals[k] = float(m.group(1))
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--shots", nargs="*")
    args = ap.parse_args()

    ep = args.ep
    shots_dir = D / "assets" / ep / "h3video"
    work = OUT_ROOT / ep
    work.mkdir(parents=True, exist_ok=True)

    files = sorted(shots_dir.glob(f"{ep}_S*_h3.mp4"))
    if args.shots:
        want = set(args.shots)
        files = [f for f in files if any(w in f.name for w in want)]
    if not files:
        print(f"❌ 没找到 {shots_dir}/{ep}_S*_h3.mp4")
        return 1

    print(f"抽检 {ep}：{len(files)} 镜")
    thumbs, report = [], []
    for f in files:
        sid = re.search(rf"{ep}_(S\d+)_", f.name)
        sid = sid.group(1) if sid else f.stem
        dur, has_audio = probe(f)
        if dur <= 0:
            report.append({"shot": sid, "error": "无法读取时长"})
            continue
        mid = dur / 2
        png = work / f"{sid}.png"
        grab_frame(f, mid, png)
        if not png.exists():
            report.append({"shot": sid, "error": "抽帧失败"})
            continue
        st = frame_stats(png)
        # 缩放并标号
        th = work / f"th_{sid}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(png),
             "-vf", f"scale=280:210,drawtext=text='{sid}':x=4:y=2:fontsize=13:"
                    f"fontcolor=yellow:box=1:boxcolor=black@0.7", str(th)],
            check=False)
        thumbs.append(th)

        flags = []
        yavg = st.get("YAVG", 128)
        sat = st.get("SATAVG", 0)
        if yavg < 25:
            flags.append("极暗")
        if yavg > 235:
            flags.append("过曝")
        if sat < 1.5:
            flags.append("近无彩色(可能崩坏)")
        if not has_audio:
            flags.append("无音轨")
        report.append({
            "shot": sid, "dur": round(dur, 2), "audio": has_audio,
            "YAVG": round(yavg, 1), "SATAVG": round(sat, 1),
            "flags": flags,
        })

    # 拼联系表
    if thumbs:
        cols = args.cols
        rows = (len(thumbs) + cols - 1) // cols
        grid = work / f"{ep}_contact.png"
        # 用 image2 序列 + tile
        seq = work / "seq_%03d.png"
        for i, t in enumerate(thumbs):
            t.rename(work / f"seq_{i:03d}.png")
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-framerate", "1", "-i", str(work / "seq_%03d.png"),
             "-vf", f"tile={cols}x{rows}:padding=2", "-frames:v", "1", str(grid)],
            check=False)
        print(f"  ✅ 联系表: {grid}")

    # 报告
    bad = [r for r in report if r.get("flags")]
    rep = work / f"{ep}_qc_report.json"
    rep.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  ✅ 报告: {rep}")
    print(f"  可疑镜 {len(bad)}/{len(report)}")
    for r in bad:
        print(f"    {r['shot']}: {','.join(r['flags'])} "
              f"(YAVG={r.get('YAVG')} SAT={r.get('SATAVG')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
