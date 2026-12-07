#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scene_decontam.py — 把卡面场景里的校园语义洗成非校园等价场景。

背景：本分支已禁用 school_scenes 库，但库内某些条目被其它索引/显式 label 命中时
仍可能落进卡片（scene.source_entry 形如 school-*，tags 含 school/classroom，
keywords 里出现 school stairwell / classroom 等）。本工具原地改写卡片的
scene.name / scene.label / scene.keywords / scene.tags，并清空 source_entry，
使其成为自由场景（manual-custom），保证最终提示词不含校园元素。

用法：
  python3 scripts/card-engine/scene_decontam.py --card <card_id>
  python3 scripts/card-engine/scene_decontam.py --card <id> --name "老公寓楼梯间" \
      --keywords "old walk-up apartment stairwell ..."
  python3 scripts/card-engine/scene_decontam.py --card <id> --dry-run
"""
from __future__ import annotations

import _path_bootstrap  # noqa: F401  (native sys.path)
import argparse
import json
import re
import sys

from card_io import load_card, save_card

SCHOOL_TAG_WORDS = {
    "school", "classroom", "campus", "dorm", "dormitory", "student",
    "schoolbag", "clubroom", "gym", "academy",
}

# 常见校园词 → 非校园等价改写（先长后短，避免二次替换）
KEYWORD_REWRITES = [
    (r"school stairwell", "old walk-up apartment stairwell"),
    (r"school hallway", "apartment building corridor"),
    (r"school corridor", "apartment building corridor"),
    (r"school gymnasium", "community fitness room"),
    (r"school gym", "community fitness room"),
    (r"school library", "second-hand bookstore reading room"),
    (r"school rooftop", "old office tower rooftop"),
    (r"school gate", "residential compound gate"),
    (r"school", "residential"),
    (r"classroom", "study room"),
    (r"campus", "neighborhood"),
    (r"dormitory", "shared apartment"),
    (r"dorm room", "shared apartment room"),
    (r"dorm", "shared apartment"),
    (r"student", "young commuter"),
    (r"chalkboard", "whiteboard"),
    (r"desk rows", "cafe table rows"),
]

NAME_REWRITES = [
    ("教室", "自习室"),
    ("校园", "街区"),
    ("学园祭", "市集散场"),
    ("社团", "摊主"),
    ("课桌", "书桌"),
    ("黑板", "白板"),
    ("校服", "便装"),
    ("宿舍", "合租公寓"),
    ("操场", "广场"),
    ("学校", "街区"),
]


def _norm_tags(tags):
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    if not isinstance(tags, list):
        return []
    return [str(t) for t in tags]


def _has_school(tags):
    return any(str(t).strip().lower() in SCHOOL_TAG_WORDS for t in tags)


def _clean_keywords(text):
    out = str(text or "")
    for pat, rep in KEYWORD_REWRITES:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return out


def _clean_name(name):
    out = str(name or "")
    for a, b in NAME_REWRITES:
        out = out.replace(a, b)
    return out


def needs_cleanup(card):
    scene = card.get("scene") or {}
    tags = _norm_tags(scene.get("tags"))
    kw = str(scene.get("keywords") or "")
    src = str(scene.get("source_entry") or "")
    reasons = []
    if _has_school(tags):
        reasons.append("tags:" + ",".join(t for t in tags if str(t).lower() in SCHOOL_TAG_WORDS))
    if re.search(r"school|classroom|campus|dorm", kw, re.IGNORECASE):
        reasons.append("keywords")
    if src.lower().startswith("school"):
        reasons.append("source_entry:" + src)
    if not isinstance(scene.get("tags"), list):
        reasons.append("tags_not_list")
    return reasons


def main(argv=None):
    p = argparse.ArgumentParser(description="洗掉卡面场景里的校园语义")
    p.add_argument("--card", required=True, help="card_id")
    p.add_argument("--name", default=None, help="显式指定新的场景中文名")
    p.add_argument("--keywords", default=None, help="显式指定新的英文 scene.keywords")
    p.add_argument("--dry-run", action="store_true", help="只打印 diff，不写盘")
    args = p.parse_args(argv)

    card = load_card(args.card)
    before = json.loads(json.dumps(card.get("scene") or {}, ensure_ascii=False))
    reasons = needs_cleanup(card)

    scene = card.get("scene") or {}
    tags = [t for t in _norm_tags(scene.get("tags"))
            if str(t).strip().lower() not in SCHOOL_TAG_WORDS]
    if not tags:
        tags = ["indoor", "semi_private", "easy_shot"]

    new_name = args.name or _clean_name(scene.get("name") or "")
    new_kw = args.keywords or _clean_keywords(scene.get("keywords") or "")

    scene["name"] = new_name
    scene["label"] = new_name
    scene["keywords"] = new_kw
    scene["tags"] = tags
    src = str(scene.get("source_entry") or "")
    if src.lower().startswith("school") or _has_school(before.get("tags") or []):
        scene["source_entry"] = ""
        scene["_custom_scene"] = True
    card["scene"] = scene

    print("🧼 校园语义:", ", ".join(reasons) if reasons else "无")
    print("  name    :", before.get("name"), "→", scene["name"])
    print("  tags    :", before.get("tags"), "→", scene["tags"])
    if str(before.get("keywords") or "") != scene["keywords"]:
        print("  keywords:", "…→", scene["keywords"][:160])
    print("  source  :", src or "(空)", "→", scene.get("source_entry") or "(空)")

    if args.dry_run:
        print("🅾️ dry-run：未写盘")
        return 0
    save_card(card)
    print("💾 已写盘:", args.card)
    return 0


if __name__ == "__main__":
    sys.exit(main())