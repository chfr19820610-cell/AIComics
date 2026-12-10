#!/usr/bin/env python3
"""S16 运镜验证结果判定 —— 对比新旧 S16，按 SOP 第29节标准判「有效/无效」。

用法：
    python scripts/judge_s16.py

判定标准（SOP 29 节，三个条件必须同时满足）：
  1. 静止率从 0.0% 变成 >= 5%
  2. 目检能看出画面在推近（脚本抽帧，人看）
  3. 不新增 JUMPY
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PY = BASE / ".venv" / "bin" / "python"
NEW = Path("/tmp/chain_E01/E01_S16_16s.mp4")
OLD = BASE / "state" / "projects" / "xianxia-12" / "assets" / "E01" / "h3video" / "E01_S16_h3.mp4"
OUTDIR = Path("/tmp/s16_judge")


def analyze(p: Path):
    if not p.exists():
        return None
    r = subprocess.run(
        [str(PY), str(BASE / "skills" / "motion-gate" / "scripts" / "motion_gate.py"),
         str(p), "--json"],
        capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        row = d["rows"][0]
        return {k: row.get(k) for k in ("static_pct", "jumps", "tail_static_pct", "mean", "flags")}
    except Exception:
        return None


def strip(p: Path, out: Path, cols=8):
    """抽 8 帧条带，用于目检"""
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(p),
         "-vf", f"fps=3,scale=256:149,tile={cols}x1", "-frames:v", "1", str(out)],
        capture_output=True)


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)

    print("=== 新旧 S16 对比 ===")
    old_m = analyze(OLD)
    new_m = analyze(NEW)

    if not old_m:
        print(f"  ❌ 找不到旧 S16: {OLD}")
        return 2
    if not new_m:
        print(f"  ❌ 找不到新产物: {NEW}")
        print("  （S16 可能还没跑完，检查 monitor_rerun.py）")
        return 2

    # 关键检查：/tmp 里的可能是旧产物（上一次跑留下的）
    import time
    new_age_h = (time.time() - NEW.stat().st_mtime) / 3600
    if new_age_h > 3:
        print(f"  ⚠️ {NEW.name} 是 {new_age_h:.1f} 小时前的旧文件，不是这次跑的")
        print("  （S16 还没产出，等跑完再判）")
        return 2

    print(f"{'版本':8} {'静%':>7} {'跳':>4} {'后半静%':>8} {'帧差':>6}  旗标")
    print("-" * 60)
    for name, m in (("旧(v2)", old_m), ("新(v3)", new_m)):
        print(f"{name:8} {m['static_pct']:>7.1f} {m['jumps']:>4} "
              f"{m['tail_static_pct']:>8.1f} {m['mean']:>6.2f}  {','.join(m['flags']) or 'OK'}")

    # 按 SOP 29 节判定
    d_static = new_m["static_pct"] - old_m["static_pct"]
    d_jumps = new_m["jumps"] - old_m["jumps"]

    print()
    print("=== SOP 第29节判定 ===")
    c1 = new_m["static_pct"] >= 5.0
    c2 = None  # 目检，脚本不判
    c3 = d_jumps <= 0
    print(f"  条件1 静% >= 5%      : {'✅' if c1 else '❌'}  ({old_m['static_pct']:.1f}% → {new_m['static_pct']:.1f}%，{d_static:+.1f})")
    print(f"  条件2 目检看出推近   : ⚠️  需人看（自动抽帧已生成）")
    print(f"  条件3 不新增 JUMPY   : {'✅' if c3 else '❌'}  ({old_m['jumps']} → {new_m['jumps']}，{d_jumps:+d})")
    print()
    if c1 and c3:
        print("  结论：**数据支持运镜有效**，但必须目检确认（看下面的条带图）")
        print("  → 目检通过后：python scripts/plan_camera_moves.py E01 --apply")
        print("  → 然后：bash scripts/rerun_all.sh E01")
    else:
        print("  结论：**运镜无效**（数据不达标）")
        print("  → 按 SOP 第29节走 Plan B：先试 B1 拆短镜")

    # 抽帧
    a = OUTDIR / "S16_old.png"
    b = OUTDIR / "S16_new.png"
    strip(OLD, a)
    strip(NEW, b)
    print()
    print("=== 目检图（用 read_image 看）===")
    print(f"  旧: {a}")
    print(f"  新: {b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
