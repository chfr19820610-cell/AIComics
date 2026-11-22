#!/usr/bin/env python3
"""从已有 run checkpoint 抢救音频（不需要重跑生成）。

背景（2026-11-22 发现）：
  h3stream 的 H3 模型是「联合视频+音频」模型（tasks: t2va/fl2va），
  去噪阶段 video_rows 与 audio_rows 同时演进，每一步都存进 checkpoint。
  但 config.py 的 decode_audio 默认 False，CLI 需要 --audio 才解码，
  于是 840 镜的音频全部被丢弃，成片有声占比只有 3.9%-11.8%。

  幸运的是：audio_rows 完整保存在 latents-step-*.npz 里，
  所以只需 decode + mux，不必重跑 6 天的生成。

用法：
  python3 scripts/rescue_audio.py runs/p6_E12_S70           # 单镜 → 输出带音轨的 mp4
  python3 scripts/rescue_audio.py runs/p6_E12_S70 --wav-only  # 只出 wav
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

H3_ROOT = Path("/Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac")
sys.path.insert(0, str(H3_ROOT / "src"))

import numpy as np  # noqa: E402


def load_final_step(run_dir: Path):
    """取该 run 里 completed_step 最大的 npz。"""
    files = sorted(run_dir.glob("latents-step-*.npz"))
    if not files:
        raise FileNotFoundError(f"{run_dir} 里没有 latents-step-*.npz")
    best = None
    for f in files:
        with np.load(f) as d:
            step = int(d["completed_step"])
        if best is None or step > best[0]:
            best = (step, f)
    return best


def rescue(run_dir: Path, wav_only: bool = False, keep_video: bool = True):
    run_dir = Path(run_dir).resolve()
    state = json.loads((run_dir / "state.json").read_text())
    req = state.get("request", {})
    num_audio_latents = int(req.get("audio_latent_frames") or 0)
    if not num_audio_latents:
        # 从 audio_rows 行数反推（行数 = latents × 声道数 2）
        with np.load(load_final_step(run_dir)[1]) as d:
            rows = d["audio_rows"].shape[0]
        num_audio_latents = rows // 2
        print(f"  ⚠️ state 无 audio_latent_frames，从行数 {rows} 反推 {num_audio_latents}")

    step, npz_path = load_final_step(run_dir)
    print(f"  run: {run_dir.name} | step={step} | audio_latents={num_audio_latents}")

    with np.load(npz_path) as d:
        audio_np = d["audio_rows"]
    print(f"  audio_rows: {audio_np.shape}")
    # decode_audio_rows 内部做 mlx 运算（latents * std + mean），必须传 mlx array，
    # 传 numpy array 会让 .astype(mx.float32) 落到 numpy 实现上而报
    # "Cannot interpret 'mlx.core.float32' as a data type"。
    import mlx.core as mx  # noqa: E402

    audio_rows = mx.array(audio_np.astype(np.float32))

    from h3stream.mlx_vae_stage import decode_audio_rows  # noqa: E402

    vae_path = str(H3_ROOT / "models" / "audio_vae.safetensors")
    waveform, sr = decode_audio_rows(
        audio_rows, vae_path, num_audio_latents=num_audio_latents
    )
    print(f"  解码: waveform={waveform.shape} sample_rate={sr}")
    # waveform 期望 (channels, samples)
    if waveform.ndim == 1:
        waveform = waveform[None]
    peak = float(np.abs(waveform).max())
    rms = float(np.sqrt((waveform ** 2).mean()))
    print(f"  幅度: peak={peak:.4f} rms={rms:.4f}")

    wav_path = run_dir / "rescued_audio.wav"
    import wave as wavelib

    data = np.clip(waveform.T, -1.0, 1.0)  # (samples, channels)
    pcm = (data * 32767.0).astype("<i2")
    with wavelib.open(str(wav_path), "wb") as fh:
        fh.setnchannels(pcm.shape[1])
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(pcm.tobytes())
    print(f"  ✅ WAV: {wav_path} ({wav_path.stat().st_size / 1024:.0f}KB)")
    if wav_only:
        return wav_path, None

    out_mp4 = run_dir / "rescued_with_audio.mp4"
    src_mp4 = Path(state.get("artifacts", {}).get("output", ""))
    if not src_mp4.exists():
        print(f"  ⚠️ 找不到原视频 {src_mp4}，仅输出 WAV")
        return wav_path, None
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_mp4),
        "-i", str(wav_path),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
        "-shortest", str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"  ✅ MP4: {out_mp4} ({out_mp4.stat().st_size / 1048576:.1f}MB)")
    return wav_path, out_mp4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", help="run 目录，如 runs/p6_E12_S70")
    ap.add_argument("--wav-only", action="store_true")
    args = ap.parse_args()
    rd = Path(args.run_dir)
    if not rd.is_absolute():
        rd = H3_ROOT / rd
    rescue(rd, wav_only=args.wav_only)


if __name__ == "__main__":
    main()
