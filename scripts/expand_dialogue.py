#!/usr/bin/env python3
"""用 LLM 为每集补充台词（原剧本 2-4 条不足支撑对话镜）"""
from __future__ import annotations
import json, re, sys, urllib.request
from pathlib import Path

BASE = Path("/Users/eric/Desktop/hermes/AlComics")
D = BASE / "state" / "projects" / "xianxia-12"


def load_env():
    env = {}
    p = BASE / ".env.local"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def build_prompt(ep, scenes, existing):
    scene_txt = chr(10).join(s["shot_id"] + ": " + s["scene_desc"] for s in scenes)
    have = chr(10).join(t["shot_id"] + ": " + t["line"] for t in existing) if existing else "(无)"
    return (
        "你是武侠短剧编剧。以下第 " + ep + " 集有 " + str(len(scenes)) + " 个场景和已有台词。"
        + chr(10) + chr(10) + "场景：" + chr(10) + scene_txt
        + chr(10) + chr(10) + "已有台词：" + chr(10) + have
        + chr(10) + chr(10)
        + "请补充 5-8 条新台词，要求：" + chr(10)
        + "1. 必须是中文，符合角色身份" + chr(10)
        + "2. 每条台词短（10-20 字），口语化" + chr(10)
        + "3. 必须能对应到上面某个场景（shot_id）" + chr(10)
        + "4. 不要重复已有台词" + chr(10)
        + "5. 要有情绪张力" + chr(10) + chr(10)
        + "只输出 JSON 数组，格式：" + chr(10)
        + "[{" + chr(34) + "shot_id" + chr(34) + ": " + chr(34) + "S01" + chr(34)
        + ", " + chr(34) + "line" + chr(34) + ": " + chr(34) + "台词" + chr(34)
        + ", " + chr(34) + "speaker" + chr(34) + ": " + chr(34) + "角色名" + chr(34) + "}, ...]" + chr(10)
        + "不要任何解释。"
    )


def call_api(ep, scenes, existing):
    env = load_env()
    key = env.get("AICOMIC_OPENAI_API_KEY", "")
    url = env.get("AICOMIC_OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    model = env.get("AICOMIC_SELF_REVIEW_MODEL", "deepseek-chat")
    if not key:
        print("  无 API key")
        return None
    prompt = build_prompt(ep, scenes, existing)
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 2000, "temperature": 0.8}).encode()
    req = urllib.request.Request(url + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + key})
    try:
        raw = urllib.request.urlopen(req, timeout=90).read()
    except Exception as e:
        print("  HTTP 失败:", repr(e)[:150])
        return None
    try:
        resp = json.loads(raw)
        txt = resp["choices"][0]["message"]["content"]
    except Exception as e:
        print("  解析响应失败:", repr(e)[:150])
        print("  原始:", raw[:200])
        return None
    print("  LLM 返回 " + str(len(txt)) + " 字符")
    m = re.search(r"\[.*\]", txt, re.S)
    if not m:
        print("  无 JSON 数组，原文:", repr(txt[:200]))
        return None
    try:
        return json.loads(m.group(0))
    except Exception as e:
        print("  JSON 解析失败:", repr(e)[:150])
        print("  匹配到:", m.group(0)[:300])
        return None


def main():
    eps = sys.argv[1:] or ["E02"]
    for ep in eps:
        print("=== " + ep + " ===")
        sp = D / "scripts" / (ep + ".json")
        if not sp.exists():
            print("  剧本不存在")
            continue
        sc = json.loads(sp.read_text(encoding="utf-8"))
        scenes = sc["scene_table"]
        existing = sc.get("dialogue_table", [])
        print("  原剧本: " + str(len(scenes)) + " 场景 / " + str(len(existing)) + " 台词")
        new = call_api(ep, scenes, existing)
        if not new:
            print("  生成失败")
            continue
        out = D / "storyboards" / (ep + "_dialogue_extra.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
        print("  新增 " + str(len(new)) + " 条 -> " + out.name)
        for t in new:
            print("    " + str(t.get("shot_id")) + " [" + str(t.get("speaker")) + "]: " + str(t.get("line")))


if __name__ == "__main__":
    main()