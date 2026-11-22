#!/usr/bin/env python3
"""程序化生成古风/修仙氛围 BGM（纯 numpy，无版权问题）。

为什么自己做（2026-11-22 决策）：
  - Pixabay/爱给网等曲库：403 反爬或需注册，且商用授权需逐条核对
  - MiniMax Music 等 AI 音乐 API：需付费 key
  - 程序化合成：版权 100% 自有、时长/情绪/强度全可控、零外部依赖

设计：
  - 五声音阶（宫商角徵羽）—— 古风骨架
  - 三个声部：低音铺底（drone）+ 中音旋律（拨弦感）+ 高音点缀（泛音）
  - ADSR 包络 + 简易混响（多抽头延迟）
  - 情绪由参数控制：epic（战意）/ somber（压抑）/ mystic（神秘）

用法：
  python3 scripts/gen_bgm.py --mood mystic --duration 210 --out bgm_mystic.wav
  python3 scripts/gen_bgm.py --mood epic --duration 205 --seed 7 --out bgm_epic_E08.wav
"""
import argparse
import wave

import numpy as np

SR = 32000

# 五声音阶（以 D 为宫，避免 C 的"太正"感）：D E F# A B
PENTATONIC = [146.83, 164.81, 185.00, 220.00, 246.94]  # D3 起

MOODS = {
    # 神秘/秘境探索：低音重、旋律稀疏、长音符
    "mystic": dict(root_oct=0, note_rate=0.30, drone_gain=0.30,
                   melody_gain=0.20, bell_gain=0.10, brightness=0.5),
    # 战意/雷暴：节奏快一些、拨弦多、频率更高
    "epic": dict(root_oct=1, note_rate=0.62, drone_gain=0.26,
                 melody_gain=0.26, bell_gain=0.16, brightness=0.9),
    # 压抑/悲怆：极低音、慢、少
    "somber": dict(root_oct=-1, note_rate=0.22, drone_gain=0.34,
                   melody_gain=0.14, bell_gain=0.06, brightness=0.35),
}


def adsr(n, attack=0.01, decay=0.1, sustain=0.6, release=0.4):
    """返回长度 n 的 ADSR 包络。"""
    a = max(1, int(n * attack))
    d = max(1, int(n * decay))
    r = max(1, int(n * release))
    s = max(1, n - a - d - r)
    env = np.concatenate([
        np.linspace(0, 1, a),
        np.linspace(1, sustain, d),
        np.full(s, sustain),
        np.linspace(sustain, 0, r),
    ])
    if len(env) < n:
        env = np.pad(env, (0, n - len(env)))
    return env[:n]


def pluck(freq, dur, gain=1.0, bright=0.6):
    """拨弦音色：基频 + 少量泛音，指数衰减。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    # 泛音配比由 brightness 控制
    w = (np.sin(2 * np.pi * freq * t)
         + bright * 0.5 * np.sin(2 * np.pi * freq * 2 * t)
         + bright * 0.25 * np.sin(2 * np.pi * freq * 3 * t)
         + bright * 0.12 * np.sin(2 * np.pi * freq * 4 * t))
    w *= np.exp(-t * 3.2)          # 拨弦衰减
    w *= adsr(n, 0.004, 0.06, 0.5, 0.5)
    return w * gain


def bell(freq, dur, gain=1.0):
    """高音铃/泛音点缀：快速衰减的高频。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    w = (np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * freq * 2.7 * t))
    w *= np.exp(-t * 6.0)
    return w * gain


def drone(freq, dur, gain=1.0):
    """低频铺底：轻微颤音 + 缓慢起伏。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 0.13 * t)
    w = (np.sin(2 * np.pi * freq * vib * t)
         + 0.35 * np.sin(2 * np.pi * freq * 0.5 * t)
         + 0.18 * np.sin(2 * np.pi * freq * 1.5 * t))
    # 缓慢呼吸包络（避免死板）
    breathe = 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t)
    return w * breathe * gain


def reverb(x, decay=0.35, taps=(0.031, 0.047, 0.071, 0.103)):
    """多抽头延迟混响（轻量，够用）。"""
    out = x.copy()
    for i, d in enumerate(taps):
        n = int(SR * d)
        if n < len(x):
            g = decay ** (i + 1)
            out[n:] += x[:-n] * g
    return out


def gen(mood: str, duration: float, seed: int):
    cfg = MOODS[mood]
    rng = np.random.default_rng(seed)
    n_total = int(SR * duration)
    buf = np.zeros(n_total, dtype=np.float32)
    oct_shift = 2 ** cfg["root_oct"]

    # 1) 低音 drone 铺满全曲（2 个声部交错）
    base = PENTATONIC[0] * oct_shift * 0.5
    for f in (base, base * 1.5):
        d = drone(f, duration, cfg["drone_gain"] * 0.5)
        buf[: min(len(d), n_total)] += d[: min(len(d), n_total)]

    # 2) 旋律：按 note_rate 决定每拍是否出声
    beat = 0.9  # 约 66 BPM，古风常见慢速
    n_beats = int(duration / beat)
    for i in range(n_beats):
        if rng.random() > cfg["note_rate"]:
            continue
        idx = rng.integers(0, len(PENTATONIC))
        oct_mul = rng.choice([1, 1, 2])
        freq = PENTATONIC[idx] * oct_shift * oct_mul
        dur = beat * rng.uniform(1.2, 2.8)
        p = pluck(freq, dur, cfg["melody_gain"] * rng.uniform(0.6, 1.0),
                  bright=cfg["brightness"])
        start = int(i * beat * SR)
        end = min(start + len(p), n_total)
        if start < n_total:
            buf[start:end] += p[: end - start]

    # 3) 高音点缀：稀疏
    for i in range(n_beats):
        if rng.random() > 0.07:
            continue
        idx = rng.integers(0, len(PENTATONIC))
        freq = PENTATONIC[idx] * oct_shift * 4
        b = bell(freq, 2.5, cfg["bell_gain"] * rng.uniform(0.5, 1.0))
        start = int(i * beat * SR)
        end = min(start + len(b), n_total)
        if start < n_total:
            buf[start:end] += b[: end - start]

    # 4) 混响 + 归一化
    buf = reverb(buf)
    peak = np.abs(buf).max()
    if peak > 0:
        buf = buf / peak * 0.55
    # 首尾淡入淡出，避免拼接爆音
    fade = int(SR * 1.2)
    buf[:fade] *= np.linspace(0, 1, fade)
    buf[-fade:] *= np.linspace(1, 0, fade)
    return buf


def write_wav(path, mono):
    stereo = np.stack([mono, mono], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mood", default="mystic", choices=list(MOODS))
    ap.add_argument("--duration", type=float, default=210.0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    print(f"生成 BGM: mood={args.mood} {args.duration:.0f}s seed={args.seed}")
    buf = gen(args.mood, args.duration, args.seed)
    write_wav(args.out, buf)
    print(f"  ✅ {args.out}")


if __name__ == "__main__":
    main()
