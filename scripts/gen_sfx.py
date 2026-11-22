#!/usr/bin/env python3
"""程序化生成动态音效（雷劈/剑击/锁链/碎裂/兽吼/脚步）。

为什么自己做：音效库需授权、H3 原生音频只是宽频噪声纹理（SOP §28.4），
程序化合成能精确控制瞬态形状与时长，版权自有。

设计要点（与 BGM 的区别）：
  - 音效是「瞬态」的：起音快、衰减快、能量集中
  - 雷要低频轰鸣 + 高频炸裂两层
  - 剑要金属高频 + 破空噪声
  - 各音效按需可叠加/延时

用法：
  python3 scripts/gen_sfx.py --list
  python3 scripts/gen_sfx.py thunder --out /tmp/thunder.wav
  python3 scripts/gen_sfx.py all --out-dir state/projects/xianxia-12/assets/sfx
"""
import argparse
import wave
from pathlib import Path

import numpy as np

SR = 32000


def env_exp(n, tau=0.15, attack=0.002):
    """指数衰减包络（瞬态）。"""
    t = np.arange(n) / SR
    e = np.exp(-t / tau)
    a = max(1, int(SR * attack))
    e[:a] *= np.linspace(0, 1, a)
    return e


def noise(n, seed=0):
    return np.random.default_rng(seed).normal(0, 1, n)


def lowpass(x, cutoff_ratio=0.08):
    """单极点低通（简单粗糙但够用）。"""
    a = cutoff_ratio
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def highpass(x, cutoff_ratio=0.02):
    return x - lowpass(x, cutoff_ratio)


def thunder(dur=2.6, seed=11):
    """雷劈：低频轰鸣 + 高频炸裂 + 长尾滚雷。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    # 炸裂（前 0.15s）：宽带噪声
    crack = noise(n, seed) * np.exp(-t / 0.045) * 0.9
    # 低频轰鸣：60-120Hz 调制
    rumble = (np.sin(2 * np.pi * 55 * t + 0.6 * np.sin(2 * np.pi * 3 * t))
              * np.exp(-t / 0.55)) * 0.75
    # 长尾滚雷：滤波噪声
    tail = lowpass(noise(n, seed + 1), 0.05) * np.exp(-t / 0.9) * 2.2
    # 高频噼啪
    sizzle = highpass(noise(n, seed + 2), 0.3) * np.exp(-t / 0.25) * 0.25
    out = crack + rumble + tail + sizzle
    return out / (np.abs(out).max() + 1e-9) * 0.95


def sword_draw(dur=0.55, seed=21):
    """剑出鞘：金属摩擦 + 破空高频。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    # 摩擦：中频带噪
    scrape = highpass(noise(n, seed), 0.12) * np.exp(-t / 0.18) * 0.5
    # 金属共鸣：400/900/1600Hz
    metal = sum(np.sin(2 * np.pi * f * t) * g
                for f, g in ((420, 0.5), (950, 0.3), (1680, 0.18)))
    metal *= np.exp(-t / 0.12) * 0.7
    # 出鞘尾音
    out = scrape + metal
    return out / (np.abs(out).max() + 1e-9) * 0.85


