
---

## 2026-11-16 07:09 · 当前状态快照（Round 114）

### 进度

| 项 | 值 |
|---|---|
| 已生成 | **38/840 镜** |
| E01 | 38/70（54%） |
| E02-E12 | 0/770 |
| 当前镜 | E01/S40 |
| 失败 | 0 |

### 进程

```
PID 20641: bash /tmp/batch_p6_align.sh（批量）
PID 20911: watch_840.py（监控）
```

### 系统状态

| 项 | 状态 |
|---|---|
| prompt | 840 条干净（§20 全过）✅ |
| 口型保护 | 89 镜已降级 ✅ |
| 画质 | 连续验证完美（S35/S36/S38）✅ |
| 合成链路 | 已验证 ✅ |
| 目录 | 已清理 ✅ |
| SOP | 21 节 ✅ |
| 测试 | 1547 passed ✅ |
| 提交 | 57 个 commit ✅ |

### 关键待办（E01 跑完时自动）

1. `fill_gaps.py --ep E01 --run` → 重跑 S16（12 分钟）
2. `rebuild_episode.py E01` → 合成 70 镜
3. 产物：`assets/E01/E01_H3_REAL.mp4`

### 测试命令

```bash
cd /Users/eric/Desktop/hermes/AlComics

# 进度
ls state/projects/xianxia-12/assets/E*/h3video/*.mp4 | wc -l

# 当前镜
ps aux | grep '[h]3stream generate' | head -1

# 失败
grep -c '❌' /tmp/p6_restart.log

# 验证 prompt
.venv/bin/python scripts/validate_prompts.py

# 合成单集（E01 跑完后）
.venv/bin/python scripts/fill_gaps.py --ep E01 --run
.venv/bin/python scripts/rebuild_episode.py E01
```

### 如果进程死了

```bash
# 重启批量
cd /Users/eric/Desktop/hermes/AlComics
nohup bash /tmp/batch_p6_align.sh > /tmp/p6_restart.log 2>&1 &

# 重启监控
nohup .venv/bin/python scripts/watch_840.py > /tmp/p6_watch.log 2>&1 &
```

### 恢复 S16 备份（如果不接受重跑）

```bash
cp state/projects/xianxia-12/assets/_backup_s16/E01_S16_h3.mp4 \
   state/projects/xianxia-12/assets/E01/h3video/
```

---

## 2026-11-16 08:54 · 当前状态快照（Round 158，47/840）

### 进度

| 项 | 值 |
|---|---|
| 已生成 | **47/840 镜** |
| E01 | 47/70（67%） |
| E02-E12 | 0/770 |
| 当前镜 | E01/S49 |
| 失败 | 0 |

### 进程

```
PID 20641: bash /tmp/batch_p6_align.sh（批量）
PID 20911: python scripts/watch_840.py（监控）
```

### 验证成果（160 轮累计）

| 维度 | 结果 |
|---|---|
| **prompt 格式** | 840 条干净（§20 全过）✅ |
| **口型保护** | 89 个 closeup+台词镜全部降级 ✅ |
| **风格分布** | 47 镜实测：49% 动漫 / 26% CG / 24% 混合 / **0 Q版 / 0 写实** |
| **时长精度** | 47 镜平均偏差 2.3ms ✅ |
| **景别节奏** | 95% 切换率 ✅ |
| **视觉属性** | 512x384 / 24fps 全统一 ✅ |
| **合成链路** | 已验证（alignment 70 镜 + piper 204s） ✅ |
| **目录** | /tmp 5 个文件、项目 309M ✅ |
| **SOP** | 23 节（§17 有 9 子节，含新增 §17.9） ✅ |
| **测试** | 1547 passed ✅ |

### 已知小瑕疵（不修）

| 项 | 说明 |
|---|---|
| **S45** | extreme_closeup 无人 → 3D 写实（§17.9 规律，1 镜） |
| **59 镜无人特写** | 7% 会是 3D/CG（§17.9，不干预） |
| **S16** | 已删除（口型保护），等 E01 跑完 fill_gaps 重跑 |

### E01 跑完时的自动流程

1. `fill_gaps.py --ep E01 --run` → 重跑 S16（12 分钟）
2. `rebuild_episode.py E01` → 合成 70 镜
3. 产物：`assets/E01/E01_H3_REAL.mp4`

### 测试命令

```bash
cd /Users/eric/Desktop/hermes/AlComics

# 进度
ls state/projects/xianxia-12/assets/E*/h3video/*.mp4 | wc -l

# 当前镜
ps aux | grep '[h]3stream generate' | head -1

# 失败
grep -c '❌' /tmp/p6_restart.log

# 验证 prompt
.venv/bin/python scripts/validate_prompts.py
.venv/bin/python scripts/validate_fields.py

# 风格分析
.venv/bin/python scripts/analyze_style.py --all

# 7 gate
bash state/projects/xianxia-12/gates/run_all.sh
```

