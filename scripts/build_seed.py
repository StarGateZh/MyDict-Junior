#!/usr/bin/env python3
"""Stage 1: Extract & clean Lingoes (.ld2) dictionaries into sharded gzip seeds.

Outputs sharded .jsonl.gz files (each comfortably below GitHub's 50 MB warning) in data/:
  - data/seed_en_*.jsonl.gz (entries_en)
  - data/seed_zh_*.jsonl.gz (entries_zh)

At startup on DeployVera (or locally), app/db.py tracks SHA-256 hashes of these shards
in app_meta and automatically refreshes dictionary tables via PostgreSQL COPY FROM STDIN
without ever touching user micro_cards.
"""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import struct
import time
import zlib
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "dict_config.json"

XML_TOKEN_RE = re.compile(
    r'<(/?)([A-Za-z0-9_\u0080-\u024F]+)(?:\s+(?:"[^"]*"|\'[^\']*\'|[^"\'>/]+|/+(?!>))*)?\s*(/?)>'
)
CDATA_RE = re.compile(r"<!\[CDATA\[(.*?)\]\]>", flags=re.DOTALL)
F_BLOCK_RE = re.compile(r"<F>.*?</F>", flags=re.DOTALL)
DIV_BLOCK_RE = re.compile(r"<div[^>]*>(.*?)</div>", flags=re.DOTALL | re.IGNORECASE)
BR_SPLIT_RE = re.compile(r"<br\s*/?>", flags=re.IGNORECASE)
GREEN_FONT_RE = re.compile(r'<font[^>]*color=["\']?#209020["\']?[^>]*>(.*?)</font>', flags=re.DOTALL | re.IGNORECASE)
ANY_FONT_RE = re.compile(r"<font[^>]*>(.*?)</font>", flags=re.DOTALL | re.IGNORECASE)
SAFE_HTML_TAG_FILTER_RE = re.compile(r"</?(?!(?:i|b|br|a|sup|sub|em)\b)[^>]+>", flags=re.IGNORECASE)
HTML_TAG_STRIP_RE = re.compile(r"<[^>]+>")
NON_WORD_HEAD_RE = re.compile(r"[^a-z0-9\u4e00-\u9fff]")

CTRL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
PLACEHOLDER_Q_RE = re.compile(r"^\?+$")
TURING_BOILERPLATE_RE = re.compile(r"（来源：图灵计算机词汇表）")
QUOT_TYPO_RE = re.compile(r'"quot;')
EMPTY_LABEL_LINE_RE = re.compile(r"【(?:示例|近义词|反义词|出处|语法|谜面|谜底)】[：:]\s*(?=<br>|</p>|$)")

OBSCURE_EC_RE = re.compile(
    r"^<p>(?:<b>)?\[(?:医|化|植|动|矿|药|生|农|虫|鱼|鸟|兽|菌|藻|解剖|微|生理|病理|药理|中药|西药|针灸)\]"
)
OBSCURE_CE_RE = re.compile(
    r"^<p>(?:<b>)?\[(?:医|化|植|动|矿|药|生|农|虫|鱼|鸟|兽|菌|藻|解剖|微|生理|病理|药理)\]"
)

PINYIN_LINE_RE = re.compile(
    r"^(?=.*[a-zA-Zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüńňǹê̄ếê̌ề])"
    r"[a-zA-Zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüńňǹê̄ếê̌ề0-9\s·\-－,，、/']+$"
)

PHONETIC_TRANSLATION = str.maketrans({
    "\u04d9": "\u0259",
    "\u0454": "\u025b",
})


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def detect_best_encoding(slices: list[bytes]) -> str:
    candidates = ("utf-8", "utf-16-le", "utf-16-be")
    best_enc = "utf-8"
    best_score = (10**9, 10**9, 0)

    for enc in candidates:
        decode_errors = 0
        control_chars = 0
        valid_chars = 0

        for chunk in slices:
            if not chunk:
                continue
            if enc.startswith("utf-16") and len(chunk) % 2 != 0:
                decode_errors += 10
                continue
            try:
                text = chunk.decode(enc)
            except UnicodeDecodeError:
                decode_errors += 1
                continue

            for ch in text:
                code = ord(ch)
                if code < 0x20 or (0xE000 <= code <= 0xF8FF) or code > 0xFFFF:
                    control_chars += 1
                elif 0x20 <= code < 0x7F or 0x4E00 <= code <= 0x9FFF:
                    valid_chars += 1

        score = (decode_errors, control_chars, -valid_chars)
        if score < best_score:
            best_score = score
            best_enc = enc

    return best_enc