def sword_hit(dur=0.8, seed=31):
    """剑击：金属撞击 + 高频余响。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    impact = noise(n, seed) * np.exp(-t / 0.012) * 1.0
    ring = sum(np.sin(2 * np.pi * f * t) * g
               for f, g in ((780, 0.42), (1450, 0.28), (2400, 0.16), (3600, 0.08)))
    ring *= np.exp(-t / 0.22)
    out = impact + ring
    return out / (np.abs(out).max() + 1e-9) * 0.9


def chain(dur=0.9, seed=41):
    """锁链：多次短促金属碰撞。"""
    n = int(SR * dur)
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    for _ in range(7):
        start = rng.uniform(0, dur * 0.75)
        i0 = int(start * SR)
        seg_n = int(SR * rng.uniform(0.05, 0.13))
        tt = np.arange(seg_n) / SR
        f = rng.uniform(1100, 2600)
        seg = (np.sin(2 * np.pi * f * tt) * 0.6
               + noise(seg_n, seed + i0) * 0.4)
        seg *= np.exp(-tt / 0.035) * rng.uniform(0.4, 0.9)
        end = min(i0 + seg_n, n)
        out[i0:end] += seg[: end - i0]
    return out / (np.abs(out).max() + 1e-9) * 0.8


def shatter(dur=1.0, seed=51):
    """碎裂：多个高频瞬态 + 尾音。"""
    n = int(SR * dur)
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    for k in range(14):
        start = rng.uniform(0, dur * 0.45)
        i0 = int(start * SR)
        seg_n = int(SR * rng.uniform(0.03, 0.1))
        tt = np.arange(seg_n) / SR
        seg = highpass(noise(seg_n, seed + k), 0.25) * np.exp(-tt / 0.025)
        end = min(i0 + seg_n, n)
        out[i0:end] += seg[: end - i0] * rng.uniform(0.5, 1.0)
    # 低频爆
    t = np.arange(n) / SR
    out += np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.09) * 0.45
    return out / (np.abs(out).max() + 1e-9) * 0.9


def beast_roar(dur=1.6, seed=61):
    """妖兽吼：低频调制噪声 + 颤音。"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    base = lowpass(noise(n, seed), 0.03) * 3.0
    growl = np.sin(2 * np.pi * (70 + 18 * np.sin(2 * np.pi * 5.5 * t)) * t)
    out = base * 0.7 + growl * 0.55
    out *= np.minimum(1, t / 0.12) * np.exp(-np.maximum(0, t - 0.5) / 0.9)
    return out / (np.abs(out).max() + 1e-9) * 0.85


def footstep(dur=0.32, seed=71):
    """脚步：中低频冲击 + 碎石摩擦。

    初版用 85Hz 正弦，实测 LUFS -70（能量几乎为 0，被高通链吃掉）。
    改为 110Hz 主体 + 320Hz 木质共鸣 + 宽带碎石成分，才听得到。
    """
    n = int(SR * dur)
    t = np.arange(n) / SR
    thud = (np.sin(2 * np.pi * 110 * t) * 0.6
            + np.sin(2 * np.pi * 320 * t) * 0.35)
    thud *= np.exp(-t / 0.05)
    grit = noise(n, seed) * np.exp(-t / 0.018) * 0.55
    body = lowpass(noise(n, seed + 3), 0.22) * np.exp(-t / 0.045) * 1.4
    out = thud + grit + body
    return out / (np.abs(out).max() + 1e-9) * 0.85


SFX = {
    "thunder": thunder,
    "sword_draw": sword_draw,
    "sword_hit": sword_hit,
    "chain": chain,
    "shatter": shatter,
    "beast_roar": beast_roar,
    "footstep": footstep,
}


def write_wav(path, mono):
    stereo = np.stack([mono, mono], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out")
    ap.add_argument("--out-dir")
    args = ap.parse_args()

    if args.name == "--list" or args.name == "list":
        for k in SFX:
            print(f"  {k}")
        return 0

    if args.name == "all":
        out_dir = Path(args.out_dir or "/tmp/sfx")
        for name, fn in SFX.items():
            buf = fn(seed=args.seed)
            p = out_dir / f"{name}.wav"
            write_wav(p, buf)
            print(f"  ✅ {p}  {len(buf)/SR:.2f}s")
        return 0

    if args.name not in SFX:
        print(f"未知音效 {args.name}，可用: {', '.join(SFX)}")
        return 1
    buf = SFX[args.name](seed=args.seed)
    p = Path(args.out or f"/tmp/{args.name}.wav")
    write_wav(p, buf)
    print(f"  ✅ {p}  {len(buf)/SR:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
