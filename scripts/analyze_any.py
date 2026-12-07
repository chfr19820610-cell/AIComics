#!/usr/bin/env python3
"""对任意 mp4 跑 check_motion 的同一套判定（用于 8步 vs 16步 对照）。

复用 check_motion.py 的 frame_diffs/judge，保证与全季扫描同一把尺子。

用法:
  python3 scripts/analyze_any.py /tmp/exp16/E02_S51_16s.mp4
  python3 scripts/analyze_any.py --compare \
      state/projects/xianxia-12/assets/E02/h3video/E02_S51_h3.mp4 \
      /tmp/exp16/E02_S51_16s.mp4
  python3 scripts/analyze_any.py --dir /tmp/exp16 --json
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_motion import frame_diffs, judge  # noqa: E402


def analyze(path: str):
    r = frame_diffs(path)
    if not r:
        return None
    flags, m = judge(r[0], r[1])
    return {**m, "flags": flags}


def fmt(m: dict) -> str:
    return (f"frames={m['frames']:<4} static={m['static_pct']:>5}%  "
            f"jumps={m['jumps']:<4} tail_static={m['tail_static_pct']:>5}%  "
            f"mean={m['mean']:<6} flags={','.join(m['flags']) or '-'}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--compare", nargs=2, metavar=("ORIG", "NEW"))
    ap.add_argument("--dir")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.compare:
        orig, new = a.compare
        mo, mn = analyze(orig), analyze(new)
        if not mo or not mn:
            print("❌ 解码失败"); return 1
        print(f"原始 {Path(orig).name}")
        print("  " + fmt(mo))
        print(f"新版 {Path(new).name}")
        print("  " + fmt(mn))
        d_static = mn["static_pct"] - mo["static_pct"]
        d_jumps = mn["jumps"] - mo["jumps"]
        print("── delta ──")
        print(f"  静止率 {mo['static_pct']}% → {mn['static_pct']}%  ({d_static:+.1f})")
        print(f"  跳变   {mo['jumps']} → {mn['jumps']}  ({d_jumps:+d})")
        print(f"  后半静止 {mo['tail_static_pct']}% → {mn['tail_static_pct']}%")
        verdict = []
        if mo["flags"] and not mn["flags"]:
            verdict.append("✅ 修复（原本异常，现通过）")
        elif not mo["flags"] and mn["flags"]:
            verdict.append("⚠️ 退步（原本正常，现异常）")
        elif mo["flags"] and mn["flags"]:
            verdict.append("❌ 仍异常")
        else:
            verdict.append("➖ 两者都正常")
        print("  结论: " + " ".join(verdict))
        return 0

    targets = list(a.paths)
    if a.dir:
        targets += sorted(str(p) for p in Path(a.dir).glob("*.mp4"))
    if not targets:
        print("无输入"); return 1
    out = []
    for p in targets:
        m = analyze(p)
        if not m:
            print(f"{Path(p).name}: ❌ 解码失败"); continue
        out.append({"file": Path(p).name, **m})
        if not a.json:
            print(f"{Path(p).name}\n  {fmt(m)}")
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
