#!/usr/bin/env python3
"""质量门清单 —— 打印 AIComics 交付前必须通过的 17 项检查。

用法：
    python scripts/gate.py --list          # 只打印清单
    python scripts/gate.py E01            # 跑实际检查（调 preflight_delivery.py）
    python scripts/gate.py E01 --ack-manual  # 已目检过

为什么有这个脚本：
    「17 项检查」这句话如果不能一条命令验证，就是空话。
    这个脚本就是让那句话可验证 —— 每一项都有编号、分组、判定方式。

判定方式说明：
    auto    脚本自动判定
    manual  必须真人看过（脚本只提示看哪几帧）
"""
import argparse
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

# (编号, 分组, 名称, 判定方式, 依据)
GATES = [
    # ── G1 参数合规（3 项）──
    ("G1.1", "G1 参数", "源分辨率合法", "auto",
     "单镜分辨率必须是 640x384 / 768x448 / 960x544"),
    ("G1.2", "G1 参数", "同集分辨率统一", "auto",
     "同集内混拼会导致成片按最小分辨率输出"),
    ("G1.3", "G1 参数", "成片分辨率与单镜一致", "auto",
     "成片分辨率不能低于单镜"),

    # ── G2 运动质量（2 项）──
    ("G2.1", "G2 运动", "必动镜（特写/中景）有运动", "auto",
     "静止率 < 40% 且 跳变 <= 12；任一超标即 FROZEN/JUMPY"),
    ("G2.2", "G2 运动", "远景/未标注镜抽检", "manual",
     "广角静止属合理表达，只警告不判失败，需人工抽检"),

    # ── G3 客观验收（11 项）──
    ("G3.1", "G3 客观", "镜数齐全", "auto", "35 或 70（长版 35 / 旧版 70）"),
    ("G3.2", "G3 客观", "成片存在且非空", "auto", "文件 > 1MB"),
    ("G3.3", "G3 客观", "成片分辨率达标", "auto", "640x384 / 768x448 / 960x544；512x384 是降配"),
    ("G3.4", "G3 客观", "成片时长", "auto", "180-240 秒"),
    ("G3.5", "G3 客观", "视频轨存在", "auto", "ffmpeg 能解出 video stream"),
    ("G3.6", "G3 客观", "音频轨存在", "auto", "ffmpeg 能解出 audio stream"),
    ("G3.7", "G3 客观", "字幕条数匹配台词", "auto", "srt 条目数 == 分镜表的台词句数"),
    ("G3.8", "G3 客观", "字幕时间轴正常", "auto", "无重叠 / 无倒序"),
    ("G3.9", "G3 客观", "字幕不超出视频时长", "auto", "最后一条字幕结束时间 <= 成片时长"),
    ("G3.10", "G3 客观", "逐镜运动质量", "auto", "35 镜逐镜跑 check_motion"),
    ("G3.11", "G3 客观", "风格动漫率", "auto", "画面检测 > 80% 判为动漫风"),

    # ── G4 人工目检（1 项）──
    ("G4.1", "G4 目检", "真人看过成片", "manual",
     "脚本只提示看哪几帧；确认后加 --ack-manual"),
]


def cmd_list():
    print()
    print("AIComics 质量门清单")
    print("=" * 72)
    print(f"共 {len(GATES)} 项，其中 auto {sum(1 for g in GATES if g[3]=='auto')} 项 / manual {sum(1 for g in GATES if g[3]=='manual')} 项")
    print()
    cur = None
    for gid, group, name, mode, basis in GATES:
        if group != cur:
            cur = group
            print(f"── {group} ──")
        tag = "自动" if mode == "auto" else "人工"
        print(f"  {gid}  [{tag}]  {name}")
        print(f"        {basis}")
    print()
    print("=" * 72)
    print("跑实际检查：  python scripts/gate.py <EP>")
    print("已目检确认：  python scripts/gate.py <EP> --ack-manual")
    print()
    return 0


def cmd_check(ep, ack_manual):
    pf = BASE / "scripts" / "preflight_delivery.py"
    if not pf.exists():
        print(f"找不到 {pf}")
        return 2
    cmd = [sys.executable, str(pf), ep]
    if ack_manual:
        cmd.append("--ack-manual")
    return subprocess.run(cmd).returncode


def main():
    ap = argparse.ArgumentParser(description="AIComics 质量门")
    ap.add_argument("ep", nargs="?", help="集号，如 E01；省略则只打印清单")
    ap.add_argument("--list", action="store_true", help="只打印清单")
    ap.add_argument("--ack-manual", action="store_true", help="声明已目检")
    a = ap.parse_args()

    if a.list or not a.ep:
        return cmd_list()
    return cmd_check(a.ep, a.ack_manual)


if __name__ == "__main__":
    sys.exit(main())
