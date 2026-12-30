#!/usr/bin/env python3
"""Staged English Review Navigator (Phonetics + Full Junior High + Full Senior High)."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.config import DATA_DIR

JUNIOR_JSON_PATH = DATA_DIR / "curriculum_junior.json"
SENIOR_JSON_PATH = DATA_DIR / "curriculum_senior.json"
PHONETICS_JSON_PATH = DATA_DIR / "curriculum_phonetics.json"


@lru_cache(maxsize=1)
def _load_junior_data() -> dict[str, Any]:
    return json.loads(JUNIOR_JSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_senior_data() -> dict[str, Any]:
    if not SENIOR_JSON_PATH.exists():
        return {"unitCount": 0, "totalWords": 0, "grades": [], "units": []}
    return json.loads(SENIOR_JSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_phonetics_data() -> dict[str, Any]:
    if not PHONETICS_JSON_PATH.exists():
        return {"title": "国际音标基础", "subtitle": "", "rules": [], "groups": []}
    return json.loads(PHONETICS_JSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _word_lookup_map() -> dict[str, dict[str, str]]:
    mapping: dict[str, dict[str, str]] = {}
    datasets = [
        ("junior", _load_junior_data()),
        ("senior", _load_senior_data()),
    ]
    for stage, data in datasets:
        for unit in data.get("units", []):
            for item in unit.get("words", []):
                key = str(item.get("word") or "").strip().lower()
                if key and key not in mapping:
                    mapping[key] = {
                        "stage": stage,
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
    senior = _load_senior_data()
    phonetics = _load_phonetics_data()
    senior_summary = {
        "title": senior.get("stageTitle", "高中英语全套分级复习"),
        "desc": senior.get("stageDesc", ""),
        "grades": senior.get("grades", []),
        "unitCount": senior.get("unitCount", len(senior.get("units", []))),
        "totalWords": senior.get("totalWords", 0),
        "totalGrammar": senior.get("totalGrammar", 0),
        "totalSentences": senior.get("totalSentences", 0),
        "totalQuiz": senior.get("totalQuiz", 0),
        "units": senior.get("units", []),
    }
    return {
        "curriculumVersion": senior.get("curriculumVersion", "3.0"),
        "eraTitle": junior.get("eraTitle", "英语课本分级复习导航 · 初中至高中全套"),
        "eraDesc": junior.get("eraDesc", ""),
        "grades": junior.get("grades", []),
        "unitCount": junior.get("unitCount", len(junior.get("units", []))),
        "totalWords": junior.get("totalWords", 0),
        "totalGrammar": junior.get("totalGrammar", 0),
        "totalSentences": junior.get("totalSentences", 0),
        "totalQuiz": junior.get("totalQuiz", 0),
        "units": junior.get("units", []),
        "senior": senior_summary,
        "totalAllUnits": int(junior.get("unitCount", 0)) + int(senior_summary["unitCount"]),
        "totalAllWords": int(junior.get("totalWords", 0)) + int(senior_summary["totalWords"]),
        "phonetics": phonetics,
    }


def lookup_junior_hint(word: str) -> dict[str, str] | None:
    clean = (word or "").strip().lower()
    return _word_lookup_map().get(clean)