### 如果进程死了

```bash
cd /Users/eric/Desktop/hermes/AlComics
nohup bash /tmp/batch_p6_align.sh > /tmp/p6_restart.log 2>&1 &
nohup .venv/bin/python scripts/watch_840.py >> /tmp/p6_watch.log 2>&1 &
```

### 恢复 S16 备份（如果不接受重跑）

```bash
cp state/projects/xianxia-12/assets/_backup_s16/E01_S16_h3.mp4 \
   state/projects/xianxia-12/assets/E01/h3video/
```

### 全季完成后的清理

```bash
cd /Users/eric/Desktop/hermes/tools/minimax-h3-stream-mac
rm -rf runs/p6_*    # 释放约 10GB
```

---

## 2026-11-16 11:18 · 收尾快照（Round 194，59/840）

### 进度

| 项 | 值 |
|---|---|
| 已生成 | **59/840 镜** |
| E01 | 59/70（84%） |
| **S59** | **已删除待重跑**（假字幕，已修复 prompt） |
| E02-E12 | 0/770 |
| 当前镜 | E01/S62 |
| 失败 | 0 |

### 进程（如果还活着）

```bash
ps aux | grep '[b]atch_p6_align'   # 批量
ps aux | grep '[w]atch_840'        # 监控
```

**如果没有，重启**：
```bash
cd /Users/eric/Desktop/hermes/AlComics
nohup bash /tmp/batch_p6_align.sh > /tmp/p6_restart.log 2>&1 &
nohup .venv/bin/python scripts/watch_840.py >> /tmp/p6_watch.log 2>&1 &
```

### 本次会话的重大发现与修复（Round 186-193）

| 发现 | 修复 | commit |
|---|---|---|
| **模型"画假字幕"**（speaking 词） | 20 镜改 prompt + S59 删除 | `6c4d74e` |
| **其他元语言**（memory/sound） | 2 镜改 | `7020694` |
| **SOP §23 元语言禁忌** | 新增 | `8435817` |
| **validate_prompts 集成元语言检查** | 新增 | `179dc2d` |
| **长 prompt 选择性理解**（S61） | 记录为已知模式 | `33bba45` |

### 完整验证成果（10+ 维度）

| 维度 | 结果 |
|---|---|
| prompt 格式 | 840 条干净（§20 + §23 全过）✅ |
| 口型保护 | 89 closeup+台词镜全部降级 ✅ |
| 风格分布 | 49% 动漫 / 26% CG / 24% 混合 / **0 Q版 / 0 写实** ✅ |
| 时长精度 | 平均偏差 2.3ms ✅ |
| 景别节奏 | 95% 切换率 ✅ |
| 视觉属性 | 512x384 / 24fps 全统一 ✅ |
| 合成链路 | 已验证（alignment 70 镜 + piper 204s）✅ |
| 目录 | /tmp 5 个文件、项目 309M ✅ |
| SOP | **25 节**（§17 有 9 子节 + §22 + §23）✅ |
| 测试 | 1547 passed ✅ |
| 元语言风险 | **0** ✅ |

### 已知限制（无解，接受）

| 问题 | 说明 | 影响 |
|---|---|---|
| **角色服装漂移** | h3stream 无首帧控制（§22） | 高（观众会注意到） |
| **无人特写→3D** | 59 镜（§17.9） | 中（可解释） |
| **长 prompt 选择性理解** | environment 镜常见 | 低（过渡镜） |
| **S45** | 血珠特写 3D（§17.9） | 低（1 镜） |
| **S61** | 内容偏差（accept） | 低（过渡镜） |
| **S59** | 假字幕（已删除待重跑） | 无（会重跑） |

### E01 跑完时的自动流程

1. `fill_gaps.py --ep E01 --run` → 重跑 **S16 + S59**（2 镜，约 24 分钟）
2. `rebuild_episode.py E01` → 合成 70 镜
3. 产物：`assets/E01/E01_H3_REAL.mp4`

### 关键命令速查

```bash
cd /Users/eric/Desktop/hermes/AlComics

# 进度
ls state/projects/xianxia-12/assets/E*/h3video/*.mp4 | wc -l

# 验证 prompt（5 项自动检查）
.venv/bin/python scripts/validate_prompts.py

# 验证字段
.venv/bin/python scripts/validate_fields.py

# 风格分析
.venv/bin/python scripts/analyze_style.py --all

# 7 gate
bash state/projects/xianxia-12/gates/run_all.sh

# 测试
.venv/bin/python -m pytest tests/ -q
```

### 备份

| 备份 | 路径 |
|---|---|
| S16（口型失效） | `assets/_backup_s16/` |
| S59（假字幕） | `assets/_backup_s59/` |

### 全季预估

| 项 | 值 |
|---|---|
| 已生成 | 59/840（7%） |
| 剩余时间 | 约 160 小时（6.7 天） |
| 预计完成 | 2026-11-23 左右 |

