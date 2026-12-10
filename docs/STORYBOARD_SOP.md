# AIComics 分镜叙事 SOP v1.0

> 立于 2026-11-29。解决「成片乱」的根因：6 镜剧本被扩写成 70 镜，导致 76% 特写、0 对话镜、无动作推进。
> 实证：E01 的 70 镜里特写/情绪 53 镜(76%)、动作 1 镜(1.4%)、对话 0 镜。观众看不出故事。

## 一、硬性镜头配比（不可违反）

| 类型 | 占比 | 判定方式 |
|---|---|---|
| 对话镜 | 20–30% | 画面里有说话人 + 该镜有台词 |
| 动作镜 | 25–35% | 有明确动作动词（打/摔/爬/走/抓） |
| 反应镜 | 10–15% | 听者表情、旁观者反应 |
| 特写镜 | **≤15%** | 面部/手部/物件细节（原方案致命错误是 76%） |
| 环境镜 | 10–15% | 建立场景的空间镜头 |

**自检命令**（每集生成前必须跑）：
```bash
python3 scripts/check_storyboard.py <ep>
# 任何一项超限即拒绝生成
```

## 二、镜头数与时长的正确关系

```
剧本 6 个事件（约 40 秒）
  ↓ 不是「拆碎成 70 镜」，而是「展开成 35 镜」
35 镜 × 3–4 秒 ≈ 104–120 秒
```

**规则**：
- 每个剧本事件扩展为 4–7 镜（不是 12 镜）
- 每镜必须有**独立叙事功能**：推进剧情 / 揭示信息 / 表达情绪 / 建立空间
- **纯装饰镜（无新信息的空镜）一律删除**

## 三、分镜表结构（JSON）

每镜必须包含 9 个字段：

```json
{
  "shot_id": "S05",
  "segment": "冲突",              // 段落归属
  "description": "赵乾踩住抹布，俯身捏起下巴",
  "characters": ["Zhao Qian"],    // 出场角色（用于外貌锚定）
  "line": "废物的手，也只配擦地。",  // 台词（无则空）
  "speaker": "Zhao Qian",         // 说话人（无则空）
  "duration": 4,
  "shot_kind": "medium",          // wide/medium/close
  "category": "对话",             // 对话/动作/反应/特写/环境
  "start_sec": 12.0,              // 自动计算
  "end_sec": 16.0
}
```

## 四、prompt 生成规则

**公式**：`风格前缀 + 景别 + 角色完整外貌 + 动作描述 + 负面约束 + 固定机位 + 音效`

```
2d anime, flat cel shading, bold black outlines, hand-drawn animation,
Japanese anime style, xianxia wuxia, animation frames,
Medium shot of Zhao Qian, a tall 19-year-old male cultivator, black hair in
a high ponytail with silver ring, narrow upturned eyes, cruel face, crimson
brocade disciple robe with gold trim, bronze-mounted sword,
踩住抹布俯身捏起下巴,
no fangs, no demon face, no horns, human face only,   ← 激烈表情必加
fixed camera, muted light. Sound: cloth rustle. No music, no dialogue.
```

**三条硬规则**：
1. **角色外貌必须从 character_bible.json 完整复制**，不能只写名字（实测只写名字会导致形象漂移）
2. **激烈表情镜（吐血/嘶吼/狰狞）必须加负面词** `no fangs, no demon face, no horns`（实测 130s 那镜林昭长獠牙就是缺这条）
3. **禁止使用未定义角色**（prompt 里的名字必须在 character_bible 里）

## 五、字幕绑定规则（解决「画面是林昭、字幕是赵乾」）

**错误做法**：按字数把台词铺到时间轴上
**正确做法**：字幕时间轴 = 该镜的 start_sec / end_sec

```python
# 每条字幕必须来自分镜表里某个具体镜
for shot in storyboard:
    if shot['line']:
        subtitle = {
            'start': shot['start_sec'],   # 精确到该镜开头
            'end':   shot['end_sec'],     # 精确到该镜结尾
            'speaker': shot['speaker'],
            'line': shot['line'],
        }
```

**自检**：字幕条数必须等于分镜表里有台词的镜数。多一条或少一条都是 bug。

## 六、角色一致性规则

1. **每个角色在 character_bible.json 里必须有 `canonical`（完整外貌）+ `immutable`（禁改项）**
2. 生成时 prompt 必须包含 canonical 全文
3. 状态为 `missing` 的角色（只有局部描述）**不得用作主角色**，需先用 ARK 生成定妆照
4. 每集生成后抽查 3 帧，确认同一角色在不同镜的形象一致

## 七、生成前必跑的三项检查

```bash
# 1. 分镜表配比检查
python3 scripts/check_storyboard.py E01

# 2. 角色完整性检查
python3 scripts/check_characters.py E01

# 3. 字幕绑定检查（条数 = 有台词镜数）
python3 scripts/check_subtitles.py E01
```

**三项全绿才能开始生成。**

## 八、交付前必跑的门禁

```bash
EP=E01 NEWDIR=/tmp/chain_E01 bash scripts/finish_e01.sh           # 体检（只读）
EP=E01 NEWDIR=/tmp/chain_E01 bash scripts/finish_e01.sh --apply   # 执行
```

外加**抽帧人工验货**（铁律 6）：至少抽 6 帧看画面，确认叙事连贯、角色不崩。

## 九、本 SOP 的由来（不要重蹈覆辙）

| 错误 | 后果 | 修正 |
|---|---|---|
| 6 镜剧本扩成 70 镜 | 76% 特写、0 对话、故事断裂 | 改为 35 镜 + 配比硬约束 |
| 字幕按字数铺时间轴 | 画面是林昭、字幕是赵乾 | 绑定到镜的 start_sec/end_sec |
| prompt 只写角色名 | 形象漂移（长獠牙） | 必须复制 character_bible 全文 + 负面约束 |
| 只修 E01 不建规范 | 12 集全部同病 | 本 SOP 覆盖全部 12 集 |

---

**执行顺序**：剧本 → 分镜表(35镜) → 三项检查 → prompt生成 → 字幕生成 → 生成视频 → 取优 → 门禁 → 抽帧验货 → 交付

## 十、中英角色名映射（2026-11-29 第 8 个缺陷）

### 问题
剧本 scripts/E?.json 用**中文名**（林昭/赵乾/老墨），
character_bible.json 用**英文名**（Lin Zhao/Zhao Qian/Lao Mo）。
build_prompts_subs.py 直接把剧本角色名传给 bible.get() -> 取不到 -> **prompt 里没有外貌**。

**实测后果**：12 集 420 条 prompt 里只有 **26 条（6%）含角色外貌**，
等于 94% 的镜在裸奔，模型只能自由发挥 -> 形象漂移。