def unpack_ld2_streams(ld2_path: Path) -> tuple[bytes, bytes, bytes, int]:
    data = ld2_path.read_bytes()
    if len(data) < 0x64 or data[:4] != b"?LD2":
        raise ValueError(f"Unsupported or invalid LD2 file: {ld2_path.name}")

    info_offset = struct.unpack_from("<I", data, 0x5C)[0]
    pos = info_offset + 0x60
    dict_type, _limit, offset_index_len, words_idx_len, words_len, xml_len, _defs_len = (
        struct.unpack_from("<7I", data, pos)
    )
    if dict_type != 3:
        raise ValueError(f"Unsupported LD2 type={dict_type} in {ld2_path.name}")

    stream_hdr_pos = pos + 28 + offset_index_len
    total_uncomp, block_size = struct.unpack_from("<2I", data, stream_hdr_pos)
    n_chunks = (total_uncomp + block_size - 1) // block_size
    chunk_offsets = struct.unpack_from(f"<{n_chunks + 1}I", data, stream_hdr_pos + 8)
    stream_base = stream_hdr_pos + 8 + (n_chunks + 1) * 4

    raw = b"".join(
        zlib.decompress(data[stream_base + chunk_offsets[i] : stream_base + chunk_offsets[i + 1]])
        for i in range(n_chunks)
    )
    words_idx = raw[:words_idx_len]
    words_buf = raw[words_idx_len : words_idx_len + words_len]
    xml_buf = raw[words_idx_len + words_len : words_idx_len + words_len + xml_len]
    entry_count = (words_idx_len // 10) - 1
    return words_idx, words_buf, xml_buf, entry_count


def _clean_cdata_fragment(frag: str, display_word: str) -> tuple[list[str], str]:
    phonetics: list[str] = []
    divs = DIV_BLOCK_RE.findall(frag)
    blocks = divs if divs else BR_SPLIT_RE.split(frag)

    out_parts: list[str] = []
    norm_head = NON_WORD_HEAD_RE.sub("", display_word.lower())

    for idx, blk in enumerate(blocks):
        txt = blk.strip()
        if not txt:
            continue

        if 'face="Lingoes Unicode"' in txt or "face='Lingoes Unicode'" in txt:
            plain_ph = html.unescape(HTML_TAG_STRIP_RE.sub("", txt)).strip()
            if plain_ph and not re.search(r"[A-Z]", plain_ph.strip("[]/; ")):
                cleaned_ph = plain_ph.strip("[]").strip()
                if cleaned_ph and cleaned_ph not in phonetics:
                    phonetics.append(cleaned_ph)
            continue

        txt = GREEN_FONT_RE.sub(r"<i>\1</i>", txt)
        txt = ANY_FONT_RE.sub(r"\1", txt)
        txt = SAFE_HTML_TAG_FILTER_RE.sub("", txt).strip()
        if not txt:
            continue

        plain = HTML_TAG_STRIP_RE.sub("", txt).strip()
        if idx == 0 and norm_head:
            if NON_WORD_HEAD_RE.sub("", plain.lower()) == norm_head:
                continue

        out_parts.append(f"<p>{txt}</p>")

    return phonetics, "".join(out_parts)


def post_clean_html(def_html: str) -> str:
    cleaned = EMPTY_LABEL_LINE_RE.sub("", def_html)
    cleaned = re.sub(r"(?:<br>\s*){2,}", "<br>", cleaned)
    cleaned = re.sub(r"<p>\s*(?:<br>\s*)+", "<p>", cleaned)
    cleaned = re.sub(r"(?:<br>\s*)+</p>", "</p>", cleaned)
    cleaned = re.sub(r"<p>\s*</p>", "", cleaned)
    cleaned = re.sub(r'<div class="pl"></div>', "", cleaned)
    cleaned = MULTI_SPACE_RE.sub(" ", cleaned)
    return cleaned.strip()


def clean_ld2_xml(xml_str: str, display_word: str = "") -> tuple[str, str]:
    if not xml_str:
        return "", ""

    cdata_blocks = CDATA_RE.findall(xml_str)
    if cdata_blocks:
        phs: list[str] = []
        htmls: list[str] = []
        seen_cd: set[str] = set()
        for cd in cdata_blocks:
            cd_ph, cd_html = _clean_cdata_fragment(cd, display_word)
            for ph in cd_ph:
                if ph not in phs:
                    phs.append(ph)
            if cd_html and cd_html not in seen_cd:
                seen_cd.add(cd_html)
                htmls.append(cd_html)
        return "; ".join(phs), post_clean_html("".join(htmls))

    f_blocks = F_BLOCK_RE.findall(xml_str)
    if len(f_blocks) > 1:
        uniq_f: list[str] = []
        for fb in f_blocks:
            if fb not in uniq_f:
                uniq_f.append(fb)
        if len(uniq_f) < len(f_blocks):
            xml_str = "<C>" + "".join(uniq_f) + "</C>"

    phonetics: list[str] = []
    html_parts: list[str] = []

    in_head = False
    in_phonetic = False
    in_xref = False
    in_phrase = False
    in_phrases_block = False
    in_p = False
    in_y_syn = False
    in_z_ant = False
    pending_space_in_n = False
    current_buf: list[str] = []
    syns: list[str] = []
    ants: list[str] = []

    pos = 0
    for match in XML_TOKEN_RE.finditer(xml_str):
        start, end = match.span()
        if start > pos:
            raw_text = TURING_BOILERPLATE_RE.sub("", xml_str[pos:start])
            raw_text = QUOT_TYPO_RE.sub('"', raw_text)
            if in_phonetic or in_z_ant or in_y_syn or in_xref or in_phrase:
                current_buf.append(raw_text)
            elif not in_head:
                if pending_space_in_n and raw_text and not raw_text[0].isspace():
                    html_parts.append(" ")
                pending_space_in_n = False
                html_parts.append(html.escape(raw_text, quote=False))
        pos = end

        is_close = match.group(1) == "/"
        tag = match.group(2)
        is_self = match.group(3) == "/"

        if tag == "H":
            if not is_self:
                in_head = not is_close
        elif tag == "M":
            if not is_close and not is_self:
                in_phonetic = True
                current_buf.clear()
            elif is_close:
                in_phonetic = False
                ph = "".join(current_buf).strip().translate(PHONETIC_TRANSLATION).strip("/").strip()
                if ph and ph not in phonetics:
                    phonetics.append(ph)
                current_buf.clear()
        elif tag == "y":
            if not is_close and not is_self:
                in_y_syn = True
                current_buf.clear()
            elif is_close:
                in_y_syn = False
                txt = "".join(current_buf).strip()
                current_buf.clear()
                if txt:
                    syns.append(txt)
        elif tag == "Z":
            if not is_close and not is_self:
                in_z_ant = True
                current_buf.clear()
            elif is_close:
                in_z_ant = False
                txt = "".join(current_buf).strip()
                current_buf.clear()
                if txt:
                    ants.append(txt)
        elif tag == "N":
            if not is_close and not is_self:
                pending_space_in_n = False
                html_parts.append('<div class="pl">' if in_phrases_block else "<p>")
            elif is_close:
                pending_space_in_n = False
                if syns:
                    html_parts.append(
                        "<b>[近义]</b> " + "、".join(f"<a>{html.escape(s, quote=False)}</a>" for s in syns)
                    )
                    syns.clear()
                if ants:
                    if html_parts and not html_parts[-1].endswith("<p>"):
                        html_parts.append("<br>")
                    html_parts.append(
                        "<b>[反义]</b> " + "、".join(f"<a>{html.escape(a, quote=False)}</a>" for a in ants)
                    )
                    ants.clear()
                html_parts.append("</div>" if in_phrases_block else "</p>")
        elif tag == "P":
            if not is_close and not is_self:
                in_p = True
                html_parts.append("<i>")
            elif is_close:
                in_p = False
                html_parts.append("</i>")
                pending_space_in_n = True
        elif tag == "U" and not in_p:
            if not is_close and not is_self:
                html_parts.append("<i>")
            elif is_close:
                html_parts.append("</i>")
                pending_space_in_n = True
        elif tag == "x":
            if not is_close and not is_self:
                html_parts.append("<b>")
            elif is_close:
                html_parts.append("</b>")
                pending_space_in_n = True
        elif tag == "Q":
            if not is_close and not is_self and pending_space_in_n:
                html_parts.append(" ")
                pending_space_in_n = False
            elif is_close:
                pending_space_in_n = True
        elif tag == "X":
            if not is_close and not is_self:
                pending_space_in_n = False
                html_parts.append('<div class="t">')
            elif is_close:
                html_parts.append("</div>")
        elif tag == "Y":
            if not is_close and not is_self:
                in_xref = True
                current_buf.clear()
            elif is_close:
                in_xref = False
                word_txt = "".join(current_buf).strip()
                current_buf.clear()
                if word_txt:
                    if in_y_syn:
                        syns.append(word_txt)
                    else:
                        html_parts.append(f"<a>{html.escape(word_txt, quote=False)}</a>")
        elif tag == "a":
            if not is_close and not is_self and not in_y_syn:
                html_parts.append("<a>")
            elif is_close and not in_y_syn:
                html_parts.append("</a>")
        elif tag == "J":
            if not is_close and not is_self:
                in_phrases_block = True
                html_parts.append('<div class="p"><span>词组</span>')
            elif is_close:
                in_phrases_block = False
                html_parts.append("</div>")
        elif tag == "R":
            if not is_close and not is_self:
                if in_phrases_block:
                    in_phrase = True
                    current_buf.clear()
                else:
                    html_parts.append('<div class="rl">')
            elif is_close:
                if in_phrases_block:
                    in_phrase = False
                    ph_txt = "".join(current_buf).strip()
                    current_buf.clear()
                    if ph_txt:
                        html_parts.append(f"<a>{html.escape(ph_txt, quote=False)}</a>")
                else:
                    html_parts.append("</div>")
        elif tag in ("n", "u"):
            html_parts.append("<br>")
            pending_space_in_n = False
        elif tag == "t":
            html_parts.append(" — ")
            pending_space_in_n = False
        elif tag == "m":
            html_parts.append("</sub>" if is_close else "<sub>")
        elif tag == "i":
            html_parts.append("</em>" if is_close else "<em>")
        elif tag in ("g", "h", "l"):
            html_parts.append("</sup>" if is_close else "<sup>")

    if pos < len(xml_str):
        tail = TURING_BOILERPLATE_RE.sub("", xml_str[pos:])
        tail = QUOT_TYPO_RE.sub('"', tail)
        if tail and not in_head:
            html_parts.append(html.escape(tail, quote=False))

    phonetic = "; ".join(phonetics)
    def_html = post_clean_html("".join(html_parts))
    return phonetic, def_html


def extract_zh_pinyin(def_html: str) -> tuple[str, str]:
    m = re.match(r"^<p>([^<]+?)<br>(.*)$", def_html, flags=re.DOTALL)
    if not m:
        return "", def_html
    candidate = html.unescape(m.group(1)).strip()
    if len(candidate) <= 45 and PINYIN_LINE_RE.match(candidate):
        return candidate, f"<p>{m.group(2)}"
    return "", def_html


def passes_core_rule(rule: str, word: str, phonetic: str, def_html: str, is_ref: bool) -> bool:
    if rule == "all":
        return True
    if rule == "phonetic_non_ref":
        return bool(phonetic) and not is_ref
    if rule == "ec_practical":
        if is_ref:
            return False
        return bool(phonetic) or not OBSCURE_EC_RE.match(def_html)
    if rule == "zh_short_common":
        return len(word) <= 2 and not def_html.startswith(("<p><b>[医]", "<p><b>[化]"))
    if rule == "ce_practical":
        return len(word) <= 6 and not OBSCURE_CE_RE.match(def_html)
    return True


def extract_ld2_entries(
    ld2_path: Path, dict_source: str, is_zh_batch: bool, core_rule: str, full_mode: bool
) -> tuple[list[dict[str, str]], dict[str, int]]:
    words_idx, words_buf, xml_buf, entry_count = unpack_ld2_streams(ld2_path)

    sample_step = max(1, entry_count // 400)
    word_samples: list[bytes] = []
    xml_samples: list[bytes] = []
    for k in range(0, entry_count, sample_step):
        w0, x0, _, refs_n = struct.unpack_from("<IIBB", words_idx, k * 10)
        w1, x1, _, _ = struct.unpack_from("<IIBB", words_idx, (k + 1) * 10)
        wb = words_buf[w0 + 4 * refs_n : w1]
        xb = xml_buf[x0:x1]
        if wb:
            word_samples.append(wb)
        if xb:
            xml_samples.append(xb)

    word_enc = detect_best_encoding(word_samples)
    xml_enc = detect_best_encoding(xml_samples)

    raw_items: list[tuple[str, tuple[int, ...], str]] = []
    for k in range(entry_count):
        w0, x0, _, refs_n = struct.unpack_from("<IIBB", words_idx, k * 10)
        w1, x1, _, _ = struct.unpack_from("<IIBB", words_idx, (k + 1) * 10)
        refs = struct.unpack_from(f"<{refs_n}I", words_buf, w0) if refs_n else ()
        word_bytes = words_buf[w0 + 4 * refs_n : w1]
        xml_bytes = xml_buf[x0:x1]
        display_word = CTRL_CHAR_RE.sub("", word_bytes.decode(word_enc, errors="replace")).strip()
        xml_str = xml_bytes.decode(xml_enc, errors="replace").strip() if xml_bytes else ""
        raw_items.append((display_word, refs, xml_str))

    parsed_cache: dict[int, tuple[str, str]] = {}

    def get_parsed(idx: int) -> tuple[str, str]:
        if idx not in parsed_cache:
            parsed_cache[idx] = clean_ld2_xml(raw_items[idx][2], raw_items[idx][0])
        return parsed_cache[idx]

    records: list[dict[str, str]] = []
    stats = {"raw_total": entry_count, "extracted": 0, "skipped": 0, "payload_bytes": 0}
    applied_rule = "all" if full_mode else core_rule

    for idx, (display_word, refs, _xml_str) in enumerate(raw_items):
        if not display_word or PLACEHOLDER_Q_RE.match(display_word):
            stats["skipped"] += 1
            continue

        phonetic, def_html = get_parsed(idx)
        is_ref = False

        if not def_html and refs:
            for ref_idx in refs[:2]:
                if 0 <= ref_idx < entry_count and ref_idx != idx:
                    target_word = raw_items[ref_idx][0]
                    if not target_word or PLACEHOLDER_Q_RE.match(target_word):
                        continue
                    t_ph, t_html = get_parsed(ref_idx)
                    if not t_html:
                        continue
                    phonetic = phonetic or t_ph
                    esc_tw = html.escape(target_word, quote=False)
                    def_html = f'<div class="r">参见 <a>{esc_tw}</a></div>' + t_html
                    is_ref = True
                    break

        if not def_html:
            stats["skipped"] += 1
            continue

        norm_word = display_word.lower()
        if not passes_core_rule(applied_rule, norm_word, phonetic, def_html, is_ref):
            stats["skipped"] += 1
            continue

        if is_zh_batch:
            pinyin, def_html = extract_zh_pinyin(def_html)
            rec = {
                "word": norm_word,
                "pinyin": pinyin,
                "dict_source": dict_source,
                "definition": def_html,
            }
        else:
            rec = {
                "word": norm_word,
                "display_word": display_word,
                "dict_source": dict_source,
                "phonetic": phonetic,
                "definition": def_html,
            }

        stats["payload_bytes"] += sum(len(v.encode("utf-8")) for v in rec.values())
        records.append(rec)
        stats["extracted"] += 1

    return records, stats


def build_seed(
    label: str,
    prefix: str,
    dict_items: list[dict[str, Any]],
    dict_dir: Path,
    out_dir: Path,
    is_zh_batch: bool,
    full_mode: bool,
    shard_max_rows: int,
) -> None:
    enabled = [d for d in dict_items if d.get("enabled", True)]
    enabled.sort(key=lambda d: d.get("priority", 100))

    print(f"\n================ {label} ({'FULL' if full_mode else 'EXPANDED-CORE'}) ================")
    all_records: list[dict[str, str]] = []
    total_payload = 0

    for item in enabled:
        ld2_path = dict_dir / item["filename"]
        if not ld2_path.exists():
            print(f"[SKIP] Missing: {ld2_path}")
            continue
        t0 = time.perf_counter()
        recs, stats = extract_ld2_entries(
            ld2_path=ld2_path,
            dict_source=item["source_name"],
            is_zh_batch=is_zh_batch,
            core_rule=item.get("core_rule", "all"),
            full_mode=full_mode,
        )
        all_records.extend(recs)
        total_payload += stats["payload_bytes"]
        mb = stats["payload_bytes"] / (1024 * 1024)
        print(
            f"[OK] {item['source_name']:<12s} | kept={stats['extracted']:>7,} / {stats['raw_total']:>7,} "
            f"| raw_text={mb:>5.2f} MB | {time.perf_counter() - t0:.2f}s"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    for old_file in out_dir.glob(f"{prefix}*.jsonl.gz"):
        old_file.unlink()

    shard_files: list[Path] = []
    if shard_max_rows > 0 and len(all_records) > shard_max_rows:
        for shard_idx, start in enumerate(range(0, len(all_records), shard_max_rows), start=1):
            shard_path = out_dir / f"{prefix}_{shard_idx:02d}.jsonl.gz"
            chunk = all_records[start : start + shard_max_rows]
            with gzip.open(shard_path, "wt", encoding="utf-8", compresslevel=7) as gz:
                for rec in chunk:
                    gz.write(json.dumps(rec, ensure_ascii=False) + "\n")
            shard_files.append(shard_path)
    else:
        single_path = out_dir / f"{prefix}.jsonl.gz"
        with gzip.open(single_path, "wt", encoding="utf-8", compresslevel=7) as gz:
            for rec in all_records:
                gz.write(json.dumps(rec, ensure_ascii=False) + "\n")
        shard_files.append(single_path)

    total_gz_mb = sum(p.stat().st_size for p in shard_files) / (1024 * 1024)
    raw_mb = total_payload / (1024 * 1024)
    shard_desc = ", ".join(f"{p.name} ({p.stat().st_size / (1024 * 1024):.2f} MB)" for p in shard_files)
    print(
        f"Summary {label}: {len(all_records):,} rows | raw_text={raw_mb:.2f} MB "
        f"| compressed={total_gz_mb:.2f} MB | files=[{shard_desc}]"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build compressed dictionary seeds for DeployVera PostgreSQL.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--dict-dir", type=Path, default=None)
    parser.add_argument("--full", action="store_true", help="Include all entries without filtering")
    args = parser.parse_args()

    cfg = load_config(args.config)
    raw_dict_dir = Path(cfg.get("dict_dir", "Dict"))
    dict_dir = args.dict_dir or (raw_dict_dir if raw_dict_dir.is_absolute() else PROJECT_ROOT / raw_dict_dir)
    out_dir = PROJECT_ROOT / cfg.get("output_dir", "data")
    shard_max_rows = int(cfg.get("shard_max_rows") or 450000)

    build_seed(
        "ENTRIES_EN", "seed_en", cfg.get("en_dictionaries", []), dict_dir, out_dir, False, args.full, shard_max_rows
    )
    build_seed(
        "ENTRIES_ZH", "seed_zh", cfg.get("zh_dictionaries", []), dict_dir, out_dir, True, args.full, shard_max_rows
    )


if __name__ == "__main__":
    main()
