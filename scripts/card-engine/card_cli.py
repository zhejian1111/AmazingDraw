#!/usr/bin/env python3
"""
统一 CLI 入口。

说明：
- single 独有命令：create / patch / options / present
- chain 独有命令：chain (带子选项 --resume / --count) / mend
- 共用命令：fill / render / check / submit / direct / featured / archive / record / search / progress / resolve / queue / doc / workflow

这里只合并入口层，不混淆 single / chain 的业务流程；
真实逻辑仍由 card_core.py 中各命令处理。

"""
import _path_bootstrap  # dist: native sys.path
import argparse
import sys
from pathlib import Path

from card_core import (
    CARDS_DIR,
    SLOT_RENDER_ORDER,
)
from card_config import load_validation_rules
from card_cli_commands import (
    cmd_archive,
    cmd_chain,
    cmd_check,
    cmd_create,
    cmd_direct,
    cmd_doc,
    cmd_featured,
    cmd_fill,
    cmd_mend,
    cmd_options,
    cmd_patch,
    cmd_present,
    cmd_progress,
    cmd_prune,
    cmd_queue,
    cmd_record,
    cmd_render,
    cmd_rerender,
    cmd_resolve,
    cmd_search,
    cmd_storyboard,
    cmd_submit,
    cmd_workflow,
)

SCRIPT_DIR = Path(__file__).resolve().parent
DRAW_GUIDE_PATH = SCRIPT_DIR.parent.parent / "doc" / "DRAW_GUIDE.md"

SANDBOX_RULE_TEXT = """🔒 [AI 铁律 · 严禁扫库，闭环抽卡]
严禁使用 grep / find / cat 刺探源码、内部 JSON 与历史卡片！
1. 角色直传：任何角色直接传 --person，引擎全自动识别，无需搜库；
2. 体型托管：盲盒全自动采样，严禁刺探或手写 body_shape；
3. 场景查询：只用 card_cli.py search，禁止翻看配置；
4. 闭环推进：建卡(create/chain) ➔ 读返回模板 ➔ 填槽(fill) ➔ 渲染(render) ➔ 交付中英双版提示词。"""

DOC_WARNING_TEXT = f"""
{SANDBOX_RULE_TEXT}

⚠️ [AI 必读契约]：
  导演心法与 12 槽分工已内嵌于填槽模板 guidance.notes；填槽/修改前可按需查阅（或使用 python3 card_cli.py doc <名称>）：
  1) 高频报错避坑指南: doc/cli/CHECK_PITFALLS.md
  2) 绘图修改指南: doc/cli/DRAW_GUIDE.md
"""

CHAIN_DOC_WARNING_TEXT = f"""
{SANDBOX_RULE_TEXT}

⚠️ [AI 必读契约]：
  导演心法与 12 槽分工已内嵌于批量模板 guidance.notes；填槽前可按需查阅高频避坑：
  1) 高频报错避坑指南: doc/cli/CHECK_PITFALLS.md
"""


# ── single-only commands ──────────────────────────────────────────────────────
SINGLE_COMMANDS = {
    "create", "patch", "options", "present", "featured", "direct",
}

# ── chain-only commands ───────────────────────────────────────────────────────
def _get_aspect_help_text():
    from card_config import load_system_config, load_workflow_config, resolve_aspect_presets
    cfg = load_system_config()
    aspect = resolve_aspect_presets(load_workflow_config(), cfg)
    v_w, v_h = aspect["portrait"]
    h_w, h_h = aspect["landscape"]
    sq_w, sq_h = aspect["square"]
    return (
        f"常用画幅预设(当前默认工作流)：portrait={v_w}x{v_h} "
        f"landscape={h_w}x{h_h} square={sq_w}x{sq_h}"
    )

CHAIN_COMMANDS = {"chain"}
STORYBOARD_COMMANDS = {"storyboard"}

# ── shared commands ───────────────────────────────────────────────────────────
SHARED_COMMANDS = {
    "fill", "render", "check", "archive", "record",
    "search", "progress", "resolve", "doc", "mend", "workflow",
    "prune",
}


