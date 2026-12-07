---
name: amazing-draw
description: >
  ComfyUI 抽卡引擎（提示词模式）：场景选型、人物建模、AI 导演填槽到渲染，
  只产出「中文 + 英文」双版可直接复制的完整提示词。不启动、不提交 ComfyUI / WebUI，场景库已剔除校园场景。
category: image
triggers:
  - 抽卡
  - 连抽
  - 分镜
  - storyboard
  - 画图
  - 生图
  - draw
  - comfyui
  - amazing draw
  - webui
---
# ComfyUI 抽卡控制台 · 提示词模式 (Card Engine Prompt-Only)

本 skill 把 **Card Engine** 当作「提示词工厂」使用：AI 导演决策 → 引擎填槽 → 渲染出成品提示词，**最终只交付中英文两版提示词文本**，由主人自行粘贴到任意绘图工具。

> 🚫 **本分支已被裁剪为纯提示词版**
>
> 1. **不启动 / 不提交**：ComfyUI、WebUI 的启动脚本、GPU 队列、入队提交脚本已从仓库移除，CLI 的 `submit` / `direct` / `featured` / `rerender` / `queue` 子命令已删除；`chain --resume` 被强制为只渲染不入队。
> 2. **不产出图片**：本 skill 的任何结果都只有文字（中文提示词 + 英文提示词）。
> 3. **无校园场景**：`school_scenes` 场景库已在配置中禁用（`enabled=false`、抽样权重 `0`），抽卡不会出现校园 / 教室 / 学园祭一类场景；`--scene 校园|教室|学校` 不会命中任何条目。

> 🔒 **AI 铁律**
>
> 1. **严禁扫库**：禁止 grep / find / cat 工具输出与内部配置（角色/场景库）；场景查询只走 `card_cli.py search`；体型由盲盒全自动采样托管，严禁手写 `body_shape`。
> 2. **角色直传**：任何角色直接传 `--person`（无需搜库，库外角色可自由发挥）。
> 3. **Help 规范与按模式严格闭环**：参数与步骤以 `card_cli.py <命令> --help` 为唯一真相源，严禁跳步、合步或自创顺序。
> 4. **双语交付**：每次交付必须同时给中文版与英文版完整提示词，各自独立代码框，可直接复制。

**真相源**：`card.json` 唯一。盲盒卡（默认开启）由引擎在 `_private.body_shape` 托管体型，Agent 侧 `slots.body_shape` 固定为 `"{{BODY}}"`（多人 `"{{BODY:1}}"` 等；`--no-blind` 豁免，沿用明文）。改核心字段后须作废 render 缓存。优先级：`用户指定 > 库内命中 > 随机补全`。

---

## ⚡️ 运行环境

不需要 ComfyUI，也不需要 WebUI。只需要：

```bash
python3 --version          # 必须 3.12（Windows 用 py -3.12 或 Python312 全路径）
cd <skill 根>
python3 scripts/card-engine/card_cli.py --help
```

内核位于 `card_engine_core/native/*.pyd`（Windows）/ `*.so`（macOS），`assets.bin` 必须同树，不可拆散、不可混版。

---

## 🎯 唯一交付形态：中英双版提示词

每次抽卡走完 `create → fill → render` 后，**只输出下面两块，不做图片、不做提交、不问是否出图**：

1. **中文版提示词**：与英文槽位一一对应的完整中文画面描述（场景、体型、光影、服装、姿态、神情、镜头风格、细节瑕疵全部落到中文），放在一个代码框里。
2. **英文版提示词**：引擎渲染出的最终英文 prompt（盲盒已展开），原样放在另一个代码框里，禁止改写、扩写、删词或追加画质词。

取英文成品 prompt 的正确方式（渲染后读卡）：

```bash
python3 scripts/card-engine/card_cli.py render --card <card_id>   # 生成 _render_output.prompt / _private.render_prompt
python3 scripts/card-engine/card_cli.py check  --card <card_id>   # 双重校验
```

- `_render_output.prompt` 含 `{{BODY}}` 占位符；**交付用 `_private.render_prompt`**（体型盲盒已展开为明文）。
- 中文版由 AI 按已填槽位翻译收束，句式保持「场景 → 人物体型 → 光影 → 服装 → 姿态机位 → 神情 → 介质风格 → 细节」，词数不设上限但不得丢槽。

---

## 1. 四种模式（均为提示词产出）

> **默认模式：未指定时走 `chain`（连抽）。**
> 💡 **填槽前置**：导演心法与 12 槽分工已内嵌于填槽模板 `guidance.notes`；执行 `fill` 前请结合模板指引与 [CHECK_PITFALLS.md](doc/cli/CHECK_PITFALLS.md)（高频避坑）。

| 模式      | 入口                | 核心流程                                                                                                       | 适用     |
| :-------- | :------------------ | :------------------------------------------------------------------------------------------------------------- | :------- |
| 🚄 连抽   | `chain --count N` | 建骨架 → 逐张决策 → **一次** `fill --json-file`（勿拆 `--phase`）→ 逐张 `render` + `check` → 失败 `mend`   | 批量     |
| 🎴 常规   | `create`          | 骨架 → fill（导演含 exposure_mode + 槽位）→ 叙事升华 → `render` → `present` 交互微调                     | 精细打磨 |
| 🎞️ 分镜 | `storyboard init` | `init`（全新 / `--from-card`）→ `plan` → 用户确认 → `confirm` → `prepare-fill` → `run`（单格可 `retry`） | 连续故事 |
| 🔍 检索   | `search`          | 只用来确认库内有没有这个场景 / 角色 / 桥段，抽卡时同词传给 `create` / `chain`                              | 查库     |

