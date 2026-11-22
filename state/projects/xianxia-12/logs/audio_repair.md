# xianxia-12 全季音频修复报告（2026-11-22）

## 问题
原成片 12 集有声占比仅 **3.9%-11.9%**（均值 7.1%），93% 时间完全静音。

## 根因
H3 是 video+audio 联合模型（config.json `tasks: ["t2va","fl2va"]`），
但 `h3stream` 的 `decode_audio` 默认 False，CLI 需 `--audio` 才解码，
840 镜的音频全被丢弃。

## 修复
1. **抢救**：`batch_rescue_audio.py` 从 833 个 run checkpoint 解 `audio_rows`
   （audio_vae.safetensors 577MB），2.3s/镜，全季约 33 分钟
2. **BGM**：`gen_bgm.py` 程序化古风（五声音阶+ADSR+混响），12 集各按情绪生成
3. **旁白**：`gen_narration.py` piper TTS，12 集 36 句
4. **音效**：`gen_sfx.py` 7 种瞬态音效 + `match_sfx.py` 关键词匹配（177 个事件）
5. **混音**：`mix_all_audio.py` 五层 + 压缩 + 两遍 loudnorm
6. **重合成**：`resynth_episode.py`，原版保留为 `_silent.mp4`

## 结果
| 指标 | 修复前 | 修复后 |
|---|---|---|
| 有声占比 | 7.1% | **100%** |
| 音频格式 | mono 7kb/s | **stereo 129kb/s 44100Hz** |
| LUFS | -13.8~-15.0 | **-15.1~-17.7** |
| LRA | 8.1 LU | 9.2~11.6 LU |
| 音轨层数 | 1 | **5** |

12/12 集 accept_one 通过，时长与原版精确一致。

## 已知局限
- H3 原生音频是宽频噪声纹理，只能当环境底垫，精准音效靠程序化补
- E01 的 S01-S13 无 checkpoint（P4 批次），那 13 镜只有 BGM 和台词
- 程序化音频够用但音色朴素，不能替代专业配乐