### 修法
在 build_prompts_subs.py 建 CN2EN 映射表：

    CN2EN = {
        '林昭': 'Lin Zhao', '赵乾': 'Zhao Qian', '老墨': 'Lao Mo',
        '严崇': 'Yan Chong', '玄尘子': 'Xuan Chenzi',
        '青冥弟子': 'disciple_a', '执法弟子': 'disciple_b',
        '墨鳞蛟': 'Mo Linjiao', '金袍人形': 'Golden Figure', '天道使者': 'Heavenly Envoy',
    }

修复后覆盖率：**6% -> 78%**。

### 剩余 22% 的构成（合理上限）
- 纯环境镜（无角色，约 15%）
- 苏璃（剧本只有手部特写，无全身描述）
- 长老/七位长老（泛称，非具体角色）

## 十一、角色缺口补齐流程

剧本里有、但 character_bible.json 里没有的角色，按此流程处理：

1. **从剧本提取外貌线索**（scene_table 的场景描述里常有）
2. **判断是否有足够描述**：
   - 有（如墨鳞蛟赤红瞳孔、鳞片幽绿光）-> 用 ARK 生成定妆照
   - 只有局部（如苏璃握剑的手部特写）-> 不加全身，接受漂移
   - 泛称（如长老、七位长老）-> 不建角色
3. **ARK 生成**：node ~/.dsh/ark-image.mjs --prompt '<风格>+<外貌>' --size 1280x768 --no-watermark --out <name>.png
4. **转 png 入库**：ffmpeg -i <name>.jpg state/comfyui_real_output/cel_v2_<name>_00001_.png
5. **写入 character_bible.json**（canonical + immutable + status=frozen）
6. **加入 CN2EN 映射**

### 本次实做（2026-11-29）
| 角色 | 描述来源 | 处理 |
|---|---|---|
| 墨鳞蛟 | 赤红瞳孔亮起，鳞片反着幽绿光 | ARK 生成 OK |
| 金袍人形 | 金光凝成金袍人形，单膝跪下低头行礼 | ARK 生成 OK |
| 天道使者 | 白衣无面的天道使者从裂缝里缓缓垂落 | ARK 生成 OK |
| 苏璃 | 握剑的手部特写，指节泛白 | 只有局部，不建全身 |

## 十二、每集生成前的完整检查

1. 分镜配比 + 角色 + 字幕 三项：python3 scripts/check_storyboard.py E01 --all
2. 角色外貌覆盖率（应 >= 70%）：统计 prompt 里含 year-old / hemp cord / silver ring 等关键词的比例

**三项全绿 + 覆盖率 >= 70% 才能开始生成。**

## 十三、第 9 缺陷的正确认识（2026-11-29 纠正）

### 我先说错了什么
我一度认为「旧版 70 镜 prompt 也有中英混杂」。
**实测推翻**：E01_70_en_v2.json / E02_70_en_v2.json 的 70 条 prompt 全部是纯英文（含中文 0 条）。

### 真实情况
中英混杂是**我新建 35 镜脚本引入的新 bug**：
build_prompts_subs.py 把分镜表的中文 description 直接拼进英文 prompt，
导致 420 条新 prompt 里 340+ 条含中文。

- 旧版 70 镜：语言 OK，**结构差**（特写 76%、对话 0%）
- 新版 35 镜（修前）：结构好，**语言崩**（中文混入）
- 新版 35 镜（修后）：语言 OK + 结构 OK

### 修法
1. translate_storyboard.py：用 LLM 把分镜表 description 翻译成 description_en（12 集 420 条）
2. build_prompts_subs.py：优先用 description_en，含中文则拒绝使用

**验证**：420 条 prompt 含中文 0 条（0.0%）

### 教训
**检查 prompt 不能只看开头**。我读了前 90 个字符（英文风格前缀）就判定「全英文」，
没有读完整条，导致这个缺陷躲过了一轮检查。
**正确的自检**：`re.search(r'[一-龥]', prompt)` 全条扫，而不是肉眼读开头。

## 十四、时长设计（2026-11-30 E01 实测教训）

### 问题

35 镜 x 3 秒 = 103 秒，**不足 3 分钟**。
E01 首次生成时没算总时长，跑完才发现达标不了。

### 硬约束

| 指标 | 要求 |
|---|---|
| 成片时长 | 180-240 秒（3-4 分钟）|
| 单镜时长 | 3-7 秒（frames_for 会给 39/56/73/90 帧）|

### 三个方案

| 方案 | 做法 | 单集生成时间 | 风险 |
|---|---|---|---|
| A. 延长单镜 | 35 镜 x 6 秒 = 210 秒 | 14.6 小时 | 长镜后段易停滞 |
| B. 加镜数 | 55 镜 x 3.5 秒 = 190 秒 | 23 小时 | 时间翻倍 |
| C. 接受短片 | 103 秒 | 0 | 非标准时长 |

### 生成前必查

```bash
# 算总时长（生成前）
python3 - <<'EOF'
import json
sb = json.load(open('state/projects/xianxia-12/storyboards/E01_v1.json'))
total = sum(s['duration'] for s in sb['shots'])
print(f'总时长 {total}s，目标 180-240s，{"OK" if 180<=total<=240 else "FAIL"}')
EOF
```

### 分镜表里的 duration 怎么定

- 对话镜：4-5 秒（要读完台词）
- 动作镜：3-4 秒（动作干脆）
- 环境/情绪镜：3-4 秒
- **不要**全部 3 秒（会让 35 镜只够 105 秒）

**规则：分镜表里 duration 的 sum 必须落在 180-240 秒。**

## 十五、帧数上限 124（2026-11-30 长版实测）

### 实测结论

| 帧数 | 时长 | 样本 | 结果 |
|---|---|---|---|
| 73 | 3.04s | 短版 35 镜 | 17/35 通过 |
| **124** | **5.17s** | **长版 S01-S04** | **4/4 全部通过** |
| **158** | **6.58s** | **长版 S05** | **STALLED（静31.2%）** |

**规律：124 帧（5.17 秒）是甜点，158 帧（6.58 秒）会后段停滞。**

### 原因

H3 在 6.58 秒时后半段会静止（`tail_static_pct >= 60` 判定 STALLED）。
5.17 秒是它能维持运动的上限。

### 硬约束

**每镜帧数 <= 124（5.17 秒）**

分镜表里的 duration 必须 <= 5 秒。
对话镜想放 6 秒台词 -> **必须精简台词到 5 秒内**，或拆成两个镜。

### 修正后的时长方案

| 类别 | 原方案 | 修正 |
|---|---|---|
| 对话 | 6s（158帧）| **5s（124帧）**，台词精简 |
| 动作 | 5s（124帧）| 5s |
| 其他 | 5s（124帧）| 5s |

