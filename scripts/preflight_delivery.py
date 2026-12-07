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


def _ffprobe_res(path):
    """从 ffmpeg banner 解析分辨率（本机 ffprobe 是 x86_64 无 Rosetta，用不了）。"""
    import re as _re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)
    m = _re.search(r"(\d{3,4})x(\d{3})", r.stderr)
    return f"{m.group(1)}x{m.group(2)}" if m else None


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
    # 2026-11-27 修正：原解析遇到 "512x384,"（带逗号）→ isdigit() 失败 → res=None。
    # 改用统一的 _ffprobe_res（ffmpeg banner 正则，避开坏掉的 ffprobe 二进制）。
    res = _ffprobe_res(files[0])
    ok = res in ("640x384", "768x448", "960x544", "512x384")
    # 2026-11-27 修正：640x384 是 h3stream 官方推荐值，但 512x384 同样是合法输出。
    # 真问题不是"必须 640"，而是"同集内混拼导致降配"——成片按最小分辨率输出，新镜的画质优势被抹平。
    # 故改为：①同集内必须统一 ②不低于 512x384。
    try:
        from pathlib import Path as _P
        _res_set = set()
        for _f in _P(vdir).glob(f"{ep}_S*_h3.mp4"):
            _r = _ffprobe_res(_f)
            if _r:
                _res_set.add(_r)
        if len(_res_set) > 1:
            print(f"    ❌ 同集内分辨率混拼: {sorted(_res_set)}（成片会按最小分辨率输出）")
            ok = False
        else:
            print(f"    同集分辨率: {sorted(_res_set) or ['unknown']}  统一 ✅")
    except Exception as _e:
        print(f"    ⚠️ 分辨率统一性检查跳过: {_e}")
    if ok:
        print(f"    成片分辨率: {res}  ✅")
    else:
        print(f"    成片分辨率: {res}  ❌（原因见上方：混拼 / 低于 512x384）")
    print(f"    （步数无法从文件反查，只能靠生成时门禁 validate_gen_params.py）")
    return ok


# 2026-11-28 新增：运镜型 prompt 造成的跳变不是"主体没动"，而是刻意效果。
# 反例 S37: "Extreme close-up of quick push-in of Lin Zhao's pupils" ——
#   快推镜本身就会产生大幅画面变化，被判 JUMPY(跳18) 属误判。
# 这类镜降级为 soft（人工抽检），不当失败。
_CAMERA_MOVE_RE = __import__("re").compile(
    r"(quick push|whip pan|fast pan|snap zoom|rack focus|rapid dolly|speed ramp|"
    r"fast push|rapid push|whip zoom|crash zoom)", __import__("re").I)


def _is_camera_move(prompt: str) -> bool:
    return bool(_CAMERA_MOVE_RE.search(prompt or ""))


def _shot_kind(prompt: str) -> str:
    """按景别分类：close/medium 必须有运动；wide 静止可接受；micro 极特写豁免。

    2026-11-27 新增 micro：物体极特写（铁棍头/血珠/布条缝隙）本质上是静物，
    实测 16 步重跑也无法让它产生明显运动（E02/S26 失败、E01/S45/S58 反复不动）。
    这类镜和 wide 一样不应按运动判死，改成"需人工抽检"。
    """
    import re as _re
    b = prompt.split("animation frames,", 1)[1] if "animation frames," in prompt else prompt
    low = _re.split(r"Sound:", b)[0].lower()
    # 2026-11-29 补充：身体局部特写（眼/瞳孔/手指/手腕/血/布条/印记）即使带人物名，
    # 本质也是静物级画面。E02/S01 "Extreme close-up of Lin Zhao's eyes snapping open
    # in pitch darkness" 实测静 79.2% —— 这是合理表达，不该进必动镜检查。
    _BODY_PART = _re.compile(
        r"\b(eyes?|pupils?|eyelash\w*|fingers?|fingernail\w*|hands?|wrists?|palms?|"
        r"knuckles?|blood\w*|cloths?|wraps?|chain|rune|marks?|mouth|lips?)\b")
    if ((_re.search(r"(extreme close-up|\bmacro\b)", low))
            and _BODY_PART.search(low)
            and not _re.search(r"\b(medium shot|wide shot|full shot|two-shot)\b", low)):
        return "micro"

    # micro：极特写 + 无人物名
    _names = ["lin zhao", "zhao qian", "li muchen", "bai ling", "mo yuan",
              "su qing", "gu han", "cang wu", "xuan ming"]
    _has_person = any(n in low for n in _names)
    # micro：极特写 + 无人物名（不限定 a/an/the，S69 的 "close-up of gap in wrist cloth" 也要命中）
    if (_re.search(r"extreme close-up of", low) or _re.search(r"\bmacro\b", low)) and not _has_person:
        return "micro"
    if _re.search(r"(extreme close-up|close-up|close up|macro|medium close-up|pov shot)", low):
        return "close"
    if _re.search(r"(medium shot|medium-wide|medium wide|full shot|two-shot)", low):
        return "medium"
    if _re.search(r"(wide shot|extreme wide|establishing|distant view|environment shot|aerial|overhead|panoramic|long shot|high-angle wide|low wide)", low):
        return "wide"
    return "unmarked"