# ── parser builders: shared ───────────────────────────────────────────────────
def add_shared_parsers(sub):
    """共用命令：single / chain 都可复用。"""
    sub.add_parser("progress", help="查看当前进度/健康状态")
    c_workflow = sub.add_parser(
        "workflow",
        help="查询或切换默认抽卡工作流（zi = Z-Image，krea = Krea2 Turbo，moss = MOSS Image）",
    )
    c_workflow.add_argument(
        "--set",
        default="",
        help="切换默认工作流：zi / krea / moody_moss（也可写 moody_zib_zit / krea2_turbo）。省略则只查询。",
    )
    c_prune = sub.add_parser(
        "prune",
        help="一键扫描/清理孤儿卡、失败残留与过期废单（默认仅预览，加 --yes 执行删除）",
    )
    c_prune.add_argument("--yes", action="store_true", help="确认执行删除（不传则仅预览清单）")
    c_prune.add_argument("--stale-hours", type=int, default=24, help="无图 queued/submitted 判定为过期废单的小时阈值（默认 24）")
    c_prune.add_argument("--include-drafts", action="store_true", help="同时清理超过 --draft-days 天的未渲染草稿（默认不碰草稿）")
    c_prune.add_argument("--draft-days", type=int, default=7, help="配合 --include-drafts 使用的草稿过期天数（默认 7）")
    c_doc = sub.add_parser("doc", help="查阅避坑、绘图、命令速查或配置文档")
    c_doc.add_argument(
        "name",
        nargs="?",
        default="pitfalls",
        help="文档类型：pitfalls / draw / commands / config（默认 pitfalls）；也接受 doc 下的文件名或路径（如 CHECK_PITFALLS.md）",
    )

    c_search = sub.add_parser(
        "search",
        help="查地点 / 主题 / 视角 / 角色 / 特色桥段；主题与完整视角词原样交给 create/chain 即整池随机",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
search 只确认库内有没有。抽卡把同一词传 create/chain --scene。禁止 grep JSON。

  地点  --scene 走廊       钉死命中的 label
  主题  --scene 日常       随机整库（医疗/职场/SM/古风/特殊 同理；无校园库）
  视角  --scene 颜射视角   随机该视角池（必须完整词；特殊视角=视角库全盲盒）
  桥段  --trope 深喉|鱼眼
        深喉：说明、触发词与两档机位；抽卡 --trope 深喉[:机位][:深度]，深度=全插/半插（全入/半入同义）
        鱼眼：--trope 鱼眼
  角色  --person 护士      只看 Y·V·U·L；抽卡角色仍直接 --person
  未命中                   原词照传：场景 → manual-custom（fill 必写英文 scene.keywords）；角色直接 --person
"""
    )
    c_search.add_argument(
        "--scene",
        help="地点列出 label；主题词或完整视角词列出对应池。抽卡原词给 create/chain 即整池随机。",
    )
    c_search.add_argument("--person", help="按关键字搜索角色库/身份库 (如 '护士', '女大学生', 'ol')；仅展示四轴粗标签(Y·V·U·L)，不暴露真实体型文本")
    c_search.add_argument("--trope", dest="trope", help="查询特色桥段说明与触发词 (如 '深喉', '鱼眼', '第一人称', '第三人称', '桥段')")

    c_resolve = sub.add_parser("resolve", help="resolver 联合解析，输出 fill-ready 字段")
    c_resolve.add_argument("--scene-library", default="general_scenes", help="场景库名")
    c_resolve.add_argument("--scene-id", default="", help="指定场景 id（精确查找）")
    c_resolve.add_argument("--include-tags", default="", help="必须包含的 tags")
    c_resolve.add_argument("--exclude-tags", default="", help="排除的 tags")
    c_resolve.add_argument("--exposure-focus", default="auto", help="裸露模式 upper/lower/both/half_nude/half_covered/none/auto")
    c_resolve.add_argument("--mood", default="", help="情绪关键词")

    # ── mend: 连抽手动修复 ──
    c_mend = sub.add_parser(
        "mend",
        help="连抽模式手动修复：单卡单字段修改 + 自动 recheck",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
🔧 连抽手动修复 (Manual Fix):
  - 修改字段：python3 card_cli.py mend --card <id> --set slots.clothing --value "xxx"
  - 预览修改：python3 card_cli.py mend --card <id> --set slots.clothing --value "xxx" --dry-run
  - 读取当前值：python3 card_cli.py mend --card <id> --get slots.clothing
  - 重抽体型：python3 card_cli.py mend --card <id> --reroll-body
  - 撤销上一步：python3 card_cli.py mend --card <id> --undo
  - 查看历史：python3 card_cli.py mend --card <id> --history
"""
    )
    c_mend.add_argument("--card", required=True, help="卡片 ID")
    c_mend.add_argument("--set", dest="field", help="字段路径，如 slots.clothing")
    c_mend.add_argument("--value", help="新值")
    c_mend.add_argument("--get", dest="get_field", help="读取字段当前值")
    c_mend.add_argument("--reroll-body", nargs="?", const="all", default=None, help="重抽当前盲盒卡的四轴体型：单人卡直接传，多人卡可指定 1, 2, ... 或 all（默认 all）")
    c_mend.add_argument("--stage", dest="stage", help="重抽体型时显式指定角色阶段 Y1~Y5（单人传如 'Y2'，多人重抽全部可传如 'Y5,Y2'）")
    c_mend.add_argument("--undo", action="store_true", help="撤销上一步修改")
    c_mend.add_argument("--history", action="store_true", help="查看最近修改记录")
    c_mend.add_argument("--dry-run", action="store_true", help="预览 diff，不写入")



def _configure_stdio() -> None:
    """Windows consoles often stay on GBK; help text may contain emoji."""
    if sys.platform != "win32":
        return
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


_configure_stdio()

PRIORITY_RULE_TEXT = f"""{SANDBOX_RULE_TEXT}

[!] 优先级规则：用户指定 > 库内命中 > 随机补全
* 基础属性（身份 / 体型 / 明星 / 场景 / 主题 / 视角 / 比例等）：用户指定则锁定（优先使用库项），未指定才随机。
* 角色全兼容（--person）：支持【明星中文名】、素人【库内预设】（如 护士/OL/女大学生/孕妇）与【库外自由身份】（如 暗房冲洗师/机车女/茶道师 等任意具体角色，直接原样传入，引擎自动走自由体型盲盒）。严禁使用通用词「素人」。"""

SCENE_ARG_HELP = (
    "地点钉死该条；主题词（医疗/职场/SM/日常/古风/特殊）随机整库；"
    "完整视角词（颜射视角等）随机该池；特殊视角=视角库全盲盒。"
    "短词「颜射」「后入」不进池。库外描述→manual-custom。"
)

TROPE_ARG_HELP = (
    "指定特色桥段。不带值：全部桥段随机。"
    "带值：深喉 / 深喉:第一人称 / 深喉:第一人称:全插 / 深喉:半插（全入/半入同义；深度锁死，其余轴仍随机）；"
    "鱼眼；"
    "偷拍 / 偷拍[:低位|中位|高位][:单侧|双侧|竖缝|门缝]。"
)

