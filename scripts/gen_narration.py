#!/usr/bin/env python3
"""生成全季旁白 TTS（每集 2-4 句，只在「画面无法自证」处出现）。

设计原则（SOP §28.8）：
  - 旁白不是用来填静音的（那是音效/环境音的活），是用来补叙事的
  - 只用三种：时间跳跃、内心独白、世界观设定
  - 每集 2-4 句；不复述台词；不说教
  - 混音时压到 -18~-22dB，退到叙事层

文案结构：{ep: [(start_sec, text), ...]}
  start 选在台词空档，避免与角色对白打架。

用法：
  python3 scripts/gen_narration.py --episode E01
  python3 scripts/gen_narration.py --all
"""
import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path

D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
BASE = Path("/Users/eric/Desktop/hermes/AlComics")
MODEL = BASE / "local_providers" / "piper" / "models" / "zh_CN-chaowen-medium.onnx"
PIPER_PY = BASE / "local_providers" / "piper" / "python"
SR = 32000

# 旁白文案（时间点按各集 alignment 的台词空档挑选）
NARRATION = {
    "E01": [
        (2.0, "青阳宗外门，杂役林昭。三年了，没人记得他为什么在这里。"),
        (108.0, "他们不知道，他胸口那道锁，每裂一寸，就少活十年。"),
        (196.0, "那晚，第三道裂纹，亮了。"),
    ],
    "E02": [
        (1.5, "那一声，不是雷。是锁在叫。"),
        (156.0, "老墨没说的是——解开第九道锁的人不会死。"),
        (197.0, "他们会变成别的东西。"),
    ],
    "E03": [
        (2.0, "妖兽坑深处，规矩只有一条——活着出来的，才算人。"),
        (150.0, "林昭第一次还手，用的是从来没人教过他的东西。"),
        (192.0, "那天，坑底的血，不全是他的。"),
    ],
    "E04": [
        (2.0, "测灵石立宗三百年，从没裂过。"),
        (120.0, "严崇记得很清楚：上一次裂，宗门死了七位长老。"),
        (198.0, "而这一次，石头是从里面碎的。"),
    ],
    "E05": [
        (2.0, "九道锁，只剩三道。"),
        (95.0, "老墨说，那不是锁你的，是锁天的。"),
        (190.0, "林昭那时还不懂，天为什么要被锁住。"),
    ],
    "E06": [
        (2.0, "他们想解他的封印。"),
        (130.0, "天雷落下来的时候，整个青阳宗都在发抖。"),
        (196.0, "只有他一个人，站着没动。"),
    ],
    "E07": [
        (2.0, "昨天叫他废物，今天叫他灾星。"),
        (140.0, "全宗的追杀令，只写了一个名字。"),
        (195.0, "林昭看着那张纸，笑了一下。"),
    ],
    "E08": [
        (2.0, "别人渡劫求活命。"),
        (128.0, "他拿天雷，当饭吃。"),
        (193.0, "第一柄以雷炼成的剑，出鞘时没有声音。"),
    ],
    "E09": [
        (2.0, "他回宗那天，没人敢抬头。"),
        (135.0, "曾经踩过他手的赵乾，跪在最前面。"),
        (196.0, "林昭没有看他。"),
    ],
    "E10": [
        (2.0, "天梯尽头，没有仙门。"),
        (125.0, "只有骨头——和他一样，被锁着爬上来的人的骨头。"),
        (195.0, "他数了数，一共八万四千具。"),
    ],
    "E11": [
        (2.0, "最后一道锁断的时候，仙界所有钟同时响了。"),
        (130.0, "天道亲自来了。"),
        (196.0, "它问：你为什么要放我出来。"),
    ],
    "E12": [
        (2.0, "他封住了自己。"),
        (128.0, "才看清那扇门，从来不是关着天道。"),
        (194.0, "是天道一直在敲门。"),
    ],
}

VOICE_PREFIX = "旁白"


def load_piper():
    sys.path.insert(0, str(PIPER_PY))
    from piper import PiperVoice
    return PiperVoice


def synth_sentences(voice, items, out_dir: Path):
    """逐句合成，返回 [(start, wav_path)]。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for i, (start, text) in enumerate(items):
        wav_path = out_dir / f"narr_{i:02d}.wav"
        with wave.open(str(wav_path), "wb") as wf:
            voice.synthesize_wav(text, wf)
        import re
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav_path)],
                           capture_output=True, text=True)
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
        results.append((start, wav_path, dur, text))
        print(f"    [{start:.0f}s] {text[:30]}... ({dur:.1f}s)")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    eps = list(NARRATION) if args.all else [args.episode]
    if not eps or eps == [None]:
        print("需要 --episode E01 或 --all")
        return 1

    print(f"加载 piper（较慢，约 3 分钟）...", flush=True)
    PiperVoice = load_piper()
    voice = PiperVoice.load(str(MODEL))
    print("  ✅ 加载完成", flush=True)

    for ep in eps:
        if ep not in NARRATION:
            print(f"  ⚠️ 无 {ep} 旁白文案")
            continue
        print(f"\n{ep}: {len(NARRATION[ep])} 句旁白", flush=True)
        out_dir = D / "runs" / ep / "narration"
        items = synth_sentences(voice, NARRATION[ep], out_dir)
        manifest = {
            "episode_code": ep,
            "voice": "zh_CN-chaowen-medium",
            "tracks": [
                {"index": i, "start": s, "wav": str(p), "duration": d, "text": t}
                for i, (s, p, d, t) in enumerate(items)
            ],
        }
        (out_dir / f"{ep}_narration.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  ✅ {out_dir}/{ep}_narration.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