35 镜 x 4-5 秒 = **140-175 秒**（目标 180-240s 偏低）
-> 需要 40 镜左右才能到 180 秒（每镜 4.5s）

### 重新计算：40 镜方案

40 镜 x 4.5 秒 = 180 秒（刚好达标）
每镜 108 帧（4.5s），安全在 124 帧内。
生成时间：40 x 45 分钟 ≈ 30 小时。

## 十六、768×448 下的首帧策略（2026-12-03 05:24 实测）

### 关键发现

| 首帧策略 | 640×384 | 768×448 |
|---|---|---|
| **无首帧**（纯文生） | OK | **OK 0.0%** |
| **场景图** | OK 30.6% | **FAIL 48.8%** |
| **定妆照** | OK 8.9-22% | 待测 |

**768×448 下，场景图锚定不但没帮忙，反而把运动压死（0% -> 48.8%）。**

### 原因推测

更高分辨率下，模型把更多注意力分配给还原静态细节（建筑纹理、云层），
场景图作为首帧会强化这种"静态还原"倾向，导致后段完全停滞。

### 硬规则

**在 768×448 或更高分辨率下：**
    - 环境镜/空镜：**不要用场景图首帧**，用纯文生
    - 人物镜：可用定妆照（待 S02 验证）
    - 承接末帧：仅在静止率 < 25% 时使用

### 之前的"场景图能锚定运动"结论已被推翻

640×384 时场景图是 30.6%（通过），当时以为"场景图能让模型有参照物"。
768×448 时是 48.8%（失败），说明那个结论只在低分辨率成立。

## 十七、定妆照必须与 prompt 姿态匹配（2026-12-03 10:44）

### 实测数据（768x448, 5 镜）

| 镜 | 首帧 | prompt 动作 | 静止率 | 结果 |
|---|---|---|---|---|
| S01 | 场景图 gate | 环境 | 48.8% | FAIL |
| S02 | 定妆照 赵乾 | 静立 | 13.0% | OK |
| S03 | 无首帧 | 动作 | 27.6% | OK |
| S04 | 定妆照 赵乾 | 静立 | 17.1% | OK |
| S05 | 定妆照 林昭 | **膝盖弯曲再稳住** | **42.0%** | FAIL |

### 核心发现

**S05 的 prompt 要求「膝盖弯曲→再稳住」（连续大幅动作），
但首帧是林昭的「直立站姿」定妆照。
模型倾向保持首帧姿态 -> 不愿弯下去 -> 静止 42%。**

### 硬规则

**定妆照做首帧时，首帧姿态必须与 prompt 动作一致：**
    - 静立/对话镜 -> 站姿定妆照 OK
    - 大幅动作镜（弯曲/跌倒/跳） -> **不要用站立定妆照**，改无首帧
    - 或为动作镜单独生成「对应姿态」的参考图

### 修正后的策略选择

| 镜类型 | 推荐策略 |
|---|---|
| 静立/对话 | 定妆照（站姿） |
| 大幅动作 | **无首帧** |
| 环境/空镜 | **无首帧**（场景图在 768x448 禁用） |

## 十八、动作幅度决定成败（2026-12-03 14:45 · 8 镜实测）

### 对照组：同角色、同景别、同定妆照，只差动作

| 镜 | prompt 动作 | 位移 | 环境互动 | 静止率 | 结果 |
|---|---|---|---|---|---|
| **S04** | `steps forward, his brocade robe hem sweeping across stone slabs` | 向前走（大） | 衣摆扫石板 | **17.1%** | OK |
| **S08** | `releases his grip, steps back half a pace` | 后退半步（极小） | 无 | **80.3%** | FAIL |

### 规律

**H3 只对「可见位移 + 环境互动」有反应。微动作会被完全忽略。**

`half a pace`（半步）、`slightly`、`gently`、`eyes lowered` 这类词在 124 帧里
几乎不产生像素变化，check_motion 读到 80% 静止。

### 硬规则（写 prompt 必须遵守）

**禁止使用微动作词：**
    - half a pace / slightly / gently / subtly / barely
    - eyes lowered / eyes lowered slightly
    - releases his grip（无后续动作）

**必须配「大位移」或「环境互动」：**
    - 位移：steps forward / walks past / turns sharply / rushes to
    - 环境：robe hem sweeping / dust bursting / hair whipping / sleeves flaring
    - 或者让整个场景在动：wind howling, clouds rolling, banners snapping

### 改写对照表

| 原写法 | 改成 |
|---|---|
| `steps back half a pace` | `steps back three paces, robe hem flaring` |
| `slightly lowers his eyes` | `head turns sharply aside, hair whipping` |
| `releases his grip` | `hurls the object away, dust bursting` |
| `disciple laughs` | `disciples roar with laughter, dust swirling up` |

### 5 个失败镜的归因

| 镜 | 真实原因 |
|---|---|
| S01 | 场景图 + 广角 |
| S05 | 定妆照 + 膝盖动作（半身像看不到膝盖） |
| S06 | 定妆照 + eyes lowered（微动作） + 特写 |
| S07 | 广角 + 群像（运动像素占比天然低） |
| S08 | half a pace（微动作） |

**5 个失败里 4 个可以用「prompt 动作太小或不可见」解释，不是分辨率本身的问题。**

## 十九、动作幅度有甜区（2026-12-03 18:21 · 11 镜实测）

### 双指标判据

**一个镜通过必须同时满足：**
    - 静止率 static_pct < 40%
    - 跳变 jumps <= 12

否则分别判 FROZEN（不动）或 JUMPY（抖/闪/撕裂）。

### 完整数据（11 镜）

| 镜 | 动作 | 静止率 | 跳变 | 结果 |
|---|---|---|---|---|
| S02 | (静立) | 13.0% | 0 | OK |
| S04 | steps forward, robe sweeping | 17.1% | 0 | OK |
| S09 | thrusts out a palm strike | 0.8% | 6 | OK |
| S03 | (无首帧, 静态) | 27.6% | 1 | OK |
| S10 | (林昭, 中等) | 38.2% | 9 | OK |
| S08 | steps back half a pace | 80.3% | 0 | FROZEN |
| S06 | eyes lowered | 66.7% | 0 | FROZEN |
| S05 | knees buckle | 42.0% | 10 | FROZEN |
| S01 | 场景图 | 48.8% | 0 | FROZEN |
| S07 | 广角群像 | 63.4% | 0 | FROZEN |
| S11 | tumbles down stone steps | 22.0% | 25 | JUMPY |

### 动作幅度甜区

| 幅度 | 例子 | 结果 |
|---|---|---|
| **太轻** | half a pace / eyes lowered | FROZEN（80%） |
| **刚好** | thrusts out a palm strike / steps forward + robe sweeping | OK（0.8-17%） |
| **太猛** | tumbles down stone steps / dust exploding | JUMPY（跳25） |

### 硬规则

