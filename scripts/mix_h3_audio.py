#!/usr/bin/env python3
"""把 H3 原生音频混入成片（消除 93% 静音）。

背景见 SOP §28：h3stream 的 H3 是 video+audio 联合模型，但 decode_audio 默认关，
840 镜音频全被丢弃。scripts/rescue_audio.py 已从 checkpoint 抢救出各镜 wav。

本脚本做三件事：
  1. 按 alignment.plan 的镜头顺序，把各镜 rescued_audio.wav 精确拼成一条全程轨道
     （每镜 trim/pad 到 actual_sec，保证与画面严格对齐）
  2. 与已有 TTS 台词轨（{ep}_mixed.wav）混音：H3 当环境/音效底垫，TTS 当对白
  3. 输出可供 rebuild_episode 使用的混合音轨

用法：
  python3 scripts/mix_h3_audio.py E01                    # 生成 E01 混合音轨
  python3 scripts/mix_h3_audio.py E01 --h3-gain 0.30     # 调整 H3 音量（默认 0.25）
  python3 scripts/mix_h3_audio.py E01 --dry-run          # 只报告覆盖率不生成
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
RUNS = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/runs")
FFMPEG = "ffmpeg"
SR = 32000  # audio VAE 采样率


def probe_dur(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def find_audio(ep: str, shot: str):
    """按优先级找该镜的抢救音频。"""
    for pat in (f"p6_{ep}_{shot}", f"fix_{ep}_{shot}"):
        p = RUNS / pat / "rescued_audio.wav"
        if p.exists():
            return p
    # 模糊：fix_ 带后缀的
    for cand in RUNS.glob(f"*{ep}_{shot}*"):
        p = cand / "rescued_audio.wav"
        if p.exists():
            return p
    return None


def build_h3_track(ep: str, plan: list, work: Path, dry: bool = False):
    """按镜头顺序拼接 H3 音频，每镜精确到 actual_sec。"""
    seg_dir = work / "segs"
    seg_dir.mkdir(parents=True, exist_ok=True)
    segs, missing = [], []
    for i, p in enumerate(plan):
        shot = p["shot_id"]
        want = float(p.get("actual_sec") or 0)
        src = find_audio(ep, shot)
        out = seg_dir / f"{i:03d}_{shot}.wav"
        if src is None:
            missing.append(shot)
            if dry:
                continue
            # 静音填充，保持时长对齐
            subprocess.run(
                [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                 "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo",
                 "-t", f"{want:.3f}", "-c:a", "pcm_s16le", str(out)], check=True)
        else:
            if dry:
                segs.append(out)
                continue
            # 精确 trim/pad 到 want 秒，统一格式
            subprocess.run(
                [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                 "-i", str(src),
                 "-af", f"atrim=0:{want:.3f},apad=whole_dur={want:.3f},"
                        f"aformat=sample_rates={SR}:channel_layouts=stereo",
                 "-c:a", "pcm_s16le", str(out)], check=True)
        segs.append(out)

    if dry:
        return None, missing, len(segs)

    list_file = work / "h3_concat.txt"
    with open(list_file, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    track = work / f"{ep}_h3track.wav"
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-c:a", "pcm_s16le", str(track)], check=True)
    return track, missing, len(segs)


def mix(ep: str, h3_track: Path, tts: Path, out: Path, h3_gain: float,
        target_lufs: float = -16.0):
    """H3 当底垫 + TTS 当对白，最后做 EBU R128 响度归一化。

    为什么必须归一化（2026-11-22 实测）：
      amix normalize=0 混出来是 -21 LUFS / LRA 25.6 LU，
      而短视频平台（抖音/YouTube）参考区间是 -14~-16 LUFS，
      且 LRA 25 意味着音量忽大忽小，听感很差。
      loudnorm 一步同时解决响度与动态范围。
    """
    ln = f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"
    if not tts.exists():
        print(f"  ⚠️ 无 TTS 轨 {tts.name}，只输出 H3 轨")
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
             "-i", str(h3_track), "-af", f"volume={h3_gain},{ln}",
             "-c:a", "pcm_s16le", str(out)], check=True)
        return
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(h3_track), "-i", str(tts),
         "-filter_complex",
         f"[0:a]volume={h3_gain}[h3];"
         f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo[tts];"
         f"[h3][tts]amix=inputs=2:duration=longest:normalize=0[mix];"
         f"[mix]{ln}[a]",
         "-map", "[a]", "-c:a", "pcm_s16le", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--h3-gain", type=float, default=0.35, help="H3 底垫音量（默认 0.35）")
    ap.add_argument("--lufs", type=float, default=-16.0, help="目标响度 LUFS（默认 -16）")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    ep = args.ep

    align_path = D / "runs" / ep / "alignment.json"
    if not align_path.exists():
        print(f"❌ 无 {align_path}")
        return 1
    align = json.loads(align_path.read_text(encoding="utf-8"))
    plan = align["plan"]
    total = float(align["total_seconds"])
    print(f"  {ep}: {len(plan)} 镜 / {total:.2f}s")

    work = D / "runs" / ep / "audio_mix"
    work.mkdir(parents=True, exist_ok=True)

    track, missing, n = build_h3_track(ep, plan, work, dry=args.dry_run)
    cov = len(plan) - len(missing)
    print(f"  H3 音频覆盖: {cov}/{len(plan)} 镜 ({cov*100/len(plan):.1f}%)")
    if missing:
        print(f"  缺失（用静音填充）: {missing[:10]}{' ...' if len(missing) > 10 else ''}")
    if args.dry_run:
        return 0

    print(f"  H3 轨: {track.name} ({probe_dur(track):.2f}s，目标 {total:.2f}s)")
    tts = D / "runs" / ep / "audio_new" / f"{ep}_mixed.wav"
    out = work / f"{ep}_mixed_v2.wav"
    mix(ep, track, tts, out, args.h3_gain, target_lufs=args.lufs)
    print(f"  ✅ 混合音轨: {out} ({probe_dur(out):.2f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
