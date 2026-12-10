# E01 全量重做 —— Go/No-Go 检查清单

> S16 运镜验证出结果后，照这份清单走。
> 目的：防止在 56 小时的重跑里漏掉任何一步。

## 阶段 0：S16 结果判定（必做）

| # | 步骤 | 命令 | 通过标准 |
|---|---|---|---|
| 0.1 | 确认 S16 跑完 | `python scripts/monitor_rerun.py E01` | 阶段显示 complete，或 latents 16 个 |
| 0.2 | 判定运镜是否有效 | `python scripts/judge_s16.py` | 条件1（静%≥5%）+ 条件3（不新增JUMPY）都 ✅ |
| 0.3 | 目检条带图 | `read_image /tmp/s16_judge/S16_new.png` | 能看出画面在推近 |

**No-Go 条件（任一不满足就停）**：
- 静% 仍 < 5%
- 新增了 JUMPY
- 目检看不出任何推近

**No-Go 时**：走 SOP 第 29 节 Plan B（B1 拆短镜 → B2 加环境大动态 → B3 换模型）

---

## 阶段 1：应用机位改造（Go 时执行）

| # | 步骤 | 命令 | 验证 |
|---|---|---|---|
| 1.1 | Dry-run 看方案 | `python scripts/plan_camera_moves.py E01` | 34 镜有新机位，S16 保持原样 |
| 1.2 | 备份当前 prompt | `cp prompts/E01_35_en_v2.json state/backups/E01_v2_$(date +%s).json` | 文件存在 |
| 1.3 | 应用 | `python scripts/plan_camera_moves.py E01 --apply` | 输出「已落盘 34 镜」 |
| 1.4 | 验证无 fixed camera | `grep -c "fixed camera" prompts/E01_35_en_v2.json` | **应为 0** |
| 1.5 | prompt 预检 | `python scripts/preflight_prompts.py E01` | 记录命中数，不阻断 |

---

## 阶段 2：启动全量重跑

| # | 步骤 | 命令 | 验证 |
|---|---|---|---|
| 2.1 | 确认无残留进程 | `ps -eo args | grep -v grep | grep -c h3stream` | 应为 0 |
| 2.2 | **用托管后台启动**（不能 nohup &） | `tools.bash({command, run_in_background: true})` | 返回 jobId |
| 2.3 | 30 秒后确认在跑 | `python scripts/monitor_rerun.py E01` | 进程 ✅ 活着 |

**⚠️ 硬约束**：必须用 `run_in_background`，**不能用 `nohup &`**（SOP 第 27 节的教训）。

---

## 阶段 3：每 5 镜检查一次（周期性）

| 检查项 | 命令 | 异常处理 |
|---|---|---|
| 进度 | `python scripts/monitor_rerun.py E01` | latents >8 分钟没更新 → 可能真卡 |
| 已产出数 | 同上，看「已产出 N/35」 | — |
| 单镜质量 | 每 5 镜抽 1 个跑 `motion_gate.py` | 静% > 40 就记录，攒够样本回写 SOP |

**不回写 SOP 的纪律**：单镜数据不够，至少 5 镜同类现象才算规律。

---

## 阶段 4：全部跑完后

| # | 步骤 | 命令 |
|---|---|---|
| 4.1 | 取优 | `python scripts/best_of_e01.py` |
| 4.2 | 统一分辨率 | `python scripts/normalize_resolution.py` |
| 4.3 | 重合成 | `bash scripts/finish_ep_v2.sh E01` |
| 4.4 | 换新成片 | 备份旧的 → 复制 `E01_v2_final.mp4` |
| 4.5 | 门禁 | `python scripts/gate.py E01 --ack-manual` |
| 4.6 | 回写 SOP 第 26 节 | 填那 4 个空格子 |

---

## 阶段 5：失败回滚（万一）

```bash
bash scripts/rollback_v2.sh                    # 列出备份
bash scripts/rollback_v2.sh 20261210_115045    # 恢复
```

---

## 一句话总结

**S16 判有效 → 改 34 镜机位 → 托管后台跑 35 镜（约 56 小时）→ 每 5 镜检查 → 合成 → 门禁。**

**S16 判无效 → 停，走 Plan B，不要硬跑。**
