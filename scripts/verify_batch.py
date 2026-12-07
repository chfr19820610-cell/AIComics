#!/usr/bin/env python3
"""批量重跑结果验收：把 orig 与 16s 版逐镜对比，输出修复率统计。

用法:
  python3 scripts/verify_batch.py /tmp/exp16              # 验收一个目录
  python3 scripts/verify_batch.py /tmp/exp16 --json
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_any import analyze  # noqa: E402

ASSETS = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12/assets")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    new_files = sorted(Path(a.dir).glob("*_16s.mp4"))
    if not new_files:
        print("无 16s 产物"); return 1

    rows = []
    for nf in new_files:
        stem = nf.stem  # E02_S51_16s
        parts = stem.replace("_16s", "").split("_")
        ep, sid = parts[0], parts[1]
        orig = ASSETS / ep / "h3video" / f"{ep}_{sid}_h3.mp4"
        mo = analyze(str(orig)) if orig.exists() else None
        mn = analyze(str(nf))
        if not mn:
            print(f"{ep}/{sid} 新文件解码失败"); continue
        rows.append({"ep": ep, "shot": sid, "orig": mo, "new": mn})

    fixed = sum(1 for r in rows if r["orig"] and r["orig"]["flags"] and not r["new"]["flags"])
    still = sum(1 for r in rows if r["orig"] and r["orig"]["flags"] and r["new"]["flags"])
    worse = sum(1 for r in rows if r["orig"] and not r["orig"]["flags"] and r["new"]["flags"])
    ok    = sum(1 for r in rows if r["orig"] and not r["orig"]["flags"] and not r["new"]["flags"])

    print(f"{'镜':<10}{'原静止%':<10}{'新静止%':<10}{'Δ静止':<9}{'原跳变':<8}{'新跳变':<8}结论")
    print("-" * 78)
    for r in rows:
        o, n = r["orig"], r["new"]
        if not o:
            print(f"{r['ep']}/{r['shot']:<6}  (无原始)"); continue
        ds = n["static_pct"] - o["static_pct"]
        dj = n["jumps"] - o["jumps"]
        v = ("✅修复" if o["flags"] and not n["flags"] else
             "❌仍异常" if o["flags"] else
             "⚠️退步" if n["flags"] else "➖")
        print(f"{r['ep']}/{r['shot']:<6}{o['static_pct']:<10}{n['static_pct']:<10}"
              f"{ds:<+9.1f}{o['jumps']:<8}{n['jumps']:<8}{v}")
    print("-" * 78)
    print(f"总计 {len(rows)} 镜：修复 {fixed} / 仍异常 {still} / 退步 {worse} / 正常 {ok}")
    if rows:
        avg_o = sum(r["orig"]["static_pct"] for r in rows if r["orig"]) / max(1, len([r for r in rows if r["orig"]]))
        avg_n = sum(r["new"]["static_pct"] for r in rows) / len(rows)
        print(f"平均静止率: {avg_o:.1f}% → {avg_n:.1f}%  (Δ {avg_n - avg_o:+.1f})")
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
