#!/usr/bin/env python3
"""Staged English Review Navigator (Phonetics + Full Junior High, Senior High next)."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.config import DATA_DIR

JUNIOR_JSON_PATH = DATA_DIR / "curriculum_junior.json"
PHONETICS_JSON_PATH = DATA_DIR / "curriculum_phonetics.json"

SENIOR_PREVIEW: dict[str, Any] = {
    "title": "高中英语全套复习（高一至高三）· 即将上线",
    "subtitle": "下一阶段将在同一套阶梯导航下无缝扩充高中课标高频词汇（约 1,600+ 词）与核心高阶语法，配合词根词缀联想与地道长难句解析。",
    "plannedModules": [
        {
            "name": "高一上 / 下 · 结构升级",
            "topics": "全类定语从句（介词+关系词 / 非限制性）、名词性从句（主/宾/表/同位语）、现在与过去完成进行时",
        },
        {
            "name": "高二上 / 下 · 核心攻坚",
            "topics": "非谓语动词全辨析（doing / done / to do 作定/状/补）、虚拟语气（三类条件与 wish/suggest）、倒装与强调句",
        },
        {
            "name": "高三冲刺 · 综合运用",
            "topics": "独立主格、长难句主干拆解方法、高频近义词辨析、书面表达与实用资讯阅读衔接",
        },
    ],
}


@lru_cache(maxsize=1)
def _load_junior_data() -> dict[str, Any]:
    return json.loads(JUNIOR_JSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_phonetics_data() -> dict[str, Any]:
    if not PHONETICS_JSON_PATH.exists():
        return {"title": "国际音标基础", "subtitle": "", "rules": [], "groups": []}
    return json.loads(PHONETICS_JSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _word_lookup_map() -> dict[str, dict[str, str]]:
    mapping: dict[str, dict[str, str]] = {}
    junior = _load_junior_data()
    for unit in junior.get("units", []):
        for item in unit.get("words", []):
            key = str(item.get("word") or "").strip().lower()
            if key and key not in mapping:
                mapping[key] = {
                    "unitId": unit["id"],
                    "gradeId": unit.get("gradeId", ""),
                    "gradeLabel": unit.get("gradeLabel", ""),
                    "step": unit["step"],
                    "unitTitle": unit["title"],
                    "old_meaning": item.get("old_meaning", ""),
                    "new_meaning": item.get("new_meaning", ""),
                    "mnemonic": item.get("mnemonic", ""),
                    "example": item.get("example", ""),
                    "tags": item.get("tags", ""),
                }
    return mapping


def get_curriculum_payload() -> dict[str, Any]:
    junior = _load_junior_data()
    phonetics = _load_phonetics_data()
    return {
        "curriculumVersion": junior.get("curriculumVersion", "2.0"),
        "eraTitle": junior.get("eraTitle", "英语课本分级复习导航 · 初中全套"),
        "eraDesc": junior.get("eraDesc", ""),
        "grades": junior.get("grades", []),
        "unitCount": junior.get("unitCount", len(junior.get("units", []))),
        "totalWords": junior.get("totalWords", 0),
        "totalGrammar": junior.get("totalGrammar", 0),
        "totalSentences": junior.get("totalSentences", 0),
        "totalQuiz": junior.get("totalQuiz", 0),
        "units": junior.get("units", []),
        "phonetics": phonetics,
        "seniorPreview": SENIOR_PREVIEW,
    }


def lookup_junior_hint(word: str) -> dict[str, str] | None:
    clean = word.strip().lower()
    return _word_lookup_map().get(clean)