---

## 2026-11-18 01:00 · 当前状态快照（246/840，fl2va 突破后）

> 上一次快照是 11-16 08:54 的 Round 158（47/840）。这两天内完成了几项结构性改进，
> 本快照记录「现在的系统是什么样、为什么这么设计、下一步做什么」。

### 进度

```
246/840 (29%)   E01/E02/E03 已完成并交付（含成片）
                E04 36/70 在跑
当前镜:          E04/S37
节奏:            中位数 11.7 分钟/镜（偶发 15-21 分钟，见 perf_audit_20261118.md）
预计总工期:      116 小时 ≈ 4.8 天
```

### 这一轮最重要的三件事

**1) fl2va 首帧锚定打通（解决角色漂移的技术基础）**

此前判断"h3stream 做不到 I2V、无解"——**是误判**。真相：
`src/minimax_h3_mlx/` 里 fl2va 的底层设施一直齐备（`packing.py` 的
`KEYFRAME_NOISE_AUG` / `prepare_keyframe_image` / `build_packed_sequence(keyframe_anchors=)`，
`pipeline.py` 的完整 `_encode_keyframes` 参考实现，`video_vae.py` 的 `_encode_clip`），
只是流式路径 `runner.py` 没串起来。

权重实测（读 safetensors header，不加载）：vision tower **0.53 GB**、VAE encoder **0.36 GB**
—— 都能在 32GB 机器常驻，根本不是"几十 GB 不可行"。

实现与验证见 SOP §22.9，提交 `2fa4e3d`。往返 PSNR 32.09 dB 证明编码链路正确。

**2) ComfyUI 真正接入（但划清了边界）**

- **不能做视频**：H3 需 19.4GB 常驻 DiT，32GB 机器 swap 峰值 37GB
- **能做静帧**：赛璐璐定妆照，1024×768/28步 约 8 分钟
- **与 h3stream 不可并行**：实测 S34 第一次尝试 16 分钟未走完 8 步去噪（SOP §24.13）
- **定妆照规格强制**：4:3 与画布同比例、纯色背景、上半身构图；竖版拉伸会在底部
  生成横条纹→H3 读成文字（SOP §24.9）

验证：横版定妆照作 fl2va 首帧，角色的蓝腰带/蓝领口/蓝袖圆章全部复现，
而 text-only 版本这些特征全部消失。

**3) 假字幕与 Q 版两条规律被追到根因**

- **假字幕有两条路径**：①§23 prompt 元语言（改词有效）②构图模式（closeup + 底部纯色，
  模型把留白"填空"成字幕）。**加否定词对第②条无效**，因为 h3stream 没有
  negative prompt，`no text` 反而可能被理解为"这里该有文字"（SOP §25）
- **Q 版由内容词诱导**：`deformed`（S22/S16 的"脸颊变形"）、`snicker/giggle/smirk`
  等表情词。**风格词（not chibi）压不住内容词**（SOP §26）

### 三道自动防线（都已接入）

| 阶段 | 脚本 | 检查内容 |
|---|---|---|
| 生成前 | `precheck_generation.py` | §23 元语言、§26 Q版内容词、§17 无人物特写、§24 长 prompt |
| 合成前 | `precheck_episode.py` | 镜数、prompt 条数、mp4 可读、时长匹配、台词容量、总时长 |
| 每集完成 | `watch_840.py` 的 `audit_ready_episodes` | 自动跑 `accept_one.py`，报告存 `logs/audit/<EP>.txt` |

**当前状态**：全季 594 未生成镜的阻塞问题为 **0**（已清掉 5 个：E04/S63、E06/S56、
E08/S14、E08/S39、E11/S29、E12/S14）。

### 待办（按优先级）

1. **P3** E05–E12 生成完成后，按 `logs/audit_notes.md` 的方法逐集人工抽 10 镜复核
2. **P3** E03/S22 假字幕：已尝试重跑+否定词失败，记在 `logs/fix_todo.json`；
   若全季观感检查时仍突出，用改构图（底部安排具体内容）而非否定词
3. **P2** 封面素材：12 张，等 840 镜全部完成后集中做（ComfyUI 独占 GPU，约 1.6 小时）。
   三个 prompt 模板在 SOP §24.14
4. **P3** E04 完成后复核 3D 比例（当前 44% 为四集最高，因执法堂以建筑群像为主）

### 关键纪律

- **h3stream 必须串行**：两个进程并行会让每步 69s→137s
- **ComfyUI 与 h3stream 不可并行**：内存挤占会挤掉页缓存，IO 型瓶颈直接翻倍
- **验证类工作（抽帧/ComfyUI）必须错峰**，它们是造成慢镜的唯一原因
- **kill 用 SIGTERM**：SIGKILL 毁 checkpoint
- 日志路径 `state/projects/xianxia-12/logs/`（不再放 /tmp）
