#!/usr/bin/env python3
"""生成参数门禁：在跑 H3 之前拦截"偏离官方推荐"的参数。

背景（2026-11-25 事故）：
整季 840 镜用 --steps 8，而 h3stream 官方默认是 16 步、
README 验证配置是 640x384。结果成片 70% 帧静止、27/70 镜运动崩坏。
根因不是工具 bug，是**没人检查参数是否偏离官方值就开跑**。

本脚本做三件事：
  1. 从 h3stream 源码读**官方默认值**（不硬编码，避免文档与代码脱节）
  2. 校验待用参数是否达标
  3. 输出建议命令

用法：
  python3 scripts/validate_gen_params.py                 # 看官方基线
  python3 scripts/validate_gen_params.py --steps 8 --width 512
  python3 scripts/validate_gen_params.py --steps 16 --width 640 --height 384
退出码：0 合规 / 2 不合规
"""
import argparse
import re
import sys
from pathlib import Path

H3 = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac")


def read_official_defaults():
    """从 cli.py 与 README 抽取官方值，避免我们自己的文档成为真相源。"""
    out = {"steps": None, "width": None, "height": None,
           "readme_steps": None, "readme_res": None, "source": []}

    cli = H3 / "src" / "h3stream" / "cli.py"
    if cli.exists():
        txt = cli.read_text(encoding="utf-8")
        for key, pat in (("steps", r'"--steps",\s*type=int,\s*default=(\d+)'),
                         ("width", r'"--width",\s*type=int,\s*default=(\d+)'),
                         ("height", r'"--height",\s*type=int,\s*default=(\d+)')):
            m = re.search(pat, txt)
            if m:
                out[key] = int(m.group(1))
        out["source"].append(str(cli.relative_to(H3)))

    cfg = H3 / "src" / "h3stream" / "config.py"
    if cfg.exists():
        txt = cfg.read_text(encoding="utf-8")
        m = re.search(r"steps:\s*int\s*=\s*(\d+)", txt)
        if m and out["steps"] is None:
            out["steps"] = int(m.group(1))
        out["source"].append(str(cfg.relative_to(H3)))

    rd = H3 / "README.md"
    if rd.exists():
        txt = rd.read_text(encoding="utf-8")
        m = re.search(r"(\d+)\s*DiT steps", txt)
        if m:
            out["readme_steps"] = int(m.group(1))
        m = re.search(r"Resolution:\s*(\d+)×(\d+)", txt)
        if m:
            out["readme_res"] = (int(m.group(1)), int(m.group(2)))
        out["source"].append("README.md")

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int)
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    args = ap.parse_args()

    off = read_official_defaults()
    base_steps = off["readme_steps"] or off["steps"]
    base_res = off["readme_res"] or (off["width"], off["height"])

    print("  ── h3stream 官方基线（从源码/README 读取）──")
    print(f"    来源: {', '.join(off['source'])}")
    print(f"    steps: {base_steps}")
    print(f"    分辨率: {base_res[0]}x{base_res[1]}")
    print()

    if args.steps is None and args.width is None:
        return 0

    bad = []
    steps = args.steps if args.steps is not None else base_steps
    width = args.width if args.width is not None else base_res[0]
    height = args.height if args.height is not None else base_res[1]

    print("  ── 待用参数校验 ──")
    if steps < base_steps:
        bad.append(f"steps={steps} < 官方 {base_steps}")
        print(f"    ❌ steps={steps} 低于官方 {base_steps}（去噪不足 → 画面静止/崩坏）")
    else:
        print(f"    ✅ steps={steps}")

    if width < base_res[0] or height < base_res[1]:
        bad.append(f"分辨率 {width}x{height} < 官方 {base_res[0]}x{base_res[1]}")
        print(f"    ❌ 分辨率 {width}x{height} 低于官方 {base_res[0]}x{base_res[1]}")
    else:
        print(f"    ✅ 分辨率 {width}x{height}")

    print()
    if bad:
        print(f"  ❌ 不合规（{len(bad)} 项）—— 禁止开跑")
        print(f"     建议命令: --width {base_res[0]} --height {base_res[1]} --steps {base_steps}")
        return 2
    print("  ✅ 参数合规，可以开跑")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
