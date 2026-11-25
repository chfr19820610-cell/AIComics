#!/usr/bin/env python3
"""交付前强制门禁（Preflight）：把所有"我该记得"的检查变成机器强制。

背景（2026-11-25 事故）：
我交付 E01 时报"9 项全过、动漫率 100%"，实际 27/70 镜运动崩坏。
教训不是"下次记得检查"，而是**纪律必须固化成脚本**，
否则同一类错误会以不同形式复发。

本脚本串联 5 道门禁，任一不过就拒绝交付：
  G1 参数合规   —— 生成参数是否对齐 h3stream 官方值
  G2 运动质量   —— 帧间差异（FROZEN/STALLED/JUMPY/BLANK）
  G3 客观验收   —— accept_one 全部检查项
  G4 人工目检清单 —— 生成必须亲眼看的具体帧条带命令（不能自动判，只能人看）
  G5 交付证据   —— 打印所有量化指标，供人复核

用法：
  python3 scripts/preflight_delivery.py E01
  python3 scripts/preflight_delivery.py E01 --ack-manual   # 我已目检过
退出码：0 可交付 / 2 不可交付
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"
PY = BASE / ".venv" / "bin" / "python"


def run(args, timeout=600):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def g1_params(ep):
    """G1: 成片分辨率 + 单镜源参数"""
    print("  ── G1 参数合规 ──")
    vdir = D / "assets" / ep / "h3video"
    files = sorted(vdir.glob(f"{ep}_S*_h3.mp4"))
    if not files:
        print("    ⚠️ 无单镜文件，跳过源参数检查")
        return True
    rc, out = run(["ffmpeg", "-hide_banner", "-i", str(files[0])])
    res = None
    for line in out.splitlines():
        if "Video:" in line:
            for tok in line.split():
                if "x" in tok and tok.replace("x", "").isdigit():
                    res = tok
                    break
            break
    ok = res == "640x384"
    print(f"    分辨率: {res}  {'✅' if ok else '❌ 要求 640x384'}")
    print(f"    （步数无法从文件反查，只能靠生成时门禁 validate_gen_params.py）")
    return ok


def g2_motion(ep):
    """G2: 运动质量"""
    print("  ── G2 运动质量 ──")
    rc, out = run([str(PY), str(BASE / "scripts" / "check_motion.py"),
                   ep, "--json"], timeout=900)
    try:
        md = json.loads(out[out.find("{"):])
    except Exception:
        print(f"    ❌ 检测失败: {out[-200:]}")
        return False
    bad = md["bad"]
    total = md["total"]
    print(f"    异常镜: {bad}/{total}")
    if bad:
        from collections import Counter
        c = Counter(f for r in md["rows"] for f in r["flags"])
        print(f"    类型: {dict(c)}")
        worst = sorted([r for r in md["rows"] if r["flags"]],
                       key=lambda x: -len(x["flags"]))[:6]
        for r in worst:
            print(f"      {r['shot']}: {','.join(r['flags'])} "
                  f"静止{r['static_pct']}% 跳变{r['jumps']}")
    print(f"    {'✅ 通过' if bad == 0 else '❌ 不合格'}")
    return bad == 0


def g3_accept(ep):
    """G3: accept_one 全部检查"""
    print("  ── G3 客观验收 ──")
    rc, out = run([str(PY), str(BASE / "scripts" / "accept_one.py"), ep],
                  timeout=900)
    passed = "结论: ✅ 通过" in out
    for line in out.splitlines():
        if line.strip().startswith(("✅", "❌", "⚠️")):
            print(f"  {line}")
    print(f"    {'✅ 通过' if passed else '❌ 未通过'}")
    return passed


def g4_manual_checklist(ep, ack):
    """G4: 生成必须人工目检的命令清单"""
    print("  ── G4 人工目检（不可自动判定）──")
    mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    # 挑 3 个代表性镜：静态镜、动作镜、人物特写
    picks = ["S27", "S55", "S16"]
    print("    必须亲眼看这 3 段的连续帧（静止图与动画的单帧无法区分）:")
    for s in picks:
        f = D / "assets" / ep / "h3video" / f"{ep}_{s}_h3.mp4"
        out_png = f"/tmp/preflight_{ep}_{s}.png"
        cmd = (f'ffmpeg -y -hide_banner -loglevel error -i "{f}" '
               f'-vf "fps=4,scale=320:240,tile=8x1" -frames:v 1 {out_png}')
        print(f"      {s}: {cmd}")
    print(f"    成片整体: {mp4}")
    print(f"    建议: 用播放器完整看一遍，重点看画面是否在动、有无跳切")
    if ack:
        print("    ✅ 已确认目检（--ack-manual）")
        return True
    print("    ⚠️ 未确认目检 —— 加 --ack-manual 表示已看过")
    return False


def g5_evidence(ep):
    """G5: 交付证据"""
    print("  ── G5 交付证据 ──")
    mp4 = D / "assets" / ep / f"{ep}_H3_REAL.mp4"
    if not mp4.exists():
        mp4 = D / "runs" / ep / "cut" / f"{ep}_v2_final.mp4"
    if not mp4.exists():
        print("    ❌ 找不到成片")
        return False
    rc, out = run(["ffmpeg", "-hide_banner", "-i", str(mp4)])
    for line in out.splitlines():
        if "Duration" in line or "Video:" in line or "Audio:" in line:
            print(f"    {line.strip()}")
    rc, out = run(["ffmpeg", "-hide_banner", "-i", str(mp4),
                   "-af", "ebur128", "-f", "null", "-"], timeout=600)
    for line in out.splitlines():
        st = line.strip()
        if st.startswith(("I:", "LRA:", "Peak:")):
            print(f"    {st}")
    print(f"    文件: {mp4}  ({mp4.stat().st_size/1048576:.1f}MB)")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep")
    ap.add_argument("--ack-manual", action="store_true",
                    help="声明已完成人工目检")
    args = ap.parse_args()

    print(f"\n{'='*58}")
    print(f"  {args.ep} 交付前门禁 Preflight")
    print(f"{'='*58}")

    r1 = g1_params(args.ep)
    r2 = g2_motion(args.ep)
    r3 = g3_accept(args.ep)
    r4 = g4_manual_checklist(args.ep, args.ack_manual)
    g5_evidence(args.ep)

    print(f"\n{'='*58}")
    gates = [("G1 参数合规", r1), ("G2 运动质量", r2),
             ("G3 客观验收", r3), ("G4 人工目检", r4)]
    for name, ok in gates:
        print(f"  {'✅' if ok else '❌'} {name}")
    allok = all(ok for _, ok in gates)
    print(f"{'='*58}")
    if allok:
        print("  ✅ 可以交付")
        return 0
    print("  ❌ 不可交付 —— 未通过的门禁见上")
    return 2


if __name__ == "__main__":
    sys.exit(main())