PERSPECTIVE_TIPS_TEXT = """[tip] 技巧：自带视角特定场景精准命中（视角场景免疫外部裸露指令，只认自身允许的裸露档位）
在 --scene 中包含以下关键词，可直接抽中全库原生视角特定机位：
  --scene "颜射视角"  -> 命中：诊室医生椅旁(颜射视角)、浴室镜前(颜射视角)等
  --scene "后入视角"  -> 命中：器材室软垫(后入视角)、更衣室长凳旁(后入视角)等
  --scene "丝袜视角"  -> 命中：闺房床沿(丝袜视角)、浴室地砖(丝袜视角)等
  --scene "偷拍视角"  -> 命中：车厢座下(偷拍视角)、隔间蹲位(偷拍视角)等"""

CREATE_EPILOG = f"""
{DOC_WARNING_TEXT}

常规单卡交互流 (Normal Mode Workflow):
  R1. create --user-input "用户原始要求"  -> 创建卡面骨架（--user-input 必传；--person 支持明星中文名、库内预设或库外自由身份如「暗房女冲洗师」；素人卡默认开启四轴体型盲盒：单人 {{{{BODY}}}} / 多人 {{{{BODY:1}}}} 等）
  R2. 导演决策            -> AI 先深读骨架信息（含四轴档位 Y·V·U·L），再做中文导演构思（intent / 光影 / 风格基调）
  R3. fill→options→描述  -> 先 fill 导演/槽位（勿填 body_shape，由引擎盲盒托管）；再 options --auto 抽动态方向；再为 2–8/9 写 direction_descriptions（见 options --help）
  R4. 渲染与展示          -> render → present --json 取结构化数据，AI 严格按 DRAW_GUIDE.md 格式输出
  R5. 交互修改循环        -> 依据用户指令进行 AI 动作响应（注：精修中统一使用 text_template 输出选项，出图时才使用 compact_template）：
      * 说「画」或「1」      => 输出中英双版提示词（使用 compact_template 终结展示，不入队）
      * 说「数字 2-8 / 9」   => 2-8 动态方向或 9 纹身固定位应用修改，随后 options --auto 轮转动态位并重新设计选项（使用 text_template）
      * 说「修改内容+数字」  => 先按文字优化，再应用数字方向并 options 轮转重新设计（使用 text_template）
      * 说「6」              => 检查：脚本检查 → AI检查 → 输出修正提示词
      * 说「61」             => 一键生成：检查 → 阻断则修正 / 全通则自动画
      * 数字组合 (如 27961) => Agent 按位多次 --direction 并轮转（使用 text_template，除非含1则提交；不要把原话丢给 patch --user-input）
      * 说「换」或「0」      => 随机换全新场景重抽（使用 text_template）
  R6. 提示词交付          -> render -> check -> 输出中文 + 英文双版完整提示词（本分支不入 GPU 队列）

🎬 导演摘要（常规模式 present 顶部摘要）：
  - summary_display 由 theme_zh、人物及 director 各中文短标签组成，排除标点后总纯字数 ≤36 字。
  - theme_zh 填 4~8 字情绪主题短标签；style_recipe_zh / lighting_palette_zh 各填 4~8 字，严禁长句。

"""


CHAIN_EPILOG = f"""
{CHAIN_DOC_WARNING_TEXT}

批量连抽导演流 (Chain Mode Workflow):
  C1. chain --count N --user-input "用户原始要求"  -> 创建 N 张卡骨架并返回 card_id与模板路径（可选传 --person/--scene；素人卡默认开启四轴体型盲盒：单人 {{{{BODY}}}} / 多人 {{{{BODY:1}}}} 等；--user-input 必传，落卡供约束解析）
  C2. 逐张决策             -> AI 先深读骨架与模板中的四轴档位 Y·V·U·L，再逐张做中文导演构思（intent / 光影 / 风格基调）
  C3. 逐张一次 fill        -> 每张卡只用一次 fill（勿拆 --phase）：--json-file / --json 一次写齐 director+slots+elevation+theme_zh（勿填 body_shape，由引擎盲盒托管）
  C4. 逐张渲染交付        -> python3 card_cli.py render --card <card_id> && python3 card_cli.py check --card <card_id>，然后交付中英双版提示词
  C5. 修复 mend           -> check 失败时: python3 card_cli.py mend --card <id> --set <field> --value "<新值>"（如需更换盲盒体型用 --reroll-body），再重新 render
  * 注：连抽模式为全自动连跑，中途不要停下来等待或询问指令。
  * 注：--phase 仅常规模式用；连抽一次 fill 完成，勿拆三次。
"""