**允许的动作词：**
    - 单次肢体动作：thrusts out a palm strike / raises his sword / turns sharply
    - 行走：steps forward / walks past / crosses the courtyard
    - 衣摆/发丝：robe hem sweeping / hair whipping

**禁止的动作词：**
    - 太轻：half a pace / slightly / eyes lowered / gently
    - 太猛：tumbles down / somersaults / bursts into / explodes / collapses
    - 多人剧烈动作：disciples roar with laughter（广角群像）

### 对失败镜的修复优先级

1. FROZEN（静止率 > 40%）：把动作放大到「单次肢体动作」
2. JUMPY（跳变 > 12）：把动作缩小到「单次肢体动作」，去掉翻滚/爆炸/群像

## 十九·补 — JUMPY 的两种来源（2026-12-03 21:16）

### 实测（13 镜）

| 镜 | 动作 | 静止率 | 跳变 | 结果 |
|---|---|---|---|---|
| S11 | `tumbles down stone steps, dust exploding` | 22.0% | 25 | JUMPY |
| S13 | `braces against the ground, fingers digging into gravel` | 13.0% | **42** | JUMPY（最高） |

### 两种 JUMPY 来源

**1. 剧烈大位移**（翻滚、爆炸、坍塌）
    - 模型每帧位置大幅变化 -> 帧间差异大 -> 跳变高

**2. 高频细节动作**（手指抠、发丝抖、尘土飞）
    - 这些是小尺度高频运动，模型容易生成噪声/抖动
    - **比大位移更容易 JUMPY**（S13 跳 42 > S11 跳 25）

### 硬规则（补充）

**禁止的高频细节动作：**
    - fingers digging into / fingers scraping
    - dust swirling / gravel rattling
    - hair strands trembling / fabric fluttering (局部细小)

**允许的替代写法：**
    - 把「手指抠砂砾」改成「掌击地面」
    - 把「尘土飞」改成「尘土扬起一片」
    - 即：从「高频细小」改成「单次大幅」

### 完整动作分类表（最终版）

| 类型 | 例子 | 判据 | 典型结果 |
|---|---|---|---|
| 太轻 | half a pace / eyes lowered | 静止率 > 40% | FROZEN |
| **高频细节** | **fingers digging / dust swirling** | **跳变 > 12** | **JUMPY（最严重）** |
| **太猛** | tumbles down / explodes | 跳变 > 12 | JUMPY |
| **刚好** | thrusts out a palm strike / steps forward + robe sweeping | 静 < 40% AND 跳 <= 12 | OK |

## 二十、定妆照按角色差异极大（2026-12-04 02:24 决定性对照）

### 同一镜、同一 prompt、两种策略

| 镜 | 策略 | 静止率 | 结果 |
|---|---|---|---|
| S06 | 定妆照（林昭） | **66.7%** | FAIL |
| S06 | **纯文生** | **0.0%** | **OK（完美）** |

**prompt 完全没变。差别只在「有无首帧」。**

### 三张定妆照的实际表现

| 定妆照 | 构图 | 背景 | 实测结果 |
|---|---|---|---|
| 赵乾 | 半身侧脸 | 纯白 | OK（13.0% / 17.1%） |
| **林昭** | **半身正面** | **蓝白渐层** | **差（42.0% / 66.7% / 38.2%）** |
| 弟子B | 未验证 | - | - |

### 推测原因

**林昭的定妆照是「正面直视 + 蓝白背景」的肖像照风格**，
模型可能把它判定为「肖像/证件照」→ 倾向保持静止不破坏构图。

赵乾是「半身微侧 + 纯白背景」，更像「场景中的角色」→ 愿意让其运动。

### 硬规则

**不要再无差别使用定妆照做首帧。**

**优先纯文生**（S06 证明 0.0% 可达）。

**只有在以下情况才用定妆照：**
    - 纯文生跑出来角色长相明显漂移（需要锚定）
    - 且定妆照是「半身微侧 + 纯白背景」风格
    - 且 prompt 动作与站姿兼容（见第十七节）

### 决策记录（2026-12-03 21:53 峰哥）

**峰哥指令：全部改纯文生。**

已实现：`H3_NO_FIRST_FRAME=1` 环境变量（chain_generate.py），
忽略定妆照/场景图/链式承接三类首帧。

## 二十一、特写镜 100% 通过（2026-12-04 14:17 · 12 镜铁证）

### 数据

| 景别 | 镜 | 通过率 |
|---|---|---|
| **特写（Close-up）** | S03, S06, S13, S17, S18 | **5/5 = 100%** |
| 中景（Medium） | S05, S08, S11, S12, S15, S16 | 1/6 = 17% |
| 广角（Wide） | S01, S07 | 0/2 = 0% |

### 物理原因

**特写画面只有脸/局部 -> 任何微动（眨眼、呼吸、发丝、眼神）都占画面的大比例**
-> static_pct 天然低。

**中景/广角人物只占画面 20-30% -> 同样的动作被稀释 3-5 倍**
-> 容易超过 40% 的 FROZEN 阈值。

### 这解释了之前所有矛盾

| 观察 | 解释 |
|---|---|
| `eyes lowered` 在 S06/S13 有效（0.0%） | 特写下微动作被放大 |
| `eyes lowered` 在 S12/S16 无效（63-70%） | 中景下同样的微动作被稀释 |
| 定妆照在 S06/S08 更差 | 定妆照把中景画面焊成静态构图 |

### 硬规则（写分镜与 prompt 时）

**1. 特写镜（Close-up）：**
    - prompt 可以是**微动作**（eyes lowered / fingers trembling / breath visible）
    - 不需要环境响应
    - **实测 5/5 通过，不要再改**

**2. 中景/广角镜（Medium/Wide）：**
    - prompt **必须**是「中景可见的大幅动作」（steps forward / thrusts out a palm strike / turns sharply）
    - **必须**加环境响应（robe hem sweeping / dust bursting / hair whipping）
    - 微动作在这两个景别下**一律失败**

**3. 分镜设计原则：**
    - 叙事重要节点用特写（天然通过率高）
    - 中景/广角只用在必须交代空间关系的镜头，且动作要放大

## 二十二、复合动作会互相抵消（2026-12-05 02:56）

### 实测对照

| 镜 | prompt | 静% | 结果 |
|---|---|---|---|
| S19 | `disciples walk past, no one notices` | 26.0% | OK |
| **S27** | **`Two disciples emerge from behind pillars, spot him`** | **80.9%** | **FAIL** |

**两条都是「多人 + 从后面出来」，唯一差别是 S27 多了一个 `spot him`（看到他）。**

### 规律

**「走出」是位移，「看到他」是停下注视 —— 后者会让模型放弃前者。**

两个动作在时间上冲突：走完再停 vs 一直在走。模型选了「停」，于是整镜静止。

