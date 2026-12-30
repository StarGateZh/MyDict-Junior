#!/usr/bin/env python3
"""Helpers and grade metadata for Senior High curriculum authoring (24 units, 1,440 words)."""

from __future__ import annotations

from typing import Any


def w(
    word: str,
    pos: str,
    old_meaning: str,
    new_meaning: str,
    mnemonic: str,
    example: str,
    tags: str,
) -> dict[str, str]:
    return {
        "word": word,
        "pos": pos,
        "old_meaning": old_meaning,
        "new_meaning": new_meaning,
        "mnemonic": mnemonic,
        "example": example,
        "tags": tags,
    }


SENIOR_GRADES: list[dict[str, str]] = [
    {
        "id": "s1a",
        "label": "高一上",
        "desc": "句型与时态全景、直接/间接引语、定语从句全突破（含介词+关系词与非限制性）",
    },
    {
        "id": "s1b",
        "label": "高一下",
        "desc": "情态动词推测、主语/表语/宾语/同位语名词性从句全梳理、主谓一致原则",
    },
    {
        "id": "s2a",
        "label": "高二上",
        "desc": "非谓语动词全景（done / doing / to do）、独立主格与 with 复合结构",
    },
    {
        "id": "s2b",
        "label": "高二下",
        "desc": "虚拟语气（条件句与建议类）、部分/全部倒装、强调句 It is...that 与省略句",
    },
    {
        "id": "s3a",
        "label": "高三语法长难句",
        "desc": "完成进行/将来完成时、状语从句易混连词、高频短语群组、长难句三步拆解",
    },
    {
        "id": "s3b",
        "label": "高三阅读写作",
        "desc": "构词法词根串讲、阅读逻辑信号词、高分句式升级、熟词生义与易混词总汇",
    },
]


def get_senior_grades() -> list[dict[str, Any]]:
    return [dict(item) for item in SENIOR_GRADES]