def add_single_parsers(sub):
    """单卡模式独有命令。"""
    aspect_help = _get_aspect_help_text()

    c_create = sub.add_parser(
        "create",
        help="创建新卡面骨架",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=CREATE_EPILOG
    )
    c_create.add_argument("--mode", choices=["celebrity", "amateur"], default="amateur", help="默认为素人模式 amateur，没有明确要求禁止使用 celebrity 明星模式")
    c_create.add_argument("--scene", help=SCENE_ARG_HELP)
    c_create.add_argument("--person", help="指定人物：明星中文名（celebrity 模式）/ 素人库内预设（如 护士/OL/女大学生/孕妇）/ 库外自由身份（如 暗房冲洗师/机车女/茶道师，原样传入即可，引擎自动走自由体型盲盒）。注意：严禁使用通用词「素人」，必须具体到职业/身份。")
    c_create.add_argument("--workflow", help="指定 workflow config")
    c_create.add_argument("--size", help="画幅，如 768x1024（优先级高于 --aspect）")
    c_create.add_argument("--aspect", choices=["portrait", "landscape", "square"], help=aspect_help)
    c_create.add_argument("--seed", type=int, help="固定 seed")
    c_create.add_argument("--profile", default="default", help="预设配置名（见 amateurs.json profiles；默认根据身份或体型偏好自动匹配，未指定才随机）")
    c_create.add_argument("--user-input", help="用户原始要求（运行时强制必传，落卡供约束解析；不传则报错）")
    c_create.add_argument("--bundle", nargs="?", const="auto", default=None, metavar="SECTIONS", help="覆盖场景自动词库。默认按场景标签自动挂 1 条可选提示词。不带值：按当前场景扩一圈相关章节；带值：同 template_bundle.py --sections")
    c_create.add_argument("--no-bundle", action="store_true", dest="no_bundle", help="关闭场景自动词库（也不加载 --bundle）")
    c_create.add_argument("--no-blind", action="store_true", help="关闭体型盲盒（降级为传统明文 slots.body_shape）")
    c_create.add_argument("--stage", dest="stage", help="显式指定角色阶段 Y1~Y5（多人卡支持逗号分隔如 'Y5,Y2'）")
    c_create.add_argument(
        "--trope",
        dest="trope",
        nargs="?",
        const="*",
        default=None,
        help=TROPE_ARG_HELP,
    )

    FILL_EPILOG = """
📦 体型盲盒规则（默认开启）：
  - 素人卡（单人与多人）默认启用四轴体型盲盒：slots.body_shape 由引擎托管为占位符（单人 "{{BODY}}"、多人 "{{BODY:1}}" 等）；躯体体型、胸型尺寸、私密特征与基础肤色均由引擎自动填充，AI 仅需参考骨架/模板中的四轴档位（阶段 Y · 身材 V · 奶量 U · 私密 L）专注构思其他槽位。
"""
    c_fill = sub.add_parser(
        "fill",
        help="填充卡面槽位",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=FILL_EPILOG,
    )
    c_fill.add_argument("--card", required=True, help="卡面 ID")
    c_fill.add_argument("--json", dest="json_text", default=None,
                        help="结构化 fill JSON 字符串。包含 director、slots、elevation 等全量定义（单卡主力）。")
    c_fill.add_argument("--json-file", dest="json_file", help="结构化 fill JSON 文件路径（连抽/批量主力）。")
    c_fill.add_argument("--phase", choices=["director", "slots", "elevation"], default=None,
                        help="可选分阶段填（常规模式精细打磨）。连抽请勿使用：一次 --json/--json-file 写齐即可")
    c_fill.add_argument("--theme-zh", dest="theme_zh", default=None, help="顶部展示用的中文主题短标签（可选）")
    # 门禁真会因为长度/语种打回，help 里写清楚校验规则
    _vr = load_validation_rules()
    _story_zh_help = (
        f"中文叙事（可选覆盖，门禁校验：必须为中文，长度 {_vr['min_story_chars']}-{_vr['max_story_chars']} 字，"
        f"容错区间 {_vr['min_story_tolerance']}-{_vr['max_story_tolerance']} 字）"
    )
    c_fill.add_argument("--story-elevation-zh", dest="story_elevation_zh", default=None, help=_story_zh_help)
    c_fill.add_argument("--story-elevation-file", dest="story_elevation_file", default=None,
                        help="从文件读取中文叙事写入 story_elevation_zh（可选）")

    # 历史散装参数（底层保留兼容，但在 --help 视图中静默隐藏，避免干扰 AI）
    for slot in SLOT_RENDER_ORDER:
        c_fill.add_argument(f"--{slot.replace('_', '-')}", dest=slot, default=None, help=argparse.SUPPRESS)
    for d in [
        "intent", "exposure_mode", "half_nude_region", "style_recipe", "lighting_palette",
        "pose_direction", "makeup_direction", "expression_gaze",
        "focus_detail", "story_elevation",
    ]:
        c_fill.add_argument(f"--dir-{d.replace('_', '-')}", dest=f"dir_{d}", default=None, help=argparse.SUPPRESS)
    for d_zh in [
        "intent_zh", "pose_direction_zh", "makeup_direction_zh",
        "expression_gaze_zh", "focus_detail_zh",
    ]:
        c_fill.add_argument(f"--dir-{d_zh.replace('_', '-')}", dest=f"dir_{d_zh}", default=None, help=argparse.SUPPRESS)
    c_fill.add_argument("--lighting-palette-zh", dest="lighting_palette_zh", default=None, help=argparse.SUPPRESS)
    c_fill.add_argument("--style-recipe-zh", dest="style_recipe_zh", default=None, help=argparse.SUPPRESS)

    c_patch = sub.add_parser("patch", help="局部修改卡面")
    c_patch.add_argument("--card", required=True)
    c_patch.add_argument("--direction", help="方向编号 0/1/6/9 或动态位 2/3/4/5/7/8")
    c_patch.add_argument("--user-input", help="记录文字意图 / 裸露指令；不解析数字方向（方向请用 --direction）")
    c_patch.add_argument("--set", help="字段路径如 slots.tattoo")
    c_patch.add_argument("--value", help="修改值（同值写入所有 target）")
    c_patch.add_argument("--intent", help="修改意图描述")
    c_patch.add_argument(
        "--targets-json",
        help=(
            "按 target 分别赋值；「裸露」方向必须同时提供 "
            "slots.clothing 与 director.exposure_mode"
        ),
    )
    c_patch.add_argument("--targets-file", help="按 target 分别赋值的 JSON 文件")

    OPTIONS_EPILOG = """
[AI 必须执行] options --auto 之后的强制步骤：

--auto 只完成动态方向抽签（随机决定 2,3,4,5,7,8 填哪些方向，9 纹身固定保留），不会写描述内容。
AI 必须在 --auto 之后立刻为每个动态方向（2/3/4/5/7/8）补写具体中文改法描述：

  card_cli.py patch --card <id> --set direction_descriptions.N --value "<具体中文改法>"

描述要求（对标 DRAW_GUIDE.md 选项示例）：
  ✅ 正确: "从四分之三背身回眸改成被堵在走廊死角的全正面，双手慌乱护着胸口，书包带滑到肘部，身体紧贴墙壁退无可退"
  ❌ 错误: "调整姿势" / "修改姿势" / 任何通用占位词

方向 9（纹身）的必须步骤：
  → 必须为方向 9（纹身）设计具体的修改方案（严禁偷懒使用“已有纹身/保持现状/重新设计”等占位词）。
  → 如果是首次生成：先运行词库工具设计具体图案，填入 slots 并更新方向 9 描述：
    # cwd=skill 根：scripts/card-engine/...；cwd=scripts/card-engine：template_bundle.py
    python3 scripts/card-engine/template_bundle.py --sections "tattoo:图案速查|皮肤融合|锁定表" --sample 10
    card_cli.py fill --card <id> --tattoo "<英文具体纹身描述>"
    card_cli.py patch --card <id> --set direction_descriptions.9 --value "<具体中文描述（如：在锁骨下方设计一个极简的黑线描小蝴蝶纹身，翅膀边缘带着微红，汗湿后显得特别妖艳）>"
  → 如果是多轮交互：必须基于当前纹身，设计具体的替换/改变建议：
    card_cli.py patch --card <id> --set direction_descriptions.9 --value "从[当前图案]换成[具体新图案、位置、颜色、风格]"
"""
    c_options = sub.add_parser(
        "options",
        help="写入当前卡动态 option_map",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=OPTIONS_EPILOG,
    )
    c_options.add_argument("--card", required=True)
    c_options.add_argument("--file", help="JSON 文件路径")
    c_options.add_argument("--json", help="JSON 字符串")
    c_options.add_argument("--auto", action="store_true", help="从 18 方向池随机抽 6 个，自动生成 option_map")

    c_render = sub.add_parser("render", help="渲染卡面 → prompt/caption")
    c_render.add_argument("--card", required=True)

    c_check = sub.add_parser("check", help="双重校验卡面")
    c_check.add_argument("--card", required=True)

    c_record = sub.add_parser("record", help="保存抽卡记录")
    c_record.add_argument("--card", required=True)
    c_record.add_argument("--user-input", help="用户原始输入 / 组合指令")

    c_archive = sub.add_parser("archive", help="选择性存档到 Obsidian 灵感库")
    c_archive.add_argument("--card", required=True)

    PRESENT_EPILOG = """
[AI 操作规范] present 命令的正确使用方式：

首次展示 (R4):
  card_cli.py present --card <id> --json
  -> 输出结构化 JSON，AI 按以下字段处理：

  text_template    : 已拼装好的完整展示文本（含 __dirtytalk__ 占位、🎬摘要、
                     代码块、分割线、所有引用选项）。
                     AI 只需将 __dirtytalk__ 替换为自己写的中文撩人台词，原样输出。
                     在微调精修交互中，必须一直使用该模板输出选项列表，严禁截断。
                     🎬 摘要行排除标点后纯字数 ≤36（fill 时把 theme_zh 与各 *_zh 写成短标签）。

  compact_template : 终结交付时用（撩人台词+摘要+prompt，不含选项）。
                     只有主人发送「画/1/61」正式提交生图时，才使用该模板输出给主人。

  options[N]       : 每个方向包含：
                     - display        展示给主人的中文标签（直接体现在 text_template 里）
                     - description    AI 之前写下的改法意图（本次修改主目标）
                     - targets        本次 patch 要修改的字段路径列表
                     - current_values 各 target 字段的当前英文值

  interaction_guide.how_to_patch   : AI 收到数字 N 时的完整执行流程，含双场景示例。
  interaction_guide.tattoo_workflow: 选项 9 的专属强制执行链路（mandatory=true）。

主人发送数字 2-8（patch 方向）或口头指令后 (R5 交互循环):

  Step 1 - 读 options[N].description/current_values 了解本次修改意图与当前英文值
  Step 2 - 生成英文新值（写进 targets-json）与中文改法描述（写进 direction_descriptions[N]）
           若 options[N].meaning=裸露，director.exposure_mode 必须写 upper/lower/both/half_nude/half_covered/none，
           并与 slots.clothing 的新值一致。
  Step 3 - 执行内容 patch（通过 --targets-json 传入）：
    card_cli.py patch --card <id> --direction N --targets-json '{"<target字段>": "<AI生成的英文新值>", ...}'
  Step 4 - 触发类别轮转：
    card_cli.py options --card <id> --auto
  Step 5 - 重新设计所有新维度的修改建议与新纹身描述（重中之重）：
    · 根据 Step 4 轮转出的新维度，结合当前卡片最新状态，设计全新的选项 2-8 修改建议以及选项 9（纹身，结合情境重新设计）的中文描述。
    · 一键写入最新的 direction_descriptions 字段中：
      card_cli.py fill --card <id> --json '{"direction_descriptions": {"2": "<新建议2>", "3": "<新建议3>", "4": "<新建议4>", "5": "<新建议5>", "7": "<新建议7>", "8": "<新建议8>", "9": "<新纹身建议9>"}}'
  Step 6 - render 重新编译:  card_cli.py render --card <id>
  Step 7 - 读新JSON:        card_cli.py present --card <id> --json
  Step 8 - 输出:            用新的 text_template，替换 __dirtytalk__ 后直接输出给主人。

  注：数字+主人详细描述（如 "2 姿势改成跪在地毯上，双手撑住椅子扶手，头发凌乱
      披下来挡住脸，只从侧面能看到乳房垂下的弧度"）：
      主人的中文描述直接作为 Step 2 的核心约束，等长转译写入 targets-json。

主人发送数字 9（纹身）后 — 必须执行，严禁跳过:

  Step 1 - 加载纹身词库（cwd=skill 根用下方路径；cwd=scripts/card-engine 则直接用 template_bundle.py）:
    python3 scripts/card-engine/template_bundle.py --sections "tattoo:图案速查|皮肤融合|锁定表" --sample 10
  Step 2 - 设计纹身:    根据词库返回内容，结合 context.person 和 context.scene，用英文设计纹身（图案/位置/颜色/风格）
  Step 3 - 写入 slot:   card_cli.py fill --card <id> --tattoo "<英文纹身描述>"
  Step 4 - 更新描述:    card_cli.py patch --card <id> --set direction_descriptions.9 --value "<中文：图案+位置+颜色+风格>"
"""
    c_present = sub.add_parser(
        "present",
        help="展示模板生成器（常规模式 R4）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=PRESENT_EPILOG,
    )
    c_present.add_argument("--card", required=True)
    c_present.add_argument("--json", action="store_true", help="输出结构化 JSON（含 text_template / compact_template / interaction_guide）")
    c_present.add_argument("--reply-id", type=int, default=None, help="写入 delivery.reply_id")
    c_present.add_argument("--compact", action="store_true", help="修改后重展示：只输出完整上半段（撩人台词+摘要+prompt），不含选项")


