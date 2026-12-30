from __future__ import annotations

import hashlib
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PUBLIC_DIR = BASE_DIR / "public"

PORT = int(os.environ.get("PORT") or "3000")
HOST = os.environ.get("HOST") or "0.0.0.0"

DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()
LOCAL_DB_PATH = Path(os.environ.get("LOCAL_DB_PATH") or str(DATA_DIR / "mydict_junior_local.db"))

APP_PASSWORD = (os.environ.get("APP_PASSWORD") or "").strip()
_RAW_SECRET = (os.environ.get("SESSION_SECRET") or "").strip()
if _RAW_SECRET:
    SESSION_SECRET = _RAW_SECRET
elif APP_PASSWORD:
    SESSION_SECRET = hashlib.sha256(f"mydict-junior-session::{APP_PASSWORD}".encode("utf-8")).hexdigest()
else:
    SESSION_SECRET = "mydict-junior-local-dev-only"

ENABLE_OPENAPI_DOCS = os.environ.get("ENABLE_OPENAPI_DOCS", "false").strip().lower() in ("1", "true", "yes")

EN_DICT_ORDER = [
    "新概念英语句库",
    "朗道英汉词典",
    "新东方词根词缀",
    "朗道汉英词典",
]

ZH_DICT_ORDER = [
    "现代汉语词典",
    "超级新华字典",
]
