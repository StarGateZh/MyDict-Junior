#!/usr/bin/env python3
"""Compile Senior High syllabus (24 units, 1,440 unique non-Junior words) into data/curriculum_senior.json."""

from __future__ import annotations

import gzip
import json
import pathlib
import sys
from typing import Any

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from scripts.senior_syllabus import get_senior_grades  # noqa: E402
from scripts.senior_syllabus.s1a import UNITS_S1A  # noqa: E402
from scripts.senior_syllabus.s1b import UNITS_S1B  # noqa: E402
from scripts.senior_syllabus.s2a import UNITS_S2A  # noqa: E402
from scripts.senior_syllabus.s2b import UNITS_S2B  # noqa: E402
from scripts.senior_syllabus.s3a import UNITS_S3A  # noqa: E402
from scripts.senior_syllabus.s3b import UNITS_S3B  # noqa: E402

JUNIOR_JSON = ROOT_DIR / "data" / "curriculum_junior.json"
SEED_EN_GZ = ROOT_DIR / "data" / "seed_en.jsonl.gz"
OUTPUT_JSON = ROOT_DIR / "data" / "curriculum_senior.json"

FORBIDDEN_MARKERS = [
    "1977",
    "1990",
    "1991",
    "1992",
    "forty-nine",
    "福州",
    "榕城",
    "西湖",
    "鼓山",
    "时光机",
]

# Fallback phonetics only for entries missing or empty in seed_en.jsonl.gz (verified step-by-step)
PHONETIC_FALLBACK: dict[str, str] = {
    "die out": "daɪ aʊt",
    "sideways": "'saɪdweɪz",
    "dustbin": "'dʌstbɪn",
    "coastline": "'kəʊstlaɪn",
    "streamline": "'stri:mlaɪn",
    "microscope": "'maɪkrəskəʊp",
    "startup": "'stɑ:tʌp",
    "burnout": "'bɜ:naʊt",
    "benchmark": "'bentʃmɑ:k",
    "breakthrough": "'breɪkθru:",
    "bottleneck": "'bɒtlnek",
    "multitask": "ˌmʌlti'tɑ:sk",
    "counterintuitive": "ˌkaʊntərɪn'tju:ɪtɪv",
    "notwithstanding": "ˌnɒtwɪθ'stændɪŋ",
    "unrivaled": "ʌn'raɪvld",
    "eyewitness": "'aɪwɪtnəs",
    "biodiversity": "ˌbaɪəʊdaɪ'vɜ:səti",
    "viewpoint": "'vju:pɔɪnt",
    "firework": "'faɪəwɜ:k",
    "download": "'daʊnləʊd",
    "database": "'deɪtəbeɪs",
    "timetable": "'taɪmteɪbl",
    "backbone": "'bækbəʊn",
    "footnote": "'fʊtnəʊt",
    "deadline": "'dedlaɪn",
    "workflow": "'wɜ:kfləʊ",
    "obviously": "'ɒbviəsli",
    "rapids": "'ræpɪdz",
    "gymnastics": "dʒɪm'næstɪks",
    "endure": "ɪn'djʊə(r)",
    "bandwidth": "'bændwɪdθ",
    "encrypt": "ɪn'krɪpt",
    "renewable": "rɪ'nju:əbl",
    "delighted": "dɪ'laɪtɪd",
    "skeptical": "'skeptɪkl",
    "refute": "rɪ'fju:t",
    "automate": "'ɔ:təmeɪt",
    "pragmatic": "præɡ'mætɪk",
    "interactive": "ˌɪntər'æktɪv",
    "catalyst": "'kætəlɪst",
    "synergy": "'sɪnədʒi",
    "chronological": "ˌkrɒnə'lɒdʒɪkl",
    "etymology": "ˌetɪ'mɒlədʒi",
    "ultimately": "'ʌltɪmətli",
    "glitch": "ɡlɪtʃ",
    "reconciliation": "ˌrekənsɪli'eɪʃn",
    "procurement": "prə'kjʊəmənt",
    "corrosion": "kə'rəʊʒn",
    "retention": "rɪ'tenʃn",
    "outperform": "ˌaʊtpə'fɔ:m",
    "subdivide": "ˌsʌbdɪ'vaɪd",
    "devalue": "ˌdi:'vælju:",
    "deconstruct": "ˌdi:kən'strʌkt",
    "nonetheless": "ˌnʌnðə'les",
    "conversely": "'kɒnvɜ:sli",
    "paradoxically": "ˌpærə'dɒksɪkli",
    "ironically": "aɪ'rɒnɪkli",
    "ostensibly": "ɒ'stensəbli",
    "seemingly": "'si:mɪŋli",
    "fundamentally": "ˌfʌndə'mentəli",
    "inherently": "ɪn'hɪərəntli",
    "intrinsically": "ɪn'trɪnzɪkli",
    "whereby": "weə'baɪ",
    "correspondingly": "ˌkɒrə'spɒndɪŋli",
    "notably": "'nəʊtəbli",
    "predominantly": "prɪ'dɒmɪnəntli",
    "strikingly": "'straɪkɪŋli",
    "innovative": "'ɪnəveɪtɪv",
    "collaborative": "kə'læbərətɪv",
    "supportive": "sə'pɔ:tɪv",
    "uplifting": "ˌʌp'lɪftɪŋ",
    "inspiring": "ɪn'spaɪərɪŋ",
    "fulfilling": "fʊl'fɪlɪŋ",
    "persuasive": "pə'sweɪsɪv",
    "conduct": "'kɒndʌkt / kən'dʌkt",
    "tailored": "'teɪləd",
}


