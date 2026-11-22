#!/usr/bin/env python3
"""批量生成 7 类场景环境图（供 fl2va 首帧用）。

背景（SOP §30 + scene_plan_all_episodes.json 分析）：
全季 12 集 840 镜，去重后只需 7 类环境图：
  altar / cave / cliff / court / forest / gate / hall
每集的环境镜用对应场景图作首帧，其余镜用角色定妆照。
这样重制 11 集时不必每集单独准备场景图。

用法（需先启动 ComfyUI）：
  python3 scripts/gen_scene_keyframes.py                # 全部 7 类
  python3 scripts/gen_scene_keyframes.py gate court     # 只做指定
  python3 scripts/gen_scene_keyframes.py --list         # 列清单
输出：state/projects/xianxia-12/assets/E01/keyframes/{scene}.png
（通用场景图放 E01 目录，其他集可拷或软链）
"""
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

API = "http://127.0.0.1:8188"
D = Path("/Users/eric/Desktop/hermes/AlComics/state/projects/xianxia-12")
OUT = D / "assets" / "E01" / "keyframes"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, wide establishing shot")
NEG = ("3d, cgi, photorealistic, render, blurry, low quality, watermark, text, letters, "
       "crowd, many people, distorted architecture, modern objects")

SCENES = {
    "gate": "a mountain sect gate standing above a churning sea of clouds, "
            "layered grey-tile halls receding into jagged peaks, a weathered stone plaque "
            "half hidden in mist, dawn light piercing between summits, cold blue-grey palette, "
            "majestic and serene",
    "court": "a circular bluestone training courtyard inside a mountain sect, "
             "wet dark ground patches, a coarse clay water basin at the edge, "
             "wooden corridor pillars and grey-tile eaves around the yard, "
             "cold morning light with long shadows, damp mist near the ground",
    "hall": "a long dim inner hall of a cultivation sect, rows of dark wooden pillars, "
            "faded banners hanging from the beams, a polished stone floor reflecting "
            "shafts of light from high windows, dust motes drifting, austere and quiet",
    "cave": "a vast underground cavern, wet black rock walls, stalactites dripping, "
            "a faint cold blue glow from mineral veins, shallow dark water on the floor, "
            "oppressive depth, cold and damp",
    "cliff": "a narrow cliff ledge above an abyss, bare wind-scoured rock, "
             "a broken stone railing, thin clouds tearing past below, "
             "distant peaks in haze, harsh high-altitude light, desolate and dangerous",
    "forest": "a dense ancient forest of black-barked trees, thick roots, "
              "low ground fog drifting between trunks, scattered fallen leaves, "
              "dim green filtered light, silent and watchful",
    "altar": "a massive ancient stone altar platform under a dark sky, "
             "carved ritual rings inlaid with dull gold, broken pillars around the rim, "
             "ash and scorch marks on the stone, low clouds overhead, ominous and vast",
}


def build_wf(pos: str, seed: int, prefix: str):
    return {
        "1": {"class_type": "CheckpointLoaderSimple",
              "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {
            "lora_name": "anime-cel-shaded.safetensors",
            "strength_model": 1.0, "strength_clip": 1.0,
            "model": ["1", 0], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode",
              "inputs": {"text": f"{STYLE}, {pos}", "clip": ["2", 1]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["2", 1]}},
        "5": {"class_type": "EmptyLatentImage",
              "inputs": {"width": 1024, "height": 768, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": 28, "cfg": 7.0,
            "sampler_name": "euler_ancestral", "scheduler": "normal", "denoise": 1.0,
            "model": ["2", 0], "positive": ["3", 0], "negative": ["4", 0],
            "latent_image": ["5", 0]}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage",
              "inputs": {"filename_prefix": prefix, "images": ["7", 0]}},
    }


def gen_one(scene: str, seed: int = 7):
    wf = build_wf(SCENES[scene], seed, f"scene_{scene}")
    req = urllib.request.Request(
        f"{API}/prompt",
        data=json.dumps({"prompt": wf, "client_id": "h-scene"}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        print(f"  ❌ {scene}: HTTP {e.code} {e.read().decode()[:120]}")
        return None
    pid = r["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 600:
        time.sleep(5)
        try:
            hist = json.loads(urllib.request.urlopen(f"{API}/history/{pid}", timeout=10).read())
        except Exception:
            continue
        if pid in hist:
            for _, v in hist[pid].get("outputs", {}).items():
                for im in v.get("images", []):
                    print(f"  ✅ {scene}: {im['filename']} ({time.time()-t0:.0f}s)")
                    return im["filename"]
            break
    print(f"  ⏱ {scene} 超时")
    return None


def main():
    args = sys.argv[1:]
    if "--list" in args:
        for k, v in SCENES.items():
            print(f"  {k:8s} {v[:60]}...")
        return 0
    scenes = [a for a in args if a in SCENES] or list(SCENES)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"生成 {len(scenes)} 类场景图 → {OUT}")
    ok = 0
    for i, s in enumerate(scenes):
        if gen_one(s, seed=7 + i):
            ok += 1
    print(f"\n完成 {ok}/{len(scenes)}")
    return 0 if ok == len(scenes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