---

## 2. 命令白名单

**允许**（提示词链路）：

```bash
python3 scripts/card-engine/card_cli.py create  --user-input "<要求>" [--person <角色>] [--scene <场景>]
python3 scripts/card-engine/card_cli.py chain   --count N --user-input "<要求>"
python3 scripts/card-engine/card_cli.py fill    --card <id> --json-file <f.json>
python3 scripts/card-engine/card_cli.py patch   --card <id> --direction N --targets-json '{...}'
python3 scripts/card-engine/card_cli.py options --card <id> --auto
python3 scripts/card-engine/card_cli.py render  --card <id>
python3 scripts/card-engine/card_cli.py check   --card <id>
python3 scripts/card-engine/card_cli.py present --card <id> --json
python3 scripts/card-engine/card_cli.py mend    --card <id> --set <field> --value "<值>"
python3 scripts/card-engine/card_cli.py search  --scene|--person|--trope <关键词>
python3 scripts/card-engine/card_cli.py storyboard <init|plan|confirm|prepare-fill|run|retry>
python3 scripts/card-engine/card_cli.py workflow|progress|prune|record|archive|doc|resolve
python3 scripts/card-engine/scene_decontam.py --card <id>   # 校园语义净化（见 3.1）
```

**已移除 / 不可用**（执行会直接报未知命令，不要尝试调用）：`submit`、`direct`、`featured`、`rerender`、`queue`、ComfyUI / WebUI 启停脚本。

---

## 3. 场景范围（无校园）

- 已禁用库：`school_scenes`（校园场景），配置项 `scene_registry.libraries.school_scenes.enabled=false`、`scene_library_weights.school_scenes=0`。
- 不要使用 `--scene 校园` / `学校` / `教室` / `学园祭` / `社团摊位` 这类校园指向词；这些词不会命中任何条目，会被当成库外手工场景，导致风格漂移。
- 需要「青春感」请改用非校园场景表达，例如：`公交站雨棚下`、`便利店夜班`、`公寓楼道`、`网吧包间`、`地下停车场`、`天台晾衣区`、`更衣室长凳旁`。
- 其余库照常可用：`general_scenes`（日常）、`medical_scenes`（医疗）、`workplace_scenes`（职场）、`sm_scenes`、`special_scenes`、`perspective_scenes`（视角，默认权重 0）、`ancient_scenes`（古风）。

### 3.1 校园语义净化（必做）

禁库成功不代表校园语义绝迹：少数带 `school-*` 标记的条目能被显式 label 命中。建卡后、`fill` 之前检查卡片的 `scene` 字段，命中任一即先净化：

- `scene.source_entry` 以 `school` 开头；
- `scene.tags` 含 `school` / `classroom` / `campus` / `dorm` / `student` 等；
- `scene.keywords` 出现 `school` / `classroom` / `campus` / `dorm`。

净化命令（改写 name / label / keywords / tags，清空 source_entry，转为自由场景）：

```bash
python3 scripts/card-engine/scene_decontam.py --card <card_id> --dry-run
python3 scripts/card-engine/scene_decontam.py --card <card_id>
# 需精确指定时：
python3 scripts/card-engine/scene_decontam.py --card <id> \
  --name "老公寓楼梯间" \
  --keywords "old walk-up apartment stairwell, worn concrete steps, sodium street light through a dirty window, empty landings"
```

净化后展示用场景名必须与 `scene.keywords` 语义一致（如 `老公寓楼梯间` ↔ `old walk-up apartment stairwell`）。

---

## 4. 填槽要点（12 槽）

- **必填导演**：`director.intent` / `exposure_mode` / `lighting_palette_zh` / `style_recipe_zh`；底部 `theme_zh`（4~8 字情绪短标签）/ `story_elevation_zh`（60~120 字中文电影帧叙事）。
- **核心 6 槽**：`lighting`｜`clothing`｜`pose`｜`expression_gaze`｜`style_quality`｜`makeup_hair`。
- **点缀 6 槽**（无动机留空）：`accessories`｜`imperfections`｜`tattoo`｜`props`｜`pet`｜`liquids`。
- 英文各槽总词数 240~560；`body_shape` 保持 `{{BODY}}` 不手写。
- 裸露档位遵循 `guidance.exposure_allowed_modes`，`clothing` 必须与 `director.exposure_mode` 物理一致。

---

## 5. 文档

| 文档                                                          | 用途                      |
| :------------------------------------------------------------ | :------------------------ |
| [CARD_ENGINE_COMMANDS.md](doc/webui/CARD_ENGINE_COMMANDS.md)   | CLI 速查                  |
| [DRAW_GUIDE.md](doc/cli/DRAW_GUIDE.md)                        | 常规模式交互（交互前必读） |
| [CHECK_PITFALLS.md](doc/cli/CHECK_PITFALLS.md)                | 高频避坑（fill 前必读）    |
| [CONFIG_GUIDE.md](doc/webui/CONFIG_GUIDE.md)                  | `config.json`            |

---

## 6. 维护

* **归档**：`python3 scripts/card-engine/card_cli.py archive --card <id>`，命名 `人物·场景·主题`
* **清理**：`python3 scripts/card-engine/card_cli.py prune`（默认仅预览，加 `--yes` 执行）

---

## 7. 交付模板（每次抽卡照抄）

````
🎴 抽卡完成 · <人物> · <场景> · <主题> · <尺寸>

**中文提示词**

```
<完整中文画面描述>
```

**英文提示词**

```
<完整英文 prompt，取自 _private.render_prompt>
```
````