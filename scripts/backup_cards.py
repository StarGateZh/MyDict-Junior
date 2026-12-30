#!/usr/bin/env python3
"""Backup and restore study cards (JSON + Markdown) for HanYuDict / MyDict.

Zero external dependencies: uses only the Python standard library.
Examples:
  python scripts/backup_cards.py --url https://dict.zhoujing.eu.org
  python scripts/backup_cards.py --restore backups/dict-latest.json --url http://127.0.0.1:3000 --mode merge
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.cookiejar
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_OUT_DIR = Path(__file__).resolve().parent.parent / "backups"


def build_opener() -> urllib.request.OpenerDirector:
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(jar),
    )


def request_raw(
    opener: urllib.request.OpenerDirector,
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: int = 35,
) -> tuple[int, str]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": "DictCardBackup/1.0", "Accept": "application/json, text/markdown, */*"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", errors="replace")


def ensure_authenticated(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    password: str,
) -> None:
    st, raw = request_raw(opener, f"{base_url}/api/auth")
    if st != 200:
        raise RuntimeError(f"GET /api/auth failed ({st}): {raw[:300]}")
    info = json.loads(raw)
    if not info.get("authRequired") or info.get("authenticated"):
        return
    if not password:
        raise RuntimeError(
            "Target site requires APP_PASSWORD; pass --password or set APP_PASSWORD env var."
        )
    st_login, raw_login = request_raw(
        opener,
        f"{base_url}/api/auth",
        method="POST",
        payload={"password": password},
    )
    if st_login != 200:
        raise RuntimeError(f"Authentication failed ({st_login}): {raw_login[:300]}")


def slugify_host(base_url: str) -> str:
    host = urllib.parse.urlparse(base_url).netloc or "local"
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", host).strip("-")


def backup_site(base_url: str, out_dir: Path, password: str, prefix: str) -> None:
    opener = build_opener()
    ensure_authenticated(opener, base_url, password)

    st_json, raw_json = request_raw(opener, f"{base_url}/api/export")
    if st_json != 200:
        raise RuntimeError(f"Export JSON failed ({st_json}): {raw_json[:300]}")
    parsed = json.loads(raw_json)
    cards = parsed if isinstance(parsed, list) else parsed.get("cards")
    if not isinstance(cards, list):
        raise RuntimeError(f"Unexpected export JSON payload: {raw_json[:200]}")

    st_md, raw_md = request_raw(opener, f"{base_url}/api/export?format=md")
    if st_md != 200:
        raise RuntimeError(f"Export Markdown failed ({st_md}): {raw_md[:300]}")

    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = prefix or slugify_host(base_url)

    json_path = out_dir / f"{tag}-{stamp}.json"
    md_path = out_dir / f"{tag}-{stamp}.md"
    latest_json = out_dir / f"{tag}-latest.json"
    latest_md = out_dir / f"{tag}-latest.md"

    formatted_json = json.dumps(parsed, ensure_ascii=False, indent=2)
    json_path.write_text(formatted_json, encoding="utf-8")
    latest_json.write_text(formatted_json, encoding="utf-8")
    md_path.write_text(raw_md, encoding="utf-8")
    latest_md.write_text(raw_md, encoding="utf-8")

    print(f"Backed up {len(cards)} cards from {base_url}")
    print(f"  JSON:     {json_path}")
    print(f"  Markdown: {md_path}")
    print(f"  Latest:   {latest_json}")


def restore_site(base_url: str, backup_file: Path, mode: str, password: str) -> None:
    if not backup_file.is_file():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")
    payload_raw = json.loads(backup_file.read_text(encoding="utf-8"))
    cards = payload_raw if isinstance(payload_raw, list) else payload_raw.get("cards")
    if not isinstance(cards, list):
        raise ValueError("Backup JSON does not contain a valid 'cards' array.")

    opener = build_opener()
    ensure_authenticated(opener, base_url, password)

    st, raw = request_raw(
        opener,
        f"{base_url}/api/import",
        method="POST",
        payload={"mode": mode, "cards": cards},
        timeout=60,
    )
    if st != 200:
        raise RuntimeError(f"Restore failed ({st}): {raw[:300]}")
    print(f"Restored to {base_url} ({len(cards)} source cards): {raw}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Backup or restore HanYuDict / MyDict cards via HTTP API.")
    parser.add_argument("--url", required=True, help="Target site URL, e.g. https://dict.zhoujing.eu.org")
    parser.add_argument("--restore", type=Path, default=None, help="Restore from backup JSON file instead of backing up")
    parser.add_argument("--mode", choices=("merge", "replace"), default="merge", help="Import mode when restoring")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for backup files")
    parser.add_argument("--prefix", default="", help="Filename prefix (defaults to target host)")
    parser.add_argument("--password", default=os.environ.get("APP_PASSWORD", ""), help="Optional APP_PASSWORD")
    args = parser.parse_args()

    base_url = args.url.strip().rstrip("/")
    try:
        if args.restore is not None:
            restore_site(base_url, args.restore, args.mode, args.password)
        else:
            backup_site(base_url, args.out_dir, args.password, args.prefix.strip())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