def load_phonetic_map(seed_path: pathlib.Path) -> dict[str, str]:
    ranked: dict[str, tuple[int, str]] = {}
    if not seed_path.exists():
        return {}
    with gzip.open(seed_path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            w_key = str(row.get("word") or "").strip().lower()
            phon = str(row.get("phonetic") or "").strip()
            src = str(row.get("dict_source") or "")
            if not w_key or not phon:
                continue
            rank = 0 if "朗道英汉" in src else (1 if "新东方词根" in src else 2)
            prev = ranked.get(w_key)
            if prev is None or rank < prev[0]:
                ranked[w_key] = (rank, phon)
    return {k: v[1] for k, v in ranked.items()}


def build() -> dict[str, Any]:
    junior_data = json.loads(JUNIOR_JSON.read_text(encoding="utf-8"))
    junior_words = {
        str(item.get("word") or "").strip().lower()
        for unit in junior_data.get("units", [])
        for item in unit.get("words", [])
    }
    phonetic_map = load_phonetic_map(SEED_EN_GZ)

    raw_units = UNITS_S1A + UNITS_S1B + UNITS_S2A + UNITS_S2B + UNITS_S3A + UNITS_S3B
    seen_senior: dict[str, str] = {}
    units_out: list[dict[str, Any]] = []
    missing_phonetics: list[str] = []

    for unit in raw_units:
        words_out: list[dict[str, Any]] = []
        for item in unit["words"]:
            w_clean = str(item["word"]).strip()
            w_lower = w_clean.lower()
            if w_lower in junior_words:
                raise ValueError(f"Word '{w_clean}' in {unit['id']} overlaps with Junior curriculum")
            if w_lower in seen_senior:
                raise ValueError(
                    f"Duplicate word '{w_clean}' in {unit['id']} (already in {seen_senior[w_lower]})"
                )
            seen_senior[w_lower] = unit["id"]

            phon = phonetic_map.get(w_lower) or PHONETIC_FALLBACK.get(w_lower, "")
            if not phon:
                missing_phonetics.append(f"{unit['id']}:{w_lower}")
            words_out.append({**item, "phonetic": phon})

        units_out.append({**unit, "words": words_out})

    payload: dict[str, Any] = {
        "curriculumVersion": "3.0",
        "stageTitle": "高中英语全套分级复习（核心词库与重点语法）",
        "stageDesc": (
            "全面覆盖高中六学期重点难点：非谓语动词全景（done/doing/to do）、"
            "定语/名词性/状语三大从句进阶、虚拟语气、倒装与强调句、长难句三步拆解及熟词生义总览。"
        ),
        "grades": get_senior_grades(),
        "unitCount": len(units_out),
        "totalWords": sum(len(u["words"]) for u in units_out),
        "totalGrammar": sum(len(u["grammar"]) for u in units_out),
        "totalSentences": sum(len(u["sentences"]) for u in units_out),
        "totalQuiz": sum(len(u["quiz"]) for u in units_out),
        "units": units_out,
    }

    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    for bad in FORBIDDEN_MARKERS:
        if bad.lower() in serialized.lower():
            raise ValueError(f"Forbidden marker detected in compiled output: {bad}")

    OUTPUT_JSON.write_text(serialized, encoding="utf-8")
    print(
        f"Built {OUTPUT_JSON.name}: units={payload['unitCount']}, words={payload['totalWords']}, "
        f"grammar={payload['totalGrammar']}, sentences={payload['totalSentences']}, quiz={payload['totalQuiz']}, "
        f"size_kb={round(len(serialized.encode('utf-8')) / 1024, 1)}"
    )
    if missing_phonetics:
        print(f"MISSING_PHONETICS ({len(missing_phonetics)}):", ", ".join(missing_phonetics))
    return payload


if __name__ == "__main__":
    build()
