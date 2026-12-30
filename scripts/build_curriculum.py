#!/usr/bin/env python3
"""Build and validate data/curriculum_junior.json from modular syllabus files.

Also attaches real phonetics from data/seed_en.jsonl.gz and verifies that no
personal/age/region copy or duplicate word entries slip into the curriculum.
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SEED_EN = DATA_DIR / "seed_en.jsonl.gz"
PHONETICS_JSON = DATA_DIR / "curriculum_phonetics.json"
OUT_JSON = DATA_DIR / "curriculum_junior.json"
STARTER_JSON = DATA_DIR / "starter_microcards.json"

sys.path.insert(0, str(ROOT_DIR))

from scripts.junior_syllabus.j1a import UNITS_J1A
from scripts.junior_syllabus.j1b import UNITS_J1B
from scripts.junior_syllabus.j2a import UNITS_J2A
from scripts.junior_syllabus.j2b import UNITS_J2B
from scripts.junior_syllabus.j3a import UNITS_J3A
from scripts.junior_syllabus.j3b import UNITS_J3B

FORBIDDEN_MARKERS = (
    "19" + "77",
    "19" + "90",
    "19" + "91",
    "19" + "92",
    "forty-" + "nine",
    "\u798f\u5dde",
    "\u6995\u57ce",
    "\u897f\u6e56",
    "\u9f13\u5c71",
    "\u65f6\u5149\u673a",
)

PHONETIC_FALLBACK = {
    "grandpa": "'grænpɑ:",
    "learn": "lә:n",
    "later": "'leitә",
    "suddenly": "'sʌdnli",
    "necessary": "'nesәsәri",
    "steal": "sti:l",
    "website": "'websait",
    "sync": "siŋk",
}

GRADES_META = [
    {"id": "j1a", "label": "初一上", "desc": "启蒙句型、be动词、代词数字、家庭职业、方位特征、have/has"},
    {"id": "j1b", "label": "初一下", "desc": "作息与can、一般现在时、现在进行时、宾格购物、交通与天气"},
    {"id": "j2a", "label": "初二上", "desc": "一般过去时、不规则动词、比较级、最高级序数词、将来时"},
    {"id": "j2b", "label": "初二下", "desc": "情态动词、过去进行时、不定式/动名词、状语从句、感叹双宾反意"},
    {"id": "j3a", "label": "初三上", "desc": "现在完成时、延续性转换、被动语态全总结、宾语从句三要素"},
    {"id": "j3b", "label": "初三总复习", "desc": "定语从句、四看四说四花、构词法与连词、旧词新意数字总览"},
]


def load_phonetic_index() -> dict[str, str]:
    phonetics: dict[str, str] = {}
    if not SEED_EN.exists():
        print(f"WARNING: {SEED_EN} not found; phonetics left blank.")
        return phonetics

    rank = {"朗道英汉词典": 0, "新东方词根词缀": 1, "新概念英语句库": 2, "朗道汉英词典": 3}
    best_rank: dict[str, int] = {}

    with gzip.open(SEED_EN, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            ph = str(rec.get("phonetic") or "").strip()
            if not ph:
                continue
            w = str(rec.get("word") or "").strip().lower()
            r = rank.get(str(rec.get("dict_source") or ""), 9)
            if w and (w not in phonetics or r < best_rank[w]):
                phonetics[w] = ph
                best_rank[w] = r
    return phonetics


def check_forbidden(label: str, text: str) -> list[str]:
    hits = []
    lower = text.lower()
    for m in FORBIDDEN_MARKERS:
        if m.lower() in lower:
            hits.append(f"{label}: matched forbidden marker {m!r}")
    return hits


def main() -> int:
    all_units = UNITS_J1A + UNITS_J1B + UNITS_J2A + UNITS_J2B + UNITS_J3A + UNITS_J3B
    ph_map = load_phonetic_index()

    seen_unit_ids: set[str] = set()
    seen_words: dict[str, str] = {}
    duplicates: list[str] = []
    forbidden_hits: list[str] = []
    missing_ph: list[str] = []
    total_words = 0
    total_grammar = 0
    total_sentences = 0
    total_quiz = 0

    for unit in all_units:
        uid = unit["id"]
        if uid in seen_unit_ids:
            raise ValueError(f"Duplicate unit id: {uid}")
        seen_unit_ids.add(uid)

        for g in unit["grammar"]:
            assert g["title"] and g["plainRule"] and g["patterns"] and g["pitfall"], f"Incomplete grammar in {uid}"
        total_grammar += len(unit["grammar"])
        total_sentences += len(unit["sentences"])
        total_quiz += len(unit["quiz"])

        for q in unit["quiz"]:
            assert 0 <= int(q["answer"]) < len(q["options"]), f"Bad quiz answer in {uid}"

        for entry in unit["words"]:
            w_key = entry["word"].strip().lower()
            if w_key in seen_words:
                duplicates.append(f"{w_key} ({seen_words[w_key]} & {uid})")
            else:
                seen_words[w_key] = uid

            ph = ph_map.get(w_key) or PHONETIC_FALLBACK.get(w_key, "")
            if not ph:
                missing_ph.append(f"{w_key} ({uid})")
            entry["phonetic"] = ph
            total_words += 1

    payload = {
        "curriculumVersion": "2.0",
        "eraTitle": "英语课本分级复习导航 · 初中全套",
        "eraDesc": "涵盖 48 个国际音标拼读基础与初中三年 6 学期全部核心词汇、大白话语法精讲、经典双语例句与随堂测验，一步连通当代日常与实用表达。",
        "grades": GRADES_META,
        "unitCount": len(all_units),
        "totalWords": total_words,
        "totalGrammar": total_grammar,
        "totalSentences": total_sentences,
        "totalQuiz": total_quiz,
        "units": all_units,
    }

    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    forbidden_hits.extend(check_forbidden("curriculum_junior.json", serialized))
    if PHONETICS_JSON.exists():
        forbidden_hits.extend(check_forbidden("curriculum_phonetics.json", PHONETICS_JSON.read_text(encoding="utf-8")))
    if STARTER_JSON.exists():
        forbidden_hits.extend(check_forbidden("starter_microcards.json", STARTER_JSON.read_text(encoding="utf-8")))

    if duplicates:
        print(f"DUPLICATE WORDS ({len(duplicates)}): {duplicates}")
        return 1
    if forbidden_hits:
        print("FORBIDDEN MARKERS FOUND:")
        for hit in forbidden_hits:
            print(" -", hit)
        return 1

    OUT_JSON.write_text(serialized + "\n", encoding="utf-8")
    print(f"WROTE: {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")
    print(f"STATS: units={len(all_units)} words={total_words} grammar={total_grammar} sentences={total_sentences} quiz={total_quiz}")
    if missing_ph:
        print(f"NOTE: {len(missing_ph)} words lacked direct phonetic match in seed: {missing_ph[:15]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
