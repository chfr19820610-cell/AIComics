#!/usr/bin/env python3
"""四层音频混音：BGM + H3 原生音频 + TTS 台词 + 旁白。

层结构（SOP §28）：
  1. BGM        咬合情绪，垫在最底，音量 0.10-0.14
  2. H3 audio   环境音/音效纹理（模型原生），音量 0.30-0.40
  3. TTS 台词   角色对白，音量 1.0（主体）
  4. 旁白 TTS   叙事层，音量 0.45-0.55，按 alignment 时间点 adelay 插入

最后统一 loudnorm 到 -16 LUFS / TP -1.5 / LRA 11（短视频平台参考区间）。

前置：
  scripts/batch_rescue_audio.py  → 各 run/rescued_audio.wav
  scripts/gen_bgm.py             → assets/bgm/{ep}_bgm.wav
  scripts/gen_narration.py       → runs/{ep}/narration/narr_*.wav
  （TTS 台词轨由 rebuild_episode 的 batch_piper 产出 runs/{ep}/audio_new/{ep}_mixed.wav）

用法：
  python3 scripts/mix_all_audio.py E01
  python3 scripts/mix_all_audio.py E01 --no-bgm --no-narration
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
RUNS_H3 = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/runs")
FFMPEG = "ffmpeg"
SR = 32000


def probe_dur(p: Path) -> float:
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(p)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def find_h3_audio(ep: str, shot: str):
    """返回 (路径, 是否 mp4)。

    优先用新版 v2 生成的镜头（自带原生音频，`--audio` 解码过）；
    没有才回落到旧版从 checkpoint 抢救出来的 rescued_audio.wav。
    """
    mp4 = D / "assets" / ep / "h3video" / f"{ep}_{shot}_h3.mp4"
    if mp4.exists():
        return mp4, True
    # 🔴 v2 模式下绝不回退到旧版 rescued_audio.wav：
    # h3video/ 目录里有新版 mp4 说明这集已用 v2 prompt 重制，
    # 回退会把旧音频（旧画面/旧内容）配到新画面上，音画完全对不上。
    # 缺失的镜交给调用方填静音。
    h3dir = D / "assets" / ep / "h3video"
    if h3dir.exists() and any(h3dir.glob(f"{ep}_S*_h3.mp4")):
        return None, False
    for pat in (f"p6_{ep}_{shot}", f"fix_{ep}_{shot}"):
        p = RUNS_H3 / pat / "rescued_audio.wav"
        if p.exists():
            return p, False
    for cand in RUNS_H3.glob(f"*{ep}_{shot}*"):
        p = cand / "rescued_audio.wav"
        if p.exists():
            return p, False
    return None, False


def measure_loudness(p: Path):
    """用 loudnorm 的 first pass 测 I/TP/LRA/thresh。"""
    r = subprocess.run(
        [FFMPEG, "-hide_banner", "-i", str(p),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        return {"I": d["input_i"], "TP": d["input_tp"],
                "LRA": d["input_lra"], "thresh": d["input_thresh"]}
    except Exception:
        return None


def build_h3_track(ep: str, plan: list, work: Path):
    seg_dir = work / "h3segs"
    seg_dir.mkdir(parents=True, exist_ok=True)
    segs, missing = [], []
    for i, p in enumerate(plan):
        shot = p["shot_id"]
        want = float(p.get("actual_sec") or 0)
        src, is_mp4 = find_h3_audio(ep, shot)
        out = seg_dir / f"{i:03d}.wav"
        if src is None:
            missing.append(shot)
            subprocess.run(
                [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                 "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo",
                 "-t", f"{want:.3f}", "-c:a", "pcm_s16le", str(out)], check=True)
        else:
            # mp4 源需要 -vn 丢掉视频流，只取音频
            vin = ["-vn"] if is_mp4 else []
            subprocess.run(
                [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + vin +
                ["-i", str(src),
                 "-af", f"atrim=0:{want:.3f},apad=whole_dur={want:.3f},"
                        f"aformat=sample_rates={SR}:channel_layouts=stereo",
                 "-c:a", "pcm_s16le", str(out)], check=True)
        segs.append(out)
    lst = work / "h3_concat.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    track = work / f"{ep}_h3track.wav"
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:a", "pcm_s16le", str(track)], check=True)
    return track, missing


def build_narration_track(ep: str, work: Path):
    """把所有旁白片段按 start 时间放到一条静音轨上。"""
    man_path = D / "runs" / ep / "narration" / f"{ep}_narration.json"
    if not man_path.exists():
        return None
    man = json.loads(man_path.read_text(encoding="utf-8"))
    tracks = man.get("tracks", [])
    if not tracks:
        return None

    # 以成片实际时长为准（alignment 可能被覆盖而偏长）
    ep_mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    total = probe_dur(ep_mp4) if ep_mp4.exists() else float(json.loads(
        (D / "runs" / ep / "alignment.json").read_text())["total_seconds"])

    inputs, filters, labels = [], [], []
    for i, t in enumerate(tracks):
        wav = Path(t["wav"])
        if not wav.exists():
            continue
        inputs += ["-i", str(wav)]
        delay = int(float(t["start"]) * 1000)
        filters.append(f"[{len(inputs)//2 - 1}:a]adelay={delay}|{delay},"
                       f"aformat=sample_rates={SR}:channel_layouts=stereo[n{i}]")
        labels.append(f"[n{i}]")
    if not labels:
        return None
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:"
                   f"duration=longest:normalize=0[narr]")
    filters.append(f"[narr]apad=whole_dur={total:.3f}[narrpad]")
    out = work / f"{ep}_narrtrack.wav"
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + inputs + \
          ["-filter_complex", ";".join(filters), "-map", "[narrpad]",
           "-c:a", "pcm_s16le", str(out)]
    subprocess.run(cmd, check=True)
    return out


def build_sfx_track(ep: str, work: Path):
    """把音效事件按 start 铺到一条静音轨上（第五层）。"""
    ev_path = D / "runs" / ep / "audio_mix" / f"{ep}_sfx_events.json"
    if not ev_path.exists():
        # 常被忘记的前置步骤：先跑 match_sfx.py 才有事件表。
        # finish_ep_v2.sh 里已包含该步骤，手动调本函数时要自己先跑。
        print(f"  ⚠️ 缺 {ev_path.name}（音效层将为空）"
              f" → 先跑: python3 scripts/match_sfx.py {ep}")
        return None
    events = json.loads(ev_path.read_text(encoding="utf-8"))
    if not events:
        return None
    ep_mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    total = probe_dur(ep_mp4) if ep_mp4.exists() else 200.0

    ins, flt, labels = [], [], []
    for i, e in enumerate(events):
        wav = D / "assets" / "sfx" / f"{e['sfx']}.wav"
        if not wav.exists():
            continue
        ins += ["-i", str(wav)]
        delay = int(float(e["start"]) * 1000)
        g = float(e.get("gain", 0.3))
        flt.append(f"[{len(ins)//2 - 1}:a]adelay={delay}|{delay},volume={g},"
                   f"aformat=sample_rates={SR}:channel_layouts=stereo[s{i}]")
        labels.append(f"[s{i}]")
    if not labels:
        return None
    flt.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[sx]")
    flt.append(f"[sx]apad=whole_dur={total:.3f}[sfxpad]")
    out = work / f"{ep}_sfxtrack.wav"
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + ins +
                   ["-filter_complex", ";".join(flt), "-map", "[sfxpad]",
                    "-c:a", "pcm_s16le", str(out)], check=True)
    return out


def mix_all(ep: str, h3_gain=0.30, bgm_gain=0.22, narr_gain=0.50,
            target_lufs=-16.0, use_bgm=True, use_narr=True, use_sfx=True):
    work = D / "runs" / ep / "audio_mix"
    work.mkdir(parents=True, exist_ok=True)

    align = json.loads((D / "runs" / ep / "alignment.json").read_text(encoding="utf-8"))
    plan = align["plan"]
    # 以成片实际时长为准：alignment 可能被后续 batch 重跑覆盖（实测 E01 报 206.54s
    # 而成片是 203.71s），用错会把音轨拉长导致音画不同步。
    ep_mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    total = probe_dur(ep_mp4) if ep_mp4.exists() else float(align["total_seconds"])
    if abs(total - float(align["total_seconds"])) > 0.5:
        print(f"  ⚠️ alignment 报 {align['total_seconds']:.2f}s ≠ 成片 {total:.2f}s（以成片为准）")

    h3_track, missing = build_h3_track(ep, plan, work)
    cov = len(plan) - len(missing)
    print(f"  H3 覆盖 {cov}/{len(plan)} 镜", flush=True)

    tts = D / "runs" / ep / "audio_new" / f"{ep}_mixed.wav"
    bgm = D / "assets" / "bgm" / f"{ep}_bgm.wav"
    narr = build_narration_track(ep, work) if use_narr else None
    sfx = build_sfx_track(ep, work) if use_sfx else None

    ins, flt, labels = [], [], []
    idx = 0

    def add(path):
        nonlocal idx
        ins.extend(["-i", str(path)])
        idx += 1
        return idx - 1

    if use_bgm and bgm.exists():
        i = add(bgm)
        flt.append(f"[{i}:a]volume={bgm_gain},aformat=sample_rates={SR}:channel_layouts=stereo[b]")
        labels.append("[b]")
    i = add(h3_track)
    flt.append(f"[{i}:a]volume={h3_gain}[h]")
    labels.append("[h]")
    if tts.exists():
        i = add(tts)
        flt.append(f"[{i}:a]volume=1.0,aformat=sample_rates={SR}:channel_layouts=stereo[t]")
        labels.append("[t]")
    if narr and narr.exists():
        i = add(narr)
        flt.append(f"[{i}:a]volume={narr_gain}[n]")
        labels.append("[n]")
    if sfx and sfx.exists():
        i = add(sfx)
        flt.append(f"[{i}:a]volume=1.0[s]")
        labels.append("[s]")

    flt.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[a]")

    pre = work / f"{ep}_premix.wav"
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"] + ins + \
          ["-filter_complex", ";".join(flt), "-map", "[a]",
           "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(pre)]
    subprocess.run(cmd, check=True)

    # 2) 两遍 loudnorm：单遍 dynamic 模式在动态范围大时达不到目标（实测欠 3-4 LU）
    stats = measure_loudness(pre)
    out = work / f"{ep}_final_audio.wav"
    # 关键：premix 峰值 -2.16dB 而平均 -19.97dB（LRA 22.7），直接提响度会顶穿峰值。
    # 先做温和压缩把峰值收下来（thratio 3:1，attack 5ms/release 150ms 不产生"抽气"感），
    # 再 loudnorm 才能同时达到 -16 LUFS 与 TP -1.5。
    comp = ("acompressor=threshold=-22dB:ratio=5:attack=4:release=180:makeup=2,alimiter=limit=0.85:level=false")
    if stats:
        ln = (f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"
              f":measured_I={stats['I']}:measured_TP={stats['TP']}"
              f":measured_LRA={stats['LRA']}:measured_thresh={stats['thresh']}"
              f":linear=true:print_format=summary")
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pre),
             "-af", f"{comp},{ln}", "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(out)], check=True)
    else:
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(pre),
             "-af", f"{comp},loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
             "-t", f"{total:.3f}", "-c:a", "pcm_s16le", str(out)], check=True)
    print(f"  ✅ {out.name} ({probe_dur(out):.2f}s)")
    return out, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--h3-gain", type=float, default=0.30)
    ap.add_argument("--bgm-gain", type=float, default=0.22)
    ap.add_argument("--narr-gain", type=float, default=0.50)
    ap.add_argument("--lufs", type=float, default=-16.0)
    ap.add_argument("--no-bgm", action="store_true")
    ap.add_argument("--no-narration", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    args = ap.parse_args()
    mix_all(args.ep, args.h3_gain, args.bgm_gain, args.narr_gain,
            args.lufs, not args.no_bgm, not args.no_narration, not args.no_sfx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