### 硬规则

**一个 prompt 只写一个主运动，修饰只能是「环境响应」：**

| 允许的组合 | 例子 |
|---|---|
| 单一动作 + 环境响应 | `steps forward, robe hem sweeping` OK |
| 多人持续位移 | `disciples walk past` OK |
| 单一大幅肢体 | `thrusts out a palm strike` OK |

| 禁止的组合 | 为什么 |
|---|---|
| 位移 + 停下注视 | `emerge... spot him` FAIL 80.9% |
| 位移 + 停下说话 | 同上 |
| 位移 + 转身看 | 同上 |
| 两个不同方向的动作 | 模型只能选一个 |

### 改写方法

**把「停下看」拆成前后两镜，或者改成「边走边看」：**

| 原写法 | 改成 |
|---|---|
| `emerge from behind pillars, spot him` | `emerge from behind pillars, robes swaying, eyes sweeping the corridor` |
| `walks in, stops, stares` | `strides in, robes flaring` |

## 二十三、删高频细节 = 消 JUMPY（2026-12-05 实测）

### 数据（S11 决定性对照）

| 版本 | prompt 里的高频细节 | 跳变次数 | 结果 |
|---|---|---|---|
| 原版 | `hair strands whipping across his face` | **5** | JUMPY |
| 删掉后 | （其余不变） | **0** | **通过** |

**同一镜、同一动作、只删了一个高频细节，跳变从 5 降到 0。**

### 机制

**「高频细节」= 画面里有东西在快速来回变。**

模型对这种描述的反应是「让这块区域持续抖动」——
相邻帧之间这一块的像素差反复超过阈值（>20），就被计为一次跳变。

跳变次数 > 12 判 JUMPY。**但 5 次跳变已经足够让观感变差**（画面在「跳」而不是「动」）。

### 哪些属于高频细节

| 属于（有害） | 替代写法（低频大形变） |
|---|---|
| `hair strands whipping across his face` | `hair swaying` / 干脆不写 |
| `fingers digging into the ground` | `fingers clenched` |
| `dust particles swirling` | `dust bursting up`（爆发式，不是持续飘） |
| `embers rising and drifting` | `embers scattering` |

**判据**：**「来回/持续/飘动」类描述有害；「爆发/一次性」类无害。**

### 和 SOP 其他节的关系

- **第 19 节·补（JUMPY 两种来源）** 讲了运镜词和首帧不匹配也会造成 JUMPY
- **本节补充第二种来源：prompt 里的高频细节**
- 两者都要治，但**高频细节更隐蔽**（看起来是在「丰富画面」，实际是在「制造跳切」）

### 怎么排查

**跑 `motion_gate.py <视频>`，看 `jumps` 字段。**
如果 jumps > 0 但没有运镜词、没有首帧，**先怀疑 prompt 里的高频细节**。

    python skills/motion-gate/scripts/motion_gate.py shot.mp4
    # 看 jumps 那一列

### 一条反直觉的结论

**画面丰富度 ≠ 动感。**

写 prompt 时想「让画面更生动」而加的那堆细节（发丝、尘埃、火星），
很多是**高频抖动源**，不但不增加动感，反而让画面「跳」。

**要动感，要的是「大形变的持续动作」（袍子摆动、身体位移），不是「小东西的快速抖动」。**
## 二十四、中景镜的金律：原地动作 > 位移动作（2026-12-06 02:34）

### 推翻前一轮结论

我之前（二十二节之后）推断「动作幅度越大越好」，依据是 S29 三次改 prompt：93.6% → 67.5% → 40.8%。
**但那是错误归因。** 40.8% 之后再加大幅度（两整步→三整步+转身跑），数字一个小数点都没动。

### 用 35 镜真实数据重新归因

**通过的中景镜，全部是「原地动作」：**

| 镜 | 静% | 动作 |
|---|---|---|
| S09 | **0.8%** | `thrusts out a palm strike` |
| S25 | **2.4%** | `slams his palm down onto the stone` |
| S20 | **4.9%** | `props himself up and coughs out black blood` |
| S34 | 16.3% | `raises his eyes to the distant mountain gate` |
| S04 | 17.1% | `steps forward` |
| S24 | 23.6% | `grabs the broken railing, forces himself up` |
| S28 | 23.6% | `sidesteps away from an incoming kick` |

**失败的中景镜，全部是「位移动作」：**

| 镜 | 静% | 动作 |
|---|---|---|
| S16 | 70.7% | `lies on his back`（零位移+零动作） |
| S15 | 66.9% | `turns and strides off` |
| S12 | 63.1% | `drives his palm forward`（也是掌，但失败） |
| S27 | 62.4% | `stride out from behind the corridor pillars` |
| S14 | 59.2% | `pushes his way through the crowd` |
| S29 | 40.8% | `stumbles backward three full paces ... breaks into a run` |

### 真正的机制

**位移动作会让人物走出画面，后段变成空镜，静止率飙升（STALLED）。**

这解释了所有 STALLED：S15 人物走开只剩院子 / S27 走出廊柱只剩走廊 / S29 倒退后跑掉 / S14 挤出人群。

**而原地动作让人物全程在画面里，帧差持续存在。**

### 硬规则

```
禁止：turns and strides off / strides out / strides away / pushes through
      / stumbles backward / breaks into a run  ← 任何「离开原位」

推荐：thrusts out / slams down / props up / grabs / sidesteps / arches back
      / raises / steps forward  ← 任何「在原地爆发」
```

### 怎么记

**问自己一句：这个动作做完，人还在画面里吗？**

- 还在 → 用
- 走掉了 → 换

## 二十五、多人镜不适用单人镜的规律（2026-12-06 16:42）

### 一次失败的反向验证

S27 原来是 `Two menial disciples step out and slam both palms against the corridor pillar`，静 **40.1%**（差 0.1 未通过）。
我把 S12/S14/S15 已验证的「single person + plants feet + thrust out palm strike」写法套到 S27（改成 `The two menial disciples plant their feet and thrust out palm strikes together`），
结果**变差到 45.9%**（退步 5.8 点）。

### 差异在哪

| 维度 | S12/S14/S15（成功） | S27（失败） |
|---|---|---|
| 主体 | **单人** | **两人** |
| 动作 | 单人出掌 | `palm strikes **together**`（同时出掌）|
| 结果 | 25.5% / 39.5% / 25.5% | **45.9%** |

**推测原因：**
1. **双人同时做同一动作**，模型倾向画成「两个静止的对称站位」——对称构图天然少帧差
2. **`together`（同时）** 暗示「同步」= 没有相对运动，反而固化画面

### 硬规则

**多人镜要制造「相对运动」，不能让多人做同一个动作。**

