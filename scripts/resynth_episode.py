#!/usr/bin/env python3
"""用新音轨重新合成成片（保留原版做对比）。

输入：
  assets/{ep}/h3video/{ep}_S*_h3.mp4   —— 70 个镜头
  runs/{ep}/cut/{ep}_r2.srt            —— 字幕
  runs/{ep}/audio_mix/{ep}_final_audio.wav —— 四层混音轨（mix_all_audio 产出）

输出：
  runs/{ep}/cut/final_audio_v2.mp4     —— 新版成片（不覆盖原 final_r2.mp4）

用法：
  python3 scripts/resynth_episode.py E01
  python3 scripts/resynth_episode.py --all
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
FFMPEG = "ffmpeg"
STYLE = ("FontSize=14,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,"
         "BorderStyle=1,Outline=2,Alignment=2,MarginV=20")


def probe_dur(p: Path) -> float:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(p)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def synth(ep: str):
    shots = D / "assets" / ep / "h3video"
    cut = D / "runs" / ep / "cut"
    audio = D / "runs" / ep / "audio_mix" / f"{ep}_final_audio.wav"
    srt = cut / f"{ep}_r2.srt"

    if not audio.exists():
        print(f"  ❌ 缺混音轨 {audio.name}（先跑 mix_all_audio.py {ep}）")
        return False

    # 按 alignment 顺序拼视频；alignment 缺失时按文件名排序
    align_path = D / "runs" / ep / "alignment.json"
    if align_path.exists():
        plan = json.loads(align_path.read_text(encoding="utf-8"))["plan"]
        order = [p["shot_id"] for p in plan]
    else:
        order = sorted(p.stem.replace(f"{ep}_", "").replace("_h3", "")
                       for p in shots.glob(f"{ep}_S*_h3.mp4"))

    lst = cut / f"_{ep}_concat_audio.txt"
    lines, missing = [], []
    for sid in order:
        v = shots / f"{ep}_{sid}_h3.mp4"
        if v.exists():
            lines.append(f"file '{v}'")
        else:
            missing.append(sid)
    if missing:
        print(f"  ⚠️ 缺 {len(missing)} 镜: {missing[:5]}")
    lst.write_text("\n".join(lines) + "\n", encoding="utf-8")

    total = probe_dur(D / "assets" / ep / f"{ep}_H3_REAL.mp4")
    out = cut / "final_audio_v2.mp4"

    vf = None
    if srt.exists():
        esc = str(srt).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vf = f"subtitles='{esc}':force_style='{STYLE}'"

    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
           "-f", "concat", "-safe", "0", "-i", str(lst),
           "-i", str(audio)]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", f"{total:.3f}", str(out)]
    subprocess.run(cmd, check=True)
    print(f"  ✅ {out.name} ({probe_dur(out):.2f}s, {out.stat().st_size/1048576:.1f}MB)")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep", nargs="?")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    eps = [f"E{i:02d}" for i in range(1, 13)] if args.all else [args.ep]
    if eps == [None]:
        print("需要 ep 或 --all")
        return 1
    ok = 0
    for ep in eps:
        print(f"\n=== {ep} ===", flush=True)
        if synth(ep):
            ok += 1
    print(f"\n完成 {ok}/{len(eps)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
