<h1 align="center">AmazingDraw · 提示词版（Prompt-Only Fork）</h1>

<p align="center"><b>不接 ComfyUI，只出提示词：说一句话，抽一张，拿中英双版成品 prompt</b></p>

<p align="center">
  <a href="https://github.com/zhejian1111/AmazingDraw"><img src="https://img.shields.io/badge/fork-prompt--only-6f42c1?style=flat" alt="Prompt-Only Fork"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue?style=flat" alt="License MIT"></a>
  <a href="https://github.com/AmazingDraw/AmazingDraw/releases"><img src="https://img.shields.io/badge/python-3.12-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.12"></a>
</p>

---

## 这是什么

[AmazingDraw](https://github.com/AmazingDraw/AmazingDraw) 的 **纯提示词分支**。原项目把 Card Engine 当画图前端用（写卡 → 入 ComfyUI 队列 → 出图）；这个分支把后半截砍掉，引擎只负责把「一句话需求」编译成高质量提示词，**最终交付两段可直接复制的文本：中文版 + 英文版**。

## ✂️ 相对上游的改动

| 改动 | 说明 |
| :--- | :--- |
| 🚫 移除 ComfyUI 提交层 | 删除 `scripts/gpu-pipeline/`、`card_engine_core/gpu-pipeline/`、全部 ComfyUI 工作流 JSON 与 `install_hints/` |
| 🚫 移除 WebUI 控制台 | 删除 `scripts/webui/`（卡片工作台 / 相册 / 队列）及其文档 |
| 🚫 移除出图子命令 | CLI `submit` / `direct` / `featured` / `rerender` / `queue` 从解释器与派发表中删除；`chain --resume` 强制 `dry_run`，只跑 render → check → autofix |
| ✅ 只留提示词链路 | `create` → `fill` → `patch` → `options` → `render` → `check` → `present` 全部可用 |
| 🚫 禁用校园场景 | `config.example.json` 中 `school_scenes.enabled=false`、`scene_library_weights.school_scenes=0`；相关模板行同步清理，`--scene 校园/教室/学校` 不再命中任何条目 |
| 📄 双语交付 | `SKILL.md` 规定每次抽卡必须输出中文提示词 + 英文提示词两个独立代码框 |

## 📦 安装

```bash
git clone https://github.com/zhejian1111/AmazingDraw.git amazing-draw
cd amazing-draw
```

原生内核（`card_engine_core/native/*.pyd` / `*.so`）与 `assets.bin` 属于发行物，不进 Git。取内核有两种方式：

1. 从 [上游 Releases](https://github.com/AmazingDraw/AmazingDraw/releases) 下载对应的 `AmazingDraw-{darwin,windows}-cp312.zip`，把其中的 `card_engine_core/native/` 与 `assets.bin` 覆盖到本仓库同路径；
2. 或者直接运行本仓库保留的 `install.sh`（Windows 双击 `install.bat`），它会自动拉取匹配的发行内核。

要求 **Python 3.12**（Windows 用 `py -3.12`）。无需 ComfyUI，无需 WebUI。

```bash
cd <skill 根>
python3 scripts/card-engine/card_cli.py --help
```

首次运行会在 `~/.amazingdraw/config.json` 生成运行期配置（种子来自 `config.example.json`，校园库已禁用）。

## 🎬 用法

把整个目录交给任意支持 Skill 的 Agent（Cherry Studio / Cursor / dsh / Devin 等），然后：

```
你   ：「夜里便利店，女店员，半遮，抽一张」
引擎 ：抽场景 → 体型盲盒 → AI 导演填槽 → render → check
交付 ：中文提示词（代码框）+ 英文提示词（代码框）
```

手动 CLI：

```bash
python3 scripts/card-engine/card_cli.py chain  --count 3 --user-input "随机三张"
python3 scripts/card-engine/card_cli.py fill   --card <id> --json-file fill.json
python3 scripts/card-engine/card_cli.py render --card <id>
python3 scripts/card-engine/card_cli.py check  --card <id>
python3 scripts/card-engine/card_cli.py search --scene 走廊
```

交付时英文提示词取卡片 JSON 的 `_private.render_prompt`（体型盲盒已展开为明文）。

## 🎚 场景库

可用：`general_scenes`（日常）、`medical_scenes`、`workplace_scenes`、`sm_scenes`、`special_scenes`、`ancient_scenes`、`perspective_scenes`（视角，默认权重 0）。

已禁用：`school_scenes`。若要恢复，编辑 `~/.amazingdraw/config.json`：

```json
"scene_registry": { "libraries": { "school_scenes": { "enabled": true } } },
"scene_library_weights": { "school_scenes": 5 }
```

少数带 `school-*` 标记的条目仍可被显式 label 命中，用净化工具改写为自由场景：

```bash
python3 scripts/card-engine/scene_decontam.py --card <id> --dry-run
python3 scripts/card-engine/scene_decontam.py --card <id>
```

## 📚 文档

- `SKILL.md` —— Agent 执行契约（提示词模式 + 双语交付）
- `scripts/card-engine/scene_decontam.py` —— 校园语义净化工具
- `doc/webui/CARD_ENGINE_COMMANDS.md` —— CLI 速查
- `doc/cli/DRAW_GUIDE.md` —— 常规模式交互
- `doc/cli/CHECK_PITFALLS.md` —— 高频避坑
- `doc/webui/CONFIG_GUIDE.md` —— 配置项

## 🙏 上游

全部引擎与词库版权属 [AmazingDraw](https://github.com/AmazingDraw/AmazingDraw)（MIT）。本仓库仅做「只出提示词 + 无校园场景」的裁剪，不改动核心算法。