| 场景 | 写法 | 结果 |
|---|---|---|
| 单人 | `plants feet + thrust out palm strike` | 25-40% ✅ |
| 双人同时 | `X and Y thrust out palm strikes together` | 45.9% ❌ |
| 双人相对 | 待验证：`one advances while the other retreats` | ? |
| 广角多人 | `disciples walk past`（S19 26.0%） | ✅ 多人不同步位移可行 |

**判据：画面里如果有 ≥2 人，必须有「相对关系」**（一进一退、一人回头一人前行），
**不能是「两人同时做同一件事」**。

### S27 的处置

**保留 40.1% 的旧版本**（不采用 45.9% 新版）。
40.1% 差 0.1 已是这个镜的最优，**不再继续尝试**——多轮实测表明它的下限就在 40% 附近。

## 二十六、运镜：固定机位是「呆板」的头号原因（2026-12-10 立，数据已填·结论无效）

### 问题（已查实）

E01 v2 全 35 镜，**35/35 全部写死 `fixed camera`，真正运镜词 0 个**。

峰哥看完成片的判断是「很呆板」。我查证后确认：**不是动作幅度问题，是机位问题**。

固定机位的后果：
- 镜头不推不拉不摇 → 画面框架完全静止
- 只有画面内的物体在动，动作幅度小 → 整镜看着像一张会呼吸的静态图
- 平均 5.5 秒/镜（124 帧 @ 24fps），长镜头 + 固定机位 = 更呆

### 假设（待验证）

> 加具体运镜（push in / dolly / pan）能让同样的人物动作「活」起来。

### 验证设计

用 S16 单镜对照（它是「检测 0.0% 完美、目检微动」的典型）：

| 维度 | 对照组（v2） | 实验组（v3） |
|---|---|---|
| 机位 | fixed camera | camera slowly pushes in on his face |
| 动作 | 拱背咳血（原地小幅度） | 身体后仰 + 掌撑地（加位移） |
| 静% | 0.0 | **0.0（没变）** |
| 目检 | 躺地面部微动 | **手撑地爬起，但无推近** |

### 机位分配规则（已按景别定，34 镜）

- **wide（9 镜）** → slowly dollies in / pans left to right
- **medium（16 镜）** → pushes in toward the subject / dollies in / tracks leftward
- **close（10 镜）** → pushes in on the face / dollies closer / tilts up the face

轮换分配，不 35 镜全用同一个运镜词。

### 实测数据（已填）

**S16 跑完后必须回来填这张表，填完才承认这条 SOP 成立：**

| 项 | 结果 |
|---|---|
| S16 新静% | **0.0%（与旧版完全相同）** |
| 目检是否变活 | **否 —— 画面没有任何推近** |
| 是否引入 JUMPY | **是，新增 1 次跳变** |
| 结论：运镜有效 / 无效 | **无效** |

### 实测数据（2026-12-10 13:23 出结果）

| 版本 | 静% | 跳变 | 帧差 |
|---|---|---|---|
| 旧 v2（fixed camera） | 0.0 | 0 | **4.16** |
| 新 v3（camera slowly pushes in） | 0.0 | 1 | **3.49** |

**三个数字全部指向同一个结论：运镜没有被执行。**
- 静% 完全没变（0.0 → 0.0）
- 帧差**反而降低**（4.16 → 3.49，画面变化更小了）
- 新增 1 次跳变

**目检**：新旧条带图对比，旧版 8 帧构图完全一致；新版人物从躺着变成手撑地爬起，**但画面本身没有推近**。

### 但发现了意外的正面结果

**动作加强是生效的**：

    原：Lin Zhao arches his back and coughs out black blood
    新：Lin Zhao jerks upright, one palm slamming into the gravel to brace himself

**人物从「躺着」变成「手撑地爬起吐血」** —— 这是真实的动作变化。

**那个新增的 1 次跳变就是第 1 帧（躺着）到第 2 帧（爬起）的姿势突变**，不是运镜造成的。

### 结论（置信度 高）

**h3stream 的文生视频模型：**

| 类别 | 是否生效 | 证据 |
|---|---|---|
| **运镜词**（pushes in / dollies / pans / tracks） | **不生效** | 静% 和帧差都没变化 |
| **动作词**（jerks upright / slamming into gravel） | **生效** | 人物姿势明显改变 |
| 动作幅度突变 | 会引入跳变 | 跳变 0 → 1 |

**所以「改机位治呆板」这条路走不通。** 34 镜改机位再跑 56 小时会是白烧。

**下一步按第 29 节 Plan B 走：B1 拆短镜。**

### 如果验证失败（运镜无效）

那说明 h3stream 的文生视频不吃运镜词，下一步改走：
- 加镜头切换（一个 5.5 秒镜拆成 2-3 个短镜）
- 或者改分镜结构（减少长镜头比例）

**这两种都比改 prompt 贵，所以先验运镜。**

## 二十七、h3stream 长任务必须用托管后台，不能用 nohup & （2026-12-10 血泪）

### 症状（我误判了两次）

S16 运镜验证时，我两次以为「h3stream 静默挂起」：

| 时间 | 现象 | 我的误判 |
|---|---|---|
| 11:48 | denoise 0/16 五分钟不动，CPU 0% | 以为 h3stream 挂起 |
| 12:12 | denoise 3/16 停在 12:04，进程消失 | 先怀疑 OOM，查完发现内存 87% free |

### 真根因

**我用 `nohup ... &` 在 `run_code` 的 shell 里启动进程 —— run_code 一结束，子进程就被回收。**

不是 h3stream 的问题，不是 OOM（实测 87% free、无 jetsam 记录、日志零报错）。

### 正确做法

**用 bash 工具的 `run_in_background: true`**（DSH 托管的后台 job）：

```
tools.bash({ command: "...", run_in_background: true })
→ { kind: "background", jobId: "bash-xxxx" }
→ tools.job_output({ job_id: "bash-xxxx" }) 查看进度
```

**托管 job 不会被 shell 退出回收。**

### 判断 h3stream 死活的正确信号（按可靠性排序）

| 信号 | 可靠性 | 说明 |
|---|---|---|
| **`latents-step-*.npz` 的 mtime** | **最可靠** | 超过 8 分钟没更新 = 真死了 |
| `ps` 能看到进程 | 可靠 | 但要 `grep -v grep`，否则数到的是 grep 自己 |
| `state.json` 的 completed_step | 一般 | 停下来就不会变，但「停」可能是正常的（单步 4-5 分钟） |
| CPU 百分比 | **不可靠** | 加载阶段 5%，算第一步 23%，步间准备 2.6% —— 三个值都「正常」 |

### 教训

**两次误判的代价是 40 分钟**（杀了重启、重启又杀）。如果第一次就查 mtime 和进程是否存在，5 分钟就能定位。

**判断进程死活，看它有没有产出文件，不要看它的状态字段。**