# ── parser builders: chain-only ───────────────────────────────────────────────
def add_chain_parsers(sub):
    """连抽模式独有命令。"""
    aspect_help = _get_aspect_help_text()

    c_chain = sub.add_parser(
        "chain",
        help="连抽模式：创建卡骨架 / resume 已 fill 的卡",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=CHAIN_EPILOG
    )
    c_chain.add_argument("--mode", choices=["celebrity", "amateur"], default="amateur", help="模式（默认为素人模式 amateur，没有明确要求禁止使用 celebrity 明星模式）")
    c_chain.add_argument("--scene", help="（可选）" + SCENE_ARG_HELP)
    c_chain.add_argument("--person", help="指定人物（可选）：明星中文名（celebrity 模式）/ 素人库内预设（如 护士/OL/女大学生/孕妇）/ 库外自由身份（如 暗房冲洗师/机车女/茶道师，原样传入即可，引擎自动走自由体型盲盒）。注意：严禁使用通用词「素人」，必须具体到职业/身份。")
    c_chain.add_argument("--profile", default="default", help="指定体型预设（可选，见 amateurs.json profiles，如 nurse-milk / college-sweet；默认根据身份或体型偏好自动匹配，未指定才在该身份组内随机）")
    c_chain.add_argument("--count", type=int, default=1, help="创建卡数量（默认模式）")
    c_chain.add_argument("--resume", metavar="CARD_ID", help="已 fill 的卡 ID，直接走 render→check→autofix→submit")
    c_chain.add_argument("--dry-run", action="store_true", help="配合 --resume 使用：仅跑 render→check→autofix 全流程校验，不提交 GPU 队列（测试/审查用）")

    c_chain.add_argument("--user-input", help="用户原始要求（运行时强制必传，落卡供约束解析；chain --resume 豁免；不传则报错）")
    c_chain.add_argument("--bundle", nargs="?", const="auto", default=None, metavar="SECTIONS", help="覆盖场景自动词库。默认按场景标签自动挂 1 条可选提示词。不带值：按当前场景扩一圈相关章节；带值：同 template_bundle.py --sections")
    c_chain.add_argument("--no-bundle", action="store_true", dest="no_bundle", help="关闭场景自动词库")
    c_chain.add_argument("--no-blind", action="store_true", help="关闭体型盲盒（降级为传统明文 slots.body_shape）")
    c_chain.add_argument("--stage", dest="stage", help="显式指定角色阶段 Y1~Y5（多人卡支持逗号分隔如 'Y5,Y2'）")
    c_chain.add_argument(
        "--trope",
        dest="trope",
        nargs="?",
        const="*",
        default=None,
        help=TROPE_ARG_HELP,
    )