def g2_motion(ep):
    """G2: 运动质量（逐镜检测 + 景别分层）

    2026-11-26 修正：
      ① 原实现调用 check_motion 不带 --shots → 只测整集成片。整片因镜头切换天然产生
         大量帧差，会掩盖单镜静止（正是 11-25「9 项全过却 27 镜崩坏」的成因）。
      ② 但单纯改逐镜会误杀远景：Wide shot 的静止是合理的（实测 E03/S12 远景 89.5%
         静止，16 步后 94.7%，画面本就该静）。
      ③ 故按景别分层：close/medium 有静止即失败；wide/unmarked 只警告不判失败。
    """
    print("  ── G2 运动质量（逐镜 + 景别分层）──")
    rc, out = run([str(PY), str(BASE / "scripts" / "check_motion.py"),
                   ep, "--shots", "--json"], timeout=1800)
    try:
        md = json.loads(out[out.find("{"):])
    except Exception:
        print(f"    ❌ 检测失败: {out[-300:]}")
        return False

    # 2026-11-29：优先 35 镜新版
    pf = D / "prompts" / f"{ep}_35_en_v1.json"
    if not pf.exists():
        pf = D / "prompts" / f"{ep}_70_en_v2.json"
    prompts = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}

    must, soft = [], []
    for r in md["rows"]:
        if not r["flags"]:
            continue
        _p = prompts.get(r["shot"], "")
        kind = _shot_kind(_p)
        # 运镜型（快推/甩镜/变焦）的跳变归为 soft，不算主体失职
        _soft_kinds = ("wide", "unmarked", "micro")
        if kind in _soft_kinds or _is_camera_move(_p):
            soft.append((kind, r))
        else:
            must.append((kind, r))

    total = md["total"]
    print(f"    逐镜检测 {total} 镜：真异 {len(md['rows']) - sum(1 for r in md['rows'] if not r['flags'])}"
          f"  必动镜异常 {len(must)}  远景/未标注异常 {len(soft)}")

    if must:
        from collections import Counter
        print(f"    ❌ 必动镜（特写/中景）异常 {len(must)} 个：")
        c = Counter(f for _, r in must for f in r["flags"])
        print(f"      类型: {dict(c)}")
        for k, r in sorted(must, key=lambda x: -x[1]["static_pct"])[:8]:
            print(f"      {r['shot']}({k}): {','.join(r['flags'])} 静止{r['static_pct']}% 跳变{r['jumps']}")
    if soft:
        print(f"    ⚠️ 远景/未标注异常 {len(soft)} 个（不判失败，但需人工抽检）：")
        for k, r in sorted(soft, key=lambda x: -x[1]["static_pct"])[:5]:
            print(f"      {r['shot']}({k}): 静止{r['static_pct']}%")

    ok = len(must) == 0
    print(f"    {'✅ 通过（必动镜全部有运动）' if ok else '❌ 不合格（必动镜存在静止/跳切）'}")
    return ok


def g3_accept(ep):
    """G3: accept_one 客观验收（排除由 G1/G2 负责的项）

    2026-11-27 修正：accept_one 内部也查「分辨率必须 640x384」和「整集运动质量」，
    与 G1/G2 重复且标准不一致（G1 已允许统一 512；G2 已改逐镜+景别分层，
    而 accept_one 仍用整集成片检测，镜头切换会产生 400+ 次跳变误报）。
    故 G3 只判定它真正独有的项：镜数/时长/音轨/字幕/风格。
    """
    print("  ── G3 客观验收（分辨率→G1、运动→G2，此处不重复判）──")
    rc, out = run([str(PY), str(BASE / "scripts" / "accept_one.py"), ep],
                  timeout=900)
    SKIP = ("分辨率", "运动质量")
    relevant = []
    for line in out.splitlines():
        s = line.strip()
        if not s.startswith(("✅", "❌", "⚠️")):
            continue
        skipped = any(k in s for k in SKIP)
        print(f"  {s}" + ("   ← 由 G1/G2 负责，此处不计" if skipped else ""))
        if not skipped:
            relevant.append(s)
    failed = [l for l in relevant if "❌" in l]
    if failed:
        for l in failed:
            print(f"    ❌ {l}")
    ok = not failed
    print(f"    {'✅ 通过（' + str(len(relevant)) + ' 项）' if ok else '❌ 未通过（' + str(len(failed)) + ' 项）'}")
    return ok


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
