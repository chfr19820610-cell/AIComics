#!/usr/bin/env python3
"""为 xianxia-12 全 12 集生成封面素材（1024x576 16:9，顶部空出标题位）。

E01/E02 已生成，本脚本跳过它们，只跑 E03-E12。
串行提交（ComfyUI 独占 GPU），单张约 8 分钟。
"""
import json, time, urllib.request, urllib.error, os, sys

API = "http://127.0.0.1:8188"
OUT_DIR = "/Users/eric/Desktop/hermes/AlComics/state/comfyui_real_output"

STYLE = ("2d anime, flat cel shading, bold black outlines, hand-drawn animation, "
         "Japanese anime style, xianxia wuxia, dramatic key visual, poster composition, "
         "cinematic lighting, empty space at top for title text")
NEG = ("3d, cgi, photorealistic, realistic skin texture, render, subsurface scattering, "
       "blurry, low quality, watermark, signature, logo, text, letters, distorted face, "
       "extra limbs, mutated hands, bad anatomy")

COVERS = {
 "E03_duan_ya": (
   "a young male cultivator at the edge of a bottomless abyss filled with giant beast shadows, "
   "first time fighting back, fist clenched and bloodied, wind and debris swirling, "
   "monstrous claws emerging from the darkness below, cold blue mist, broken rocks"),
 "E04_ce_ling_shi": (
   "a young male cultivator pressing his palm onto a glowing spirit-testing stone, "
   "the stone cracking and bursting with blinding golden light, "
   "shocked elders in robes stepping back in disbelief, shattered fragments flying, "
   "wide stone hall, dramatic rim light"),
 "E05_jiu_suo": (
   "an old white-haired elder pointing at a young male cultivator's chest, "
   "three glowing chain runes visible through torn clothing, cosmic starry patterns swirling, "
   "dark temple hall with ancient pillars, mysterious cold light"),
 "E06_feng_yin": (
   "a mountain sect under a massive heaven-splitting thunderstorm, "
   "enormous lightning bolts striking ancient pagodas, monks fleeing in panic, "
   "one young figure standing calm at the center with glowing chains, "
   "purple-white lightning, storm clouds"),
 "E07_quan_zong": (
   "a young male cultivator surrounded by dozens of sword-wielding sect disciples hunting him, "
   "wanted notices flying in the wind, his face half in shadow, "
   "torches and sword gleams, narrow mountain pass, tense standoff"),
 "E08_yi_lei_lian_jian": (
   "a young male cultivator holding a sword high into a raging thunderstorm, "
   "lightning bolts being absorbed into the blade, blinding arcs of electricity, "
   "his hair and robe whipping upward, torn ground, dark sky"),
 "E09_yi_jian": (
   "a young male cultivator in dark robes standing alone before a grand sect gate, "
   "dozens of white-robed elders kneeling on both sides, a single sword pointed at the ground, "
   "cracks spreading across the stone plaza, oppressive atmosphere"),
 "E10_tian_ti": (
   "an endless ladder of white bones stretching into a blood-red sky, "
   "a lone young cultivator climbing, surrounded by skeletons of fallen warriors, "
   "huge broken celestial pillars, eerie pale light"),
 "E11_di_san_dao_suo": (
   "the last of three glowing chains shattering in mid-air, "
   "a young male cultivator levitating with cracks of light spreading across his body, "
   "the sky splitting open revealing an enormous eye of heaven, "
   "divine golden light, judgment"),
 "E12_feng_yin_zhi_wai": (
   "an enormous ancient stone door sealed with glowing chains, "
   "a young male cultivator pressing both hands on it from the outside, "
   "a vast ominous presence trying to push through the gaps, "
   "stars visible in the cracks, profound darkness"),
}


def build_wf(pos):
    return {
        "1": {"class_type": "CheckpointLoaderSimple",
              "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {
            "lora_name": "anime-cel-shaded.safetensors",
            "strength_model": 1.0, "strength_clip": 1.0,
            "model": ["1", 0], "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode",
              "inputs": {"text": STYLE + ", " + pos, "clip": ["2", 1]}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["2", 1]}},
        "5": {"class_type": "EmptyLatentImage",
              "inputs": {"width": 1024, "height": 576, "batch_size": 1}},
        "6": {"class_type": "KSampler", "inputs": {
            "seed": 7, "steps": 28, "cfg": 7.0,
            "sampler_name": "euler_ancestral", "scheduler": "normal", "denoise": 1.0,
            "model": ["2", 0], "positive": ["3", 0], "negative": ["4", 0], "latent_image": ["5", 0]}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": {"class_type": "SaveImage", "inputs": {"filename_prefix": "cover", "images": ["7", 0]}},
    }


def main():
    only = sys.argv[1:]  # 可选：只跑指定集
    todo = {k: v for k, v in COVERS.items() if not only or any(o in k for o in only)}
    print(f"待生成 {len(todo)} 张: {', '.join(todo)}", flush=True)
    ok, fail = [], []
    for name, desc in todo.items():
        wf = build_wf(desc)
        wf["8"]["inputs"]["filename_prefix"] = name
        req = urllib.request.Request(
            f"{API}/prompt",
            data=json.dumps({"prompt": wf, "client_id": "h-covers"}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=30).read())
        except urllib.error.HTTPError as e:
            print(f"{name}: HTTP {e.code} {e.read().decode()[:200]}", flush=True)
            fail.append(name)
            continue
        pid = r["prompt_id"]
        print(f"{name}: queued {pid} at {time.strftime('%H:%M:%S')}", flush=True)
        t0 = time.time()
        done = False
        while time.time() - t0 < 1200:
            time.sleep(10)
            try:
                h = json.loads(urllib.request.urlopen(f"{API}/history/{pid}", timeout=10).read())
            except Exception:
                continue
            if pid in h:
                for node, v in h[pid].get("outputs", {}).items():
                    for im in v.get("images", []):
                        print(f"  ✅ {im['filename']} ({time.time()-t0:.0f}s)", flush=True)
                        ok.append(name)
                done = True
                break
        if not done:
            print(f"  ⏱ {name} 超时", flush=True)
            fail.append(name)
    print(f"\n完成: 成功 {len(ok)} / 失败 {len(fail)}", flush=True)
    if fail:
        print(f"失败列表: {fail}", flush=True)


if __name__ == "__main__":
    main()