# ── parser builders: storyboard ───────────────────────────────────────────────
def add_storyboard_parsers(sub):
    """第五种顶层模式：分镜模式（Storyboard Mode）。"""
    c_sb = sub.add_parser(
        "storyboard",
        help="分镜模式（第五种模式）：锁定场景/角色/种子/光影，3/6/9 格连续讲完一个故事，先确认再出图",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sb_sub = c_sb.add_subparsers(dest="sb_action", required=True)

    sb_init = sb_sub.add_parser("init", help="初始化分镜（全新起盘或从旧卡提取锚点；旧卡仅作参考，不占第 1 格）")
    sb_init.add_argument("--from-card", dest="from_card", help="（可选）从已有旧卡提取绑定锚点（不占第 1 格），支持传 card_id 或展示标题（如 人物 · 场景 · 主题）")
    sb_init.add_argument("--frames", type=int, choices=[3, 6, 9], default=3, help="分镜总格数：3 / 6 / 9（默认 3）")
    sb_init.add_argument("--user-input", dest="user_input", default="", help="用户原始故事/风格要求")
    sb_init.add_argument("--title", default="", help="分镜故事总标题（中文）")
    sb_init.add_argument("--seed", type=int, default=None, help="（可选）显式指定锁定 seed")
    sb_init.add_argument("--lock-strategy", dest="lock_strategy", default="face_lock", help="锁脸策略：face_lock（默认，后处理锁脸 + 逐格 +0/+1/… seed 偏移）/ lora_lock（明星模式锁 LoRA、每格自动换种子）")
    sb_init.add_argument("--base-outfit", dest="base_outfit", default=None, help="（可选）覆盖全组基准服装英文描述")
    # 全新起盘透传参数
    sb_init.add_argument("--mode", choices=["celebrity", "amateur"], default="amateur", help="全新起盘模式（默认 amateur）")
    sb_init.add_argument("--scene", help="（可选，全新起盘）指定场景")
    sb_init.add_argument("--person", help="（可选，全新起盘）指定人物/角色")
    sb_init.add_argument("--profile", default="default", help="（可选，全新起盘）指定体型预设")
    sb_init.add_argument("--workflow", default=None, help="（可选，全新起盘）指定工作流")
    sb_init.add_argument("--aspect", default=None, help="（可选，全新起盘）画幅预设 2:3 / 3:2 / 1:1")
    sb_init.add_argument("--width", type=int, default=None, help="（可选，全新起盘）显式宽度")
    sb_init.add_argument("--height", type=int, default=None, help="（可选，全新起盘）显式高度")
    sb_init.add_argument("--bundle", nargs="?", const="auto", default=None, help="（可选，全新起盘）场景词库")
    sb_init.add_argument("--no-bundle", action="store_true", dest="no_bundle", help="关闭场景自动词库")
    sb_init.add_argument("--no-blind", action="store_true", dest="no_blind", help="关闭体型盲盒")
    sb_init.add_argument("--stage", dest="stage", default=None, help="显式指定角色阶段 Y1~Y5")
    sb_init.add_argument("--trope", dest="trope", nargs="?", const="*", default=None, help=TROPE_ARG_HELP)

    sb_plan = sb_sub.add_parser("plan", help="写入 N 格分镜大纲并输出强制确认表（进入 awaiting_confirm）")
    sb_plan.add_argument("--id", required=True, help="storyboard_id")
    sb_plan.add_argument("--plan-file", dest="plan_file", help="分镜大纲 JSON 文件路径")
    sb_plan.add_argument("--plan-json", dest="plan_json", help="分镜大纲 JSON 字符串")

    sb_show = sb_sub.add_parser("show", help="查看分镜确认表或原始清单")
    sb_show.add_argument("--id", required=True, help="storyboard_id")
    sb_show.add_argument("--json", action="store_true", help="输出原始 JSON")

    sb_edit = sb_sub.add_parser("edit", help="修改全局参数或单格大纲（修改后重置为 awaiting_confirm）")
    sb_edit.add_argument("--id", required=True, help="storyboard_id")
    sb_edit.add_argument("--frame", type=int, default=None, help="要修改的格号 1..N")
    sb_edit.add_argument("--patch-file", dest="patch_file", help="修改补丁 JSON 文件路径")
    sb_edit.add_argument("--patch-json", dest="patch_json", help="修改补丁 JSON 字符串")
    sb_edit.add_argument("--frames", type=int, choices=[3, 6, 9], default=None, help="调整总格数（3/6/9）")
    sb_edit.add_argument("--seed", type=int, default=None, help="更换锁定 seed")
    sb_edit.add_argument("--title", default=None, help="修改分镜总标题")
    sb_edit.add_argument("--base-outfit", dest="base_outfit", default=None, help="修改基准服装")

    sb_confirm = sb_sub.add_parser("confirm", help="用户确认分镜核心内容后放行（awaiting_confirm -> confirmed）")
    sb_confirm.add_argument("--id", required=True, help="storyboard_id")

    sb_prep = sb_sub.add_parser("prepare-fill", help="导出 N 格批量填槽模板 JSON（须已 confirm）")
    sb_prep.add_argument("--id", required=True, help="storyboard_id")

    sb_run = sb_sub.add_parser("run", help="批量建卡、全格预检并顺序提交 ComfyUI（须已 confirm）")
    sb_run.add_argument("--id", required=True, help="storyboard_id")
    sb_run.add_argument("--fill-file", dest="fill_file", help="批量填槽 JSON 文件路径")
    sb_run.add_argument("--fill-json", dest="fill_json", help="批量填槽 JSON 字符串")
    sb_run.add_argument("--dry-run", action="store_true", dest="dry_run", help="仅跑全格建卡/渲染/校验，不提交 GPU 队列")
    sb_run.add_argument("--keep-failed-cards", action="store_true", dest="keep_failed_cards", help="预检失败时保留半成品卡用于排查（默认自动清理）")

    sb_retry = sb_sub.add_parser("retry", help="单格返工：仅重做指定第 k 格，其余格位不变")
    sb_retry.add_argument("--id", required=True, help="storyboard_id")
    sb_retry.add_argument("--frame", type=int, required=True, help="要返工的格号 1..N")
    sb_retry.add_argument("--fill-file", dest="fill_file", help="单格填槽 JSON 文件路径")
    sb_retry.add_argument("--fill-json", dest="fill_json", help="单格填槽 JSON 字符串")
    sb_retry.add_argument("--jitter-seed", action="store_true", dest="jitter_seed", help="仅对该格微调 seed 打破构图惯性")
    sb_retry.add_argument("--dry-run", action="store_true", dest="dry_run", help="仅校验不提交 GPU 队列")

    sb_status = sb_sub.add_parser("status", help="查看分镜整体状态与各格进度")
    sb_status.add_argument("--id", required=True, help="storyboard_id")


# ── command dispatch ──────────────────────────────────────────────────────────
COMMANDS = {
    # single-only
    "create": cmd_create,
    "fill": cmd_fill,
    "patch": cmd_patch,
    "options": cmd_options,
    "render": cmd_render,
    "check": cmd_check,
    "record": cmd_record,
    "archive": cmd_archive,
    "present": cmd_present,
    # chain-only
    "chain": cmd_chain,
    # storyboard-only
    "storyboard": cmd_storyboard,
    # shared
    "mend": cmd_mend,
    "progress": cmd_progress,
    "resolve": cmd_resolve,
    "doc": cmd_doc,
    "search": cmd_search,
    "workflow": cmd_workflow,
    "prune": cmd_prune,
}


def build_parser(command_set, description):
    """按命令集合构建 parser。command_set 只控制入口暴露范围，不改变底层业务实现。"""
    p = argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=PRIORITY_RULE_TEXT + "\n\n" + PERSPECTIVE_TIPS_TEXT + """

🎮 抽卡控制台（提示词模式 · Prompt-Only）：

  ⭐ [模式铁律] 本分支不调用 ComfyUI、不入 GPU 队列，只交付中英文提示词。未指定模式时默认执行①连抽。
  ⭐ [角色理解] 用户提及的任何角色（明星中文名、库内预设身份或库外角色如「暗房冲洗师」「机车女」），AI 均直接作为 --person 传入，无需查库，引擎全自动识别并托管体型盲盒。
  ⭐ [无校园场景] school_scenes 已禁用（enabled=false / 权重 0），不要传 --scene 校园/教室/学校。

 ① 批量连抽模式 (Chain Batch Mode):
    $ python3 card_cli.py chain --count <数量> --user-input "<用户原始要求>"
    → AI 导演逐张深读骨架 JSON，先做中文导演构思再填英文槽位
    → $ python3 card_cli.py fill --card <id> --json-file <f.json>   # 一次写齐，勿拆 --phase
    → $ python3 card_cli.py render --card <id> && python3 card_cli.py check --card <id>
    → 交付：中文提示词 + 英文提示词（取 _private.render_prompt）
    → check 失败时: python3 card_cli.py mend --card <id> --set <field> --value "<值>"

 ② 常规单抽模式 (Normal Single Mode):
    $ python3 card_cli.py create --user-input "<用户原始要求>" [--person <角色>] [--scene <场景>]
    → AI 导演先做中文导演构思再填英文槽位
    → $ python3 card_cli.py fill --card <id> --json '{"director":..., "slots":..., "theme_zh":..., "story_elevation_zh":...}'
    → $ python3 card_cli.py options --card <id> --auto      # 可选：生成微调方向
    → $ python3 card_cli.py render --card <id> && python3 card_cli.py present --card <id> --json
    → 交付：中文提示词 + 英文提示词

 ③ 分镜模式 (Storyboard Mode):
    $ python3 card_cli.py storyboard init [--from-card <旧卡ID>] [--frames 3|6|9] --user-input "<故事要求>"
    → $ python3 card_cli.py storyboard plan --id <sb_id> --plan-file <plan.json>   # 展出分镜确认表
    → $ python3 card_cli.py storyboard confirm --id <sb_id>
    → $ python3 card_cli.py storyboard prepare-fill --id <sb_id>
    → $ python3 card_cli.py storyboard run --id <sb_id> --fill-file <fill.json>    # 只产出每格提示词

 ④ 检索模式 (Search):
    $ python3 card_cli.py search --scene|--person|--trope <关键词>
"""
    )
    sub = p.add_subparsers(dest="command", required=True)

    if command_set & SINGLE_COMMANDS:
        add_single_parsers(sub)
    if command_set & CHAIN_COMMANDS:
        add_chain_parsers(sub)
    if command_set & STORYBOARD_COMMANDS:
        add_storyboard_parsers(sub)
    if command_set & SHARED_COMMANDS:
        add_shared_parsers(sub)
    return p


