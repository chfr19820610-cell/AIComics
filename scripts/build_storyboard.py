#!/usr/bin/env python3
"""从剧本 + 补充台词生成 35 镜分镜表（SOP v1.0）"""
from __future__ import annotations
import json, sys
from collections import Counter
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"

# 每个剧本场景扩成 5 镜的模板（类型顺序固定，保证配比）
EXPAND = ["对话", "反应", "特写", "动作", "环境"]


def build(ep):
    sp = D / "scripts" / (ep + ".json")
    if not sp.exists():
        return None
    sc = json.loads(sp.read_text(encoding="utf-8"))
    scenes = sc["scene_table"]
    chars_tbl = {c["character"]: c.get("shot_ids", []) for c in sc.get("character_table", [])}
    # 合并台词：原剧本 + 补充
    all_lines = {}
    for t in sc.get("dialogue_table", []):
        all_lines.setdefault(t["shot_id"], []).append({"line": t["line"], "speaker": t.get("speaker", "")})
    extra = D / "storyboards" / (ep + "_dialogue_extra.json")
    if extra.exists():
        for t in json.loads(extra.read_text(encoding="utf-8")):
            sid = t.get("shot_id", "")
            if sid:
                all_lines.setdefault(sid, []).append({"line": t["line"], "speaker": t.get("speaker", "")})

    shots = []
    t_cursor = 0.0
    sid_n = 0
    # 开场 3 镜
    for i, cat in enumerate(["环境", "动作", "反应"]):
        sid_n += 1
        shots.append({
            "shot_id": "S%02d" % sid_n, "segment": "开场",
            "description": "第 %s 集开场镜头（%s）" % (ep, cat),
            "characters": [], "line": "", "speaker": "",
            "duration": 3, "shot_kind": "medium", "category": cat,
            "start_sec": round(t_cursor, 2), "end_sec": round(t_cursor + 3, 2),
        })
        t_cursor += 3
    # 每个剧本场景扩 5 镜
    for si, scene in enumerate(scenes):
        scene_sid = scene["shot_id"]
        desc = scene["scene_desc"]
        lines_here = all_lines.get(scene_sid, [])
        used = 0
        for cat in EXPAND:
            sid_n += 1
            line = ""
            speaker = ""
            if cat == "对话" and used < len(lines_here):
                line = lines_here[used]["line"]
                speaker = lines_here[used]["speaker"]
                used += 1
            # 如果还有剩余台词，继续塞到后面的镜头（改成对话）
            elif cat != "对话" and used < len(lines_here) and cat == "反应":
                cat2 = "对话"
                line = lines_here[used]["line"]
                speaker = lines_here[used]["speaker"]
                used += 1
                cat = cat2
            shots.append({
                "shot_id": "S%02d" % sid_n, "segment": scene_sid,
                "description": desc if cat != "环境" else desc + "（环境）",
                "characters": [], "line": line, "speaker": speaker,
                "duration": 3, "shot_kind": "medium", "category": cat,
                "start_sec": round(t_cursor, 2), "end_sec": round(t_cursor + 3, 2),
            })
            t_cursor += 3
    # 收尾 2 镜
    for cat in ["反应", "环境"]:
        sid_n += 1
        shots.append({
            "shot_id": "S%02d" % sid_n, "segment": "收尾",
            "description": "第 %s 集收尾（%s）" % (ep, cat),
            "characters": [], "line": "", "speaker": "",
            "duration": 3, "shot_kind": "medium", "category": cat,
            "start_sec": round(t_cursor, 2), "end_sec": round(t_cursor + 3, 2),
        })
        t_cursor += 3

    out = {"episode": ep, "version": "v1", "total_shots": len(shots),
           "total_seconds": round(t_cursor, 2), "shots": shots}
    p = D / "storyboards" / (ep + "_v1.json")
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return shots


def main():
    eps = sys.argv[1:] or ["E02"]
    for ep in eps:
        shots = build(ep)
        if not shots:
            print(ep + ": 剧本不存在")
            continue
        c = Counter(s["category"] for s in shots)
        n = len(shots)
        print(ep + ": %d 镜 | " % n + " ".join("%s%d" % (k, v) for k, v in c.most_common())
              + " | 有台词 %d" % sum(1 for s in shots if s["line"]))


if __name__ == "__main__":
    main()