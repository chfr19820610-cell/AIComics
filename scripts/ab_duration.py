#!/usr/bin/env python3
"""单镜 duration A/B 测试 —— 验证「缩短无台词镜时长」能否治好呆板。

用法：
    python scripts/ab_duration.py S19 2.5          # 把 S19 改成 2.5 秒并跑
    python scripts/ab_duration.py S19 2.5 --dry-run # 只看会改什么
    python scripts/ab_duration.py --restore S19    # 恢复到原时长

安全：改前自动备份分镜表，跑完可一键恢复。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SB = BASE / "state" / "projects" / "xianxia-12" / "storyboards"
PY = BASE / ".venv" / "bin" / "python"
BK = BASE / "state" / "backups"


def find_shot(sid: str):
    """在 _v1_long.json 里找这一镜"""
    p = SB / "E01_v1_long.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    shots = d["shots"] if isinstance(d, dict) and "shots" in d else d
    shot = next((s for s in shots if s.get("shot_id") == sid), None)
    return p, d, shot


def frames_for(duration: float) -> int:
    """复刻 chain_generate.py 的帧数规则"""
    n = int(round(duration * 24))
    while n % 17 != 5:
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sid", help="镜号，如 S19")
    ap.add_argument("duration", nargs="?", type=float, help="新时长（秒）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore", action="store_true", help="恢复原时长")
    a = ap.parse_args()

    p, doc, shot = find_shot(a.sid)
    if not shot:
        print(f"找不到 {a.sid}", file=sys.stderr)
        return 2

    old = shot.get("duration")
    shots = doc["shots"] if isinstance(doc, dict) and "shots" in doc else doc

    if a.restore:
        bk = sorted(BK.glob("E01_v1_long_bak_*.json"), reverse=True)
        if not bk:
            print("没有备份可恢复", file=sys.stderr)
            return 2
        shutil.copy2(bk[0], p)
        print(f"已从 {bk[0].name} 恢复")
        return 0

    if a.duration is None:
        print(f"{a.sid}: 当前 duration={old}s → {frames_for(old)} 帧")
        return 0

    new_frames = frames_for(a.duration)
    print(f"{a.sid}: {old}s ({frames_for(old)}帧) → {a.duration}s ({new_frames}帧)")

    # 检查是否有台词（有台词的镜不该缩）
    line = shot.get("line") or shot.get("dialogue")
    if line:
        print(f"  ⚠️ 这一镜有台词：{str(line)[:40]}")
        print("  ⚠️ 有台词的镜长由台词决定，缩短会导致话说不完")
        print("  ⚠️ 如果要继续，请确认这是有意的")
    else:
        print("  ✅ 无台词，可以自由缩短")

    if a.dry_run:
        print("（dry-run，未改）")
        return 0

    # 备份
    BK.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bk = BK / f"E01_v1_long_bak_{ts}.json"
    shutil.copy2(p, bk)
    print(f"  已备份: {bk.name}")

    # 改
    shot["duration"] = a.duration
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  已改 {a.sid}: duration={a.duration}")

    # 提示下一步
    print()
    print("下一步（需手动执行，因为要跑 GPU）：")
    print(f"  cd {BASE}")
    print(f"  export H3_W=768 H3_H=448 H3_NO_FIRST_FRAME=1")
    print(f"  rm -rf /Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac/runs/chainv6_E01_{a.sid}")
    print(f"  .venv/bin/python scripts/chain_generate.py E01 {a.sid}")
    print()
    print(f"跑完对比：python scripts/monitor_rerun.py E01")
    print(f"恢复原时长：python scripts/ab_duration.py {a.sid} --restore")
    return 0


if __name__ == "__main__":
    sys.exit(main())
