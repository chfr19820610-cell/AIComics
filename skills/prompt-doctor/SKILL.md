---
name: prompt-doctor
description: 体检 AI 视频生成用的 prompt，检出会让画面"不动"的 7 类写法——字面静止、位移动作、入场式、复合动作冲突、微动作、高频细节、多人同时。每类都附实测依据（对照镜头的静止率）。用于漫剧/动画分镜的 prompt 预检、批量体检 JSON。
---

# prompt-doctor — AI 视频 prompt 体检

## 它解决什么问题

AI 视频"看起来不动"，**七成原因写在 prompt 里**。
这个工具在烧 GPU 之前先扫一遍文字，把已知的坑标出来。

**7 条规则，全部来自 35 镜的真实失败归因**，不是凭空写的：

| 规则 | 严重度 | 抓什么 | 实测依据 |
|---|---|---|---|
| **FREEZE** | 致命 | `freezes` / `lies on his back` / `stands still` | **S29 写 freezes → 静 93.6%**（全片最差） |
| **MOVE_OFF** | 致命 | `turns and strides off` / `walks away` / `pushes through` | **S15 → 66.9%**；改站定出掌 → **25.5%** |
| **ENTER_LATE** | 致命 | `steps out` / `strides out` / `emerges from` | **S27 → 40.1%**；改 `already standing` → **28.0%** |
| **COMPOUND** | 中 | `spot him` / `stops and` / `turns to look` | **S27 `emerge... spot him` → 80.9%** |
| **MICRO** | 中 | `half a step` / `knees buckle` / `retracts his palm` | **S29 `half a step` → 67.5%** |
| **HIGH_FREQ** | 中 | `hair whipping` | **S11 跳变 5**；删掉 → **跳变 0 通过** |
| **TOGETHER** | 低 | `together` / `simultaneously` | **S27 双人同时出掌 → 45.9%**，比单人写法差 5.8 |

## 前置条件

**零依赖** —— 纯 Python 标准库。不需要 numpy，不需要 ffmpeg。

## 用法

```bash
# 单条 prompt
python prompt_doctor.py "Medium shot of Zhao Qian turns and strides off"

# JSON 文件批量（{sid: prompt} 或 [prompt, ...]）
python prompt_doctor.py --file prompts.json

# JSON 输出（给程序消费）
python prompt_doctor.py --text "..." --json

# 从 stdin
cat prompts.json | python prompt_doctor.py --file /dev/stdin
```

**退出码**：`0` 无问题 / `1` 有问题 / `2` 参数错误

## 输出示例

输入（S15 的原始 prompt 动作句）：

```
Medium shot of Zhao Qian turns and strides off fixed camera
```

输出：

```
检出 1 个问题：
1. [致命] MOVE_OFF  —— 命中 "turns and strides off"
   问题：位移动作会让人物走出画面，后段变空镜 → STALLED
   改法：改成原地爆发：plants his feet and thrusts out a palm strike
   实测：E01/S15 turns and strides off → 66.9%；改站定出掌 → 25.5%
```

## 准确率（诚实标注，实测于 E01 35 镜）

我把工具跑在 E01 的 35 条真实 prompt 上，对照实际检测结果：

| 指标 | 数值 |
|---|---|
| **精度**（报的是真问题） | **83%**（5 真 / 1 假） |
| **召回**（真问题被抓到） | **63%**（5 抓 / 3 漏） |

**漏掉的 3 个**：S05（复合动作 `steps on the rag, bends down and grips his chin`）、S11（已修）、S14（肩膀后撞，措辞暴力但语义不明确）。

**误报的 1 个**：S25 的 `knees buckle` —— 同一个词在 S05 里是有害的（41.4%），在 S25 里无害（2.4%）。**上下文决定，工具判不了。**

**所以：这个工具是「过滤器」不是「判官」。它抓到的，基本是真问题；它没抓到的，不代表没问题。**

## 核心认知（写在工具里，也写在这里）

> **让角色「已经在场」比让他「走进场」稳定得多。**
> 走进场意味着前几帧没有主体，静止率自然高。

这是 S27 四轮尝试的最终结论：
62.4%（stride out）→ 40.1%（step out）→ 45.9%（plant feet）→ **28.0%（already standing）**

## 已知限制

- 只认英文 prompt（中文未覆盖）
- 规则的词表**来自这一个项目**的实测，别的题材可能需要重新校准
- `COMPOUND` 规则只抓显式的「停下看」，抓不到「多个动作动词连用」这种隐式冲突

## 怎么贡献新规则

如果你踩到新的"不动"原因：

1. 改 `RULES` 列表，加一条 `(ID, 严重度, 正则, 问题, 改法, 实测依据)`
2. **必须带实测依据**（哪个镜、原来多少、改后多少）
3. 没有对照数据的规则不要加 —— 那就是凭感觉