## 二十八、远景镜的静止不是 prompt 问题，是构图问题（2026-12-10 立，数据充分）

### 数据（E01 35 镜实测）

四个远景镜：

| 镜 | 静止率 | 动作词数 | 检测结论 |
|---|---|---|---|
| S07 | **55.3%** | 1 | FROZEN,BLANK |
| S23 | **56.1%** | 1 | FROZEN |
| S31 | **49.6%** | 1 | FROZEN,STALLED |
| S35 | **26.8%** | 1 | STALLED,BLANK |
| S19 | 26.0% | 1 | 通过 |

### 关键观察

**它们的动作词都是 1 个，但 S19 通过（26%）、S07/S23 失败（55%+）。**

**所以不是「动作词太少」的问题。** 如果是措辞问题，S19 也该失败。

### 真正的机制

远景画面里，**人物只占 20-30% 甚至更少**，其余 70-80% 是环境（山门、走廊、云海）。
- 人物动得再猛，**占画面的比例小**
- 环境本身（云、雾、静物）**天然不怎么变**
- 两者相加 → 整帧差异低 → 判 FROZEN

**这和 SOP 第 21 节的物理原因同源**：特写之所以 100% 通过，是因为脸占满画面；远景反之。

### 结论：远景静止不该用改 prompt 治

| 想达到的效果 | 改 prompt 有用吗 | 正确做法 |
|---|---|---|
| 远景「看起来在动」 | **基本没用** | 改构图：拉近景别 / 加人物位移 / 加环境大动态（雨、雪、风浪） |
| 远景「别判失败」 | 不需要 | **远景本来就允许静止**，门禁已分层（wide 只警告不判失败） |

### 门禁的分层是对的（不要改）

现有门禁：close/medium 有静止即失败；wide/unmarked 只警告不判失败。

**这个分层不是放水，是承认「远景静止属合理表达」**。

E01 的 4 个远景异常一直在「不判失败」区，这是**正确行为**，不是漏网。

### 如果真要动远景

优先级（成本从低到高）：

1. **拉近景别**（wide → medium，成本最低，一个字的事）
2. **加环境大动态**（暴雨、大雪、狂风、飞鸟群，成本中等）
3. **加人物位移**（成本最高，且要重跑）

**但注意**：拉近景别会改变分镜的叙事意图（远景本来是要交代场面的），**不是想改就能改**。

## 二十九、运镜无效时的 Plan B（2026-12-10 立，预案未启用）

### 前提

第 26 节假设「加运镜能治呆板」，正在用 S16 单镜验证。
**如果验证失败（运镜词被 h3stream 忽略），走这里的路。**

### 判定「无效」的标准（先说清，免得自欺）

| 指标 | 有效 | 无效 |
|---|---|---|
| 静止率 | 从 0.0% 变成 **≥5%**（说明画面真的在变） | 仍是 0.0% 或变化 <2% |
| 目检 | 能看出画面在推近 | 和固定机位没区别 |
| JUMPY | 不新增（运镜不该引起跳变） | 新增跳变 = 运镜把画面搞乱了 |

**三个必须同时满足才算有效。**

### Plan B 三条路（成本从低到高）

#### B1：拆短镜（推荐先试）

**问题**：5.5 秒长镜头 + 固定机位 = 呆
**做法**：一个 5.5 秒镜拆成 2-3 个 2-3 秒的短镜

**成本**：
- 分镜表要重写（35 镜 → 70-100 镜）
- 生成时间翻倍（但每镜更短，总时间差不多）
- **好处**：短镜天然不易「静止」，因为观众注意力集中在 2 秒内

**风险**：镜数变多 → 剪辑节奏变碎 → 可能不像动画像 PPT

#### B2：加环境大动态

**问题**：远景静止是因为环境不变
**做法**：每个镜加一个「全画面大动态」——暴雨、大雪、狂风、飞鸟群、烟雾

**成本**：改 prompt（1 小时）+ 重跑
**风险**：环境动态可能盖住人物动作，变成「风景片」

#### B3：换模型或换参数

**问题**：h3stream 的文生视频可能本身就不擅长运镜
**做法**：换 Hunyuan Video / Wan2.1 / CogVideoX

**成本**：**极高**（环境搭建 + 重新调参 + 全部重跑）
**风险**：换模型可能带来新的一批问题（画风不一致、速度更慢）

**这条不到万不得已不走。**

### 决策树

```
S16 运镜验证
├─ 有效 → 全量改 34 镜机位，重跑（第 26 节路线）
└─ 无效
   ├─ 先试 B1（拆短镜）：改 3 镜做 A/B，看观感
   │  ├─ 好 → 全量拆短镜
   │  └─ 不好 → 试 B2
   └─ B2 也不好 → 才考虑 B3（换模型，需峰哥决策）
```

### 一条纪律

**每次只试一条路，不要同时改多个变量。**

原因：E01 这轮已经证明「同时改 prompt 版本 + 机位 + 动作」会导致无法归因（S27 试了 4 次才找到「已经在场」这个关键）。

## 三十、纯文生模式下，所有「首帧逻辑」全部作废（2026-12-10 查代码确认）

### 代码事实

`chain_generate.py` 第 284-287 行：

    # 2026-12-03 峰哥决策：全部纯文生（H3_NO_FIRST_FRAME=1 时忽略所有首帧）
    if os.environ.get("H3_NO_FIRST_FRAME") == "1":
        ff = None
        why = "纯文生(无首帧·峰哥决策)"

**`H3_NO_FIRST_FRAME=1` 时 `ff` 被强制设为 `None`，之后所有依赖 `ff` 的分支都不执行。**

### 被作废的四段逻辑

| 逻辑 | 位置 | 纯文生下 |
|---|---|---|
| **末帧承接**（5 次阈值修正，60%→25%） | 第 248-264 行 | **不执行** |
| 首镜定妆照锚定 | 第 225 行 | 不执行 |
| 场景切换重锚定 | 第 228-230 行 | 不执行 |
| 景别突变重锚定 | 第 231-232 行 | 不执行 |

### 必须纠正的两个旧结论

#### ① 「末帧承接不污染」这个结论不成立（在纯文生下）

**之前的说法**：「S09 承接上游 51% 的末帧后，静止率只有 0.8%，证明承接不污染」。

**真相**：**纯文生下根本没有承接**，`ff = None`。
**S09 的 0.8% 是纯文生自己跑出来的，和承接无关。**

**要验证承接，必须先关掉 `H3_NO_FIRST_FRAME`** —— 那是另一个决策（峰哥 2026-12-03 定的纯文生），不能为了验证而改。

#### ② 那 5 次阈值修正（60%→25%）现在是死代码

代码里留着，注释写着「长版实测推翻了 60%」，但**在纯文生下永远不会执行**。

**不要因为它在那里就以为它在起作用。**