def build_unified_parser():
    return build_parser(
        SINGLE_COMMANDS | CHAIN_COMMANDS | STORYBOARD_COMMANDS | SHARED_COMMANDS,
        "抽卡引擎统一 CLI（single / chain / storyboard / shared）",
    )


def build_single_compat_parser():
    return build_parser(
        SINGLE_COMMANDS | SHARED_COMMANDS,
        "抽卡引擎 CLI（single 兼容入口）",
    )


def build_chain_compat_parser():
    return build_parser(
        CHAIN_COMMANDS | SHARED_COMMANDS,
        "抽卡引擎 CLI（chain 兼容入口）",
    )


def run_parsed_args(args, parser=None):
    from card_blind_body import ensure_stdio_masking
    ensure_stdio_masking()
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    cmd = COMMANDS.get(args.command)
    if not cmd:
        if parser:
            parser.error(f"unknown command: {args.command}")
        raise SystemExit(f"unknown command: {args.command}")

    # ── 必传 --user-input 预检：仅 chain/create 且非 resume ──
    # 约束落卡依赖 user_constraints.raw（exposure override / 约束解析真相源）；
    # 不传则用户要求（如「只露逼」）无法生效。resume 走已 fill 卡，豁免。
    if args.command in ("chain", "create") and not getattr(args, "resume", None):
        user_input = str(getattr(args, "user_input", "") or "").strip()
        if not user_input:
            msg = "缺少 --user-input（用户原始要求必传，如「神秘女生 3 张」「只露逼 户外」）"
            if parser:
                parser.error(msg)
            raise SystemExit(msg)

    return cmd(args)


def main(argv=None, parser_kind="unified"):
    argv = list(sys.argv[1:] if argv is None else argv)

    # 兼容旧写法：`card_cli.py single create ...`
    if parser_kind == "unified" and argv and argv[0] == "single":
        argv = argv[1:]

    if parser_kind == "single-compat":
        parser = build_single_compat_parser()
    elif parser_kind == "chain-compat":
        parser = build_chain_compat_parser()
    else:
        parser = build_unified_parser()

    args = parser.parse_args(argv)
    return run_parsed_args(args, parser=parser)


if __name__ == "__main__":
    main()