### 怎么判断当前是不是纯文生

    echo $H3_NO_FIRST_FRAME     # =1 就是纯文生
    grep 纯文生 /tmp/<日志>      # 日志里会打 纯文生(无首帧·峰哥决策)

### 通用教训

**读代码判断「某逻辑生效没有」，不能只看它写在那里，要看它的前置条件满不满足。**

这次我差点因为「代码里有末帧承接逻辑」而以为它在跑，实际上它被一个环境变量整体短路了。

**判断依据优先级：环境变量 → 分支条件 → 代码存在。**

## 三十一、改 duration 不是「剪短」，是「重拍一条」（2026-12-10 实测）

### 实验设计

想验证「缩短无台词镜时长能否治呆板」，用 S19 做单变量对照：

| 版本 | duration | 帧数 | 时长 |
|---|---|---|---|
| 旧 | 5s | 124 | 5.17s |
| 新 | 2.5s | 73 | 3.04s |

**prompt 一字不改，只改 `duration`。**

### 结果：画面完全不同

| | 旧版（5.17s） | 新版（3.04s） |
|---|---|---|
| **内容** | 灰袍弟子**正面站立**在广场 | 粉袍人物**走在走廊里** |
| 静% | 26.0 | 26.4 |
| 跳变 | 0 | 0 |
| 后半静% | 38.7 | **33.3** |
| 帧差 | 3.36 | **2.11** |

**指标一好一坏，因为根本是两条不同的视频。**

### 机制

`chain_generate.py` 的 `frames_for()` 用 `duration × 24` 算帧数，帧数变了 → **模型重新生成** → **文生视频的随机性让内容完全改变**。

**所以：**

    duration 改小 ≠ 同一个画面变短
    duration 改小 = 重新抽一次卡

### 这推翻了什么

**之前的想法**：「缩到 2.5 秒 = 呆的绝对时间减半」

**真相**：**拿到的是 26 条全新的、不可控的视频**，可能更好也可能更差，而「更好」的概率**没有任何证据支撑**。

### 正确的判断

**要「同一个画面变短」，必须用剪辑（ffmpeg 剪），不能在生成阶段改 duration。**

| 需求 | 正确做法 | 错误做法 |
|---|---|---|
| 保留好画面，剪短 | **ffmpeg 裁剪**（0 成本，画面不变） | 改 duration 重生成 |
| 重新抽卡求更好 | 改 duration 或改 prompt 重跑 | 以为在「剪短」 |

### 对 E01 的影响

**三条路全部验证或推翻：**

| 方案 | 结论 | 依据 |
|---|---|---|
| A 改机位（加运镜） | **无效** | 第 26 节，S16 三重证据 |
| B 缩时（改 duration） | **是重抽卡，不是剪辑** | 本节 S19 实测 |
| C 保持现状 | 31/35 通过 | 门禁全过 |

**在「不换模型、不改画风」的约束下，找不到「只改一件事就能不呆」的方法。**

**「呆板」的根源很可能是 h3stream 这个 4-bit 量化模型在 768×448 下的能力上限。**

## 三十二、H3 官方 prompt 格式（2026-12-10 查官方 base-en.txt 后重写）

### 官方要求的结构

```text
integrated_multimodal_description: [Shot 1] <风格>, <景别>, <主体与场景>. <动作>. <运镜>.

overall_soundscape: <环境音、动作音、非语言人声>

non_diegetic_music: <角色听不到、只有观众听到的配乐>
```

**三个字段缺一不可。** 我们此前用的是单段英文描述，一个字段都没有。

### [Shot] 标签与切镜

- **第一镜不加时间戳**：`[Shot 1] ...`
- **后续镜必须带严格递增的切镜时间**：`[Shot 2] At 00:03.500, the camera cuts to...`
- 切镜动词：`the camera cuts to` / `the shot cuts to` / `the shot transitions to` / `the shot changes to`
- **只改距离或角度时优先用运镜，不要切镜**

### 运镜的官方语法（三要素）

| 要素 | 可选值 |
|---|---|
| **Motion type** | Zoom In/Out · Push In · Pull Out · Pan Left/Right · Truck Left/Right · Tilt Up/Down · Pedestal Up/Down · Arc Shot · Tracking Shot · **Static Shot** · Shake Slightly/Strongly · POV · Roll Clockwise/Counterclockwise |
| **Amplitude** | `with small amplitude` / `with large amplitude` |
| **Speed** | `at slow speed` / `at fast speed` |

**官方原文**：运镜要写成句子内的自然英文动作，**不要堆成句尾标签**。

```text
✅ The camera pushes in with small amplitude at slow speed toward the folded letter in her hands.
❌ Medium shot of ... fixed camera, muted light.
```

**`fixed camera` 不在官方词表里**，正确写法是 `Static Shot` 或具体运镜。

### 对白格式

```text
The young woman with a quiet, breathy voice (S1) says: <d>[English] I get off at the next station.</d>
```

说话人用 `(S1)`/`(S2)` 稳定 ID，`<d>` 内只放语言标签和原文，不翻译。

### 四种任务模式

| 模式 | 含义 | 首帧指令 |
|---|---|---|
| **T2VA** | 纯文生（我们现在用的） | 无 |
| **I2VA** | 文生 + 首帧图 | `For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.` |
| **FL2VA** | 文生 + 首尾帧 | 首尾帧对齐指令 |
| **L2VA** | 文生 + 末帧 | 末帧对齐指令 |

### S16 官方格式实测结论（2026-12-10 15:34）

**把 S16 改写成官方格式后跑一次，与自创语法版对比：**

| 指标 | 自创语法版 | **官方格式版** |
|---|---|---|
| 静% | 0.0 | **3.3** |
| 跳变 | 1 | **0** |
| 帧差 | 4.16 | **2.91** |
| **画面** | 躺着，8帧构图一致 | **背对→侧脸→正面，真的转身爬起** |

**三个结论：**

**① 官方格式确实改变生成结果** —— 动作描述被更准确执行（`jerks upright` 从「没生效」变成「真的转身」）。

**② 但运镜仍然不执行** —— 8 帧里人物大小没变，`The camera pushes in with small amplitude at slow speed` 没有产生推近效果。

**③ 帧差反而降低**（4.16 → 2.91）—— 整体位移（转身）的帧间差异，比局部微动+环境抖动更小。

**所以官方格式的价值在于「结构规范让动作更准」，不在于「能实现运镜」。**

### 什么时候该用官方格式

| 场景 | 建议 |
|---|---|
| 新写 prompt | **用官方格式**（动作执行更准） |
| 需要运镜 | **不要指望**（实测无效） |
| 多镜头一镜内切换 | 用 `[Shot 2] At 00:03.500` |
| 有对白 | 用 `(S1) says: <d>[English] ...</d>` |