from __future__ import annotations

import gzip
import hashlib
import json
import queue
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.config import DATA_DIR, DATABASE_URL, EN_DICT_ORDER, LOCAL_DB_PATH, ZH_DICT_ORDER
from app.curriculum import lookup_junior_hint
from app.sm2 import compute_next_review

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CORE_REVERSE_SOURCES = ("朗道英汉词典", "新概念英语句库", "新东方词根词缀")


def has_chinese_chars(text: str) -> bool:
    return bool(CJK_RE.search(text))


def escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def group_rows_by_source(rows: list[dict[str, Any]], order_list: list[str]) -> list[dict[str, Any]]:
    rank_map = {name: idx for idx, name in enumerate(order_list)}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["dict_source"], []).append(row)

    ordered = sorted(
        grouped.items(),
        key=lambda kv: (rank_map.get(kv[0], 999), kv[0]),
    )
    return [{"dict_source": src, "entries": items} for src, items in ordered]


def compute_shards_hash(shards: list[Path]) -> str:
    h = hashlib.sha256()
    for path in shards:
        h.update(path.name.encode("utf-8"))
        with path.open("rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
    return h.hexdigest()


class DatabaseManager:
    """Unified database adapter for PostgreSQL (DeployVera) and SQLite (local fallback)."""

    def __init__(self) -> None:
        self.is_postgres = DATABASE_URL.startswith(("postgres://", "postgresql://"))
        self.backend_name = "postgres" if self.is_postgres else "sqlite"
        self.p = "%s" if self.is_postgres else "?"
        self._pg_pool: queue.LifoQueue[Any] = queue.LifoQueue(maxsize=4)
        self._sqlite_lock = threading.Lock()
        self._schema_lock = threading.Lock()
        self._schema_ready = False
        self.seeding = False
        self._seeding_en = False
        self._seeding_zh = False
        self.seed_error: str | None = None
        self.seed_status = "initializing"

    @contextmanager
    def connection(self, *, _init_step: bool = False) -> Iterator[Any]:
        if not _init_step and not self._schema_ready:
            self.ensure_schema()
        if self.is_postgres:
            import psycopg
            from psycopg.rows import dict_row

            conn = None
            try:
                while conn is None:
                    try:
                        cand = self._pg_pool.get_nowait()
                        if cand is not None and not cand.closed:
                            try:
                                cand.execute("SELECT 1")
                                cand.rollback()
                                conn = cand
                            except Exception:
                                try:
                                    cand.close()
                                except Exception:
                                    pass
                    except queue.Empty:
                        break

                if conn is None:
                    last_exc: Exception | None = None
                    for attempt in range(2):
                        try:
                            conn = psycopg.connect(
                                DATABASE_URL,
                                connect_timeout=12,
                                row_factory=dict_row,
                            )
                            break
                        except Exception as exc:
                            last_exc = exc
                            if attempt == 0:
                                time.sleep(0.8)
                    if conn is None and last_exc is not None:
                        raise last_exc
                yield conn
                try:
                    if not conn.closed:
                        conn.commit()
                        self._pg_pool.put_nowait(conn)
                        conn = None
                except queue.Full:
                    pass
            except Exception:
                if conn is not None and not conn.closed:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                raise
            finally:
                if conn is not None and not conn.closed:
                    try:
                        conn.close()
                    except Exception:
                        pass
        else:
            LOCAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            with self._sqlite_lock:
                conn = sqlite3.connect(str(LOCAL_DB_PATH), check_same_thread=False)
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA journal_mode = WAL")
                conn.execute("PRAGMA synchronous = NORMAL")
                try:
                    yield conn
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()

    def _rows_to_dicts(self, rows: list[Any]) -> list[dict[str, Any]]:
        return [dict(r) for r in rows]

    def ensure_schema(self) -> None:
        """Create tables and indexes safely if they do not exist."""
        if self._schema_ready:
            return
        with self._schema_lock:
            if self._schema_ready:
                return
            with self.connection(_init_step=True) as conn:
                if self.is_postgres:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            CREATE TABLE IF NOT EXISTS app_meta (
                              key TEXT PRIMARY KEY,
                              value TEXT NOT NULL
                            );
                            CREATE TABLE IF NOT EXISTS entries_en (
                              id SERIAL PRIMARY KEY,
                              word TEXT COLLATE "C" NOT NULL,
                              display_word TEXT NOT NULL,
                              dict_source TEXT NOT NULL,
                              phonetic TEXT NOT NULL DEFAULT '',
                              definition TEXT NOT NULL
                            );
                            CREATE INDEX IF NOT EXISTS idx_entries_en_word
                              ON entries_en (word);

                            CREATE TABLE IF NOT EXISTS entries_zh (
                              id SERIAL PRIMARY KEY,
                              word TEXT COLLATE "C" NOT NULL,
                              pinyin TEXT NOT NULL DEFAULT '',
                              dict_source TEXT NOT NULL,
                              definition TEXT NOT NULL
                            );
                            CREATE INDEX IF NOT EXISTS idx_entries_zh_word
                              ON entries_zh (word);

                            CREATE TABLE IF NOT EXISTS micro_cards (
                              id SERIAL PRIMARY KEY,
                              word TEXT NOT NULL,
                              phonetic TEXT NOT NULL DEFAULT '',
                              old_meaning TEXT NOT NULL,
                              new_meaning TEXT NOT NULL,
                              mnemonic TEXT NOT NULL DEFAULT '',
                              example TEXT NOT NULL DEFAULT '',
                              tags TEXT NOT NULL DEFAULT '',
                              interval_days INTEGER NOT NULL DEFAULT 0,
                              ease_factor DOUBLE PRECISION NOT NULL DEFAULT 2.5,
                              review_count INTEGER NOT NULL DEFAULT 0,
                              next_review_at BIGINT NOT NULL,
                              created_at BIGINT NOT NULL
                            );
                            CREATE INDEX IF NOT EXISTS idx_micro_cards_next_review
                              ON micro_cards (next_review_at);
                            CREATE INDEX IF NOT EXISTS idx_micro_cards_word
                              ON micro_cards (lower(word));
                            """
                        )
                else:
                    conn.executescript(
                        """
                        CREATE TABLE IF NOT EXISTS app_meta (
                          key TEXT PRIMARY KEY,
                          value TEXT NOT NULL
                        );
                        CREATE TABLE IF NOT EXISTS entries_en (
                          id INTEGER PRIMARY KEY AUTOINCREMENT,
                          word TEXT NOT NULL,
                          display_word TEXT NOT NULL,
                          dict_source TEXT NOT NULL,
                          phonetic TEXT NOT NULL DEFAULT '',
                          definition TEXT NOT NULL
                        );
                        CREATE INDEX IF NOT EXISTS idx_entries_en_word ON entries_en (word);

                        CREATE TABLE IF NOT EXISTS entries_zh (
                          id INTEGER PRIMARY KEY AUTOINCREMENT,
                          word TEXT NOT NULL,
                          pinyin TEXT NOT NULL DEFAULT '',
                          dict_source TEXT NOT NULL,
                          definition TEXT NOT NULL
                        );
                        CREATE INDEX IF NOT EXISTS idx_entries_zh_word ON entries_zh (word);

                        CREATE TABLE IF NOT EXISTS micro_cards (
                          id INTEGER PRIMARY KEY AUTOINCREMENT,
                          word TEXT NOT NULL,
                          phonetic TEXT NOT NULL DEFAULT '',
                          old_meaning TEXT NOT NULL,
                          new_meaning TEXT NOT NULL,
                          mnemonic TEXT NOT NULL DEFAULT '',
                          example TEXT NOT NULL DEFAULT '',
                          tags TEXT NOT NULL DEFAULT '',
                          interval_days INTEGER NOT NULL DEFAULT 0,
                          ease_factor REAL NOT NULL DEFAULT 2.5,
                          review_count INTEGER NOT NULL DEFAULT 0,
                          next_review_at INTEGER NOT NULL,
                          created_at INTEGER NOT NULL
                        );
                        CREATE INDEX IF NOT EXISTS idx_micro_cards_next_review ON micro_cards (next_review_at);
                        CREATE INDEX IF NOT EXISTS idx_micro_cards_word ON micro_cards (word);
                        """
                    )
            self._schema_ready = True

    def start_background_seed(self) -> None:
        """Seed or refresh dictionaries in background without blocking port binding."""
        self.seeding = True
        self.seed_status = "seeding"
        t = threading.Thread(target=self._seed_worker, daemon=True)
        t.start()

    def _seed_worker(self) -> None:
        try:
            for attempt in range(5):
                try:
                    self.ensure_schema()
                    break
                except Exception:
                    if attempt == 4:
                        raise
                    time.sleep(2 * (attempt + 1))

            self._seed_starter_cards_once()

            self._seeding_en = True
            try:
                self._sync_dict_shards(
                    table="entries_en",
                    prefix="seed_en",
                    hash_key="seed_en_hash",
                    columns=("word", "display_word", "dict_source", "phonetic", "definition"),
                    create_pg_sql="""
                        CREATE TABLE entries_en (
                          id SERIAL PRIMARY KEY,
                          word TEXT COLLATE "C" NOT NULL,
                          display_word TEXT NOT NULL,
                          dict_source TEXT NOT NULL,
                          phonetic TEXT NOT NULL DEFAULT '',
                          definition TEXT NOT NULL
                        )
                    """,
                )
            finally:
                self._seeding_en = False

            self._seeding_zh = True
            try:
                self._sync_dict_shards(
                    table="entries_zh",
                    prefix="seed_zh",
                    hash_key="seed_zh_hash",
                    columns=("word", "pinyin", "dict_source", "definition"),
                    create_pg_sql="""
                        CREATE TABLE entries_zh (
                          id SERIAL PRIMARY KEY,
                          word TEXT COLLATE "C" NOT NULL,
                          pinyin TEXT NOT NULL DEFAULT '',
                          dict_source TEXT NOT NULL,
                          definition TEXT NOT NULL
                        )
                    """,
                )
            finally:
                self._seeding_zh = False

            self.seed_status = "ready"
            self.seed_error = None
        except Exception as exc:
            self.seed_error = str(exc)
            self.seed_status = "error"
        finally:
            self._seeding_en = False
            self._seeding_zh = False
            self.seeding = False

    def _sync_dict_shards(
        self,
        table: str,
        prefix: str,
        hash_key: str,
        columns: tuple[str, ...],
        create_pg_sql: str,
    ) -> None:
        shards = sorted(DATA_DIR.glob(f"{prefix}*.jsonl.gz"))
        if not shards:
            return

        target_hash = compute_shards_hash(shards)
        p = self.p

        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT 1 AS has_row FROM {table} LIMIT 1")
            has_rows = cur.fetchone() is not None

            cur.execute(f"SELECT value FROM app_meta WHERE key = {p}", (hash_key,))
            meta_row = cur.fetchone()
            saved_hash = (meta_row["value"] if isinstance(meta_row, dict) else meta_row[0]) if meta_row else ""

            pg_collation_ok = True
            if self.is_postgres and has_rows:
                cur.execute(
                    """
                    SELECT collation_name
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = %s AND column_name = 'word'
                    """,
                    (table,),
                )
                col_row = cur.fetchone()
                if col_row and col_row.get("collation_name") != "C":
                    pg_collation_ok = False

            if has_rows and saved_hash == target_hash and pg_collation_ok:
                return

            col_sql = ", ".join(columns)
            idx_name = f"idx_{table}_word"

            if self.is_postgres:
                # Drop & recreate without index first to reclaim disk immediately and minimize sort memory
                cur.execute(f"DROP TABLE IF EXISTS {table}")
                cur.execute(create_pg_sql)
                with cur.copy(f"COPY {table} ({col_sql}) FROM STDIN") as copy:
                    for shard in shards:
                        with gzip.open(shard, "rt", encoding="utf-8") as gz:
                            for line in gz:
                                if not line.strip():
                                    continue
                                obj = json.loads(line)
                                copy.write_row(tuple(obj.get(col, "") for col in columns))
                cur.execute("SET LOCAL maintenance_work_mem = '16MB'")
                cur.execute(f"CREATE INDEX {idx_name} ON {table} (word)")
                cur.execute(
                    f"""
                    INSERT INTO app_meta (key, value) VALUES ({p}, {p})
                    ON CONFLICT (key) DO UPDATE SET value = excluded.value
                    """,
                    (hash_key, target_hash),
                )
            else:
                cur.execute(f"DROP INDEX IF EXISTS {idx_name}")
                cur.execute(f"DELETE FROM {table}")
                placeholders = ", ".join("?" for _ in columns)
                sql = f"INSERT INTO {table} ({col_sql}) VALUES ({placeholders})"
                batch: list[tuple[str, ...]] = []
                for shard in shards:
                    with gzip.open(shard, "rt", encoding="utf-8") as gz:
                        for line in gz:
                            if not line.strip():
                                continue
                            obj = json.loads(line)
                            batch.append(tuple(obj.get(col, "") for col in columns))
                            if len(batch) >= 5000:
                                cur.executemany(sql, batch)
                                batch.clear()
                if batch:
                    cur.executemany(sql, batch)
                cur.execute(f"CREATE INDEX {idx_name} ON {table} (word)")
                cur.execute(
                    f"""
                    INSERT INTO app_meta (key, value) VALUES ({p}, {p})
                    ON CONFLICT (key) DO UPDATE SET value = excluded.value
                    """,
                    (hash_key, target_hash),
                )

        if self.is_postgres:
            try:
                with self.connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(f"ANALYZE {table}")
            except Exception:
                pass

    def _seed_starter_cards_once(self) -> None:
        starter_path = DATA_DIR / "starter_microcards.json"
        if not starter_path.exists():
            return

        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT value FROM app_meta WHERE key = {self.p}", ("starter_cards_seeded",))
            if cur.fetchone() is not None:
                self._sanitize_legacy_starter_cards(cur, starter_path)
                return

            cur.execute("SELECT 1 AS has_row FROM micro_cards LIMIT 1")
            has_cards = cur.fetchone() is not None

            if not has_cards:
                payload = json.loads(starter_path.read_text(encoding="utf-8"))
                cards = payload.get("cards", [])
                now_sec = int(time.time())
                p = self.p
                sql = (
                    f"INSERT INTO micro_cards ("
                    f"word, phonetic, old_meaning, new_meaning, mnemonic, example, tags, "
                    f"interval_days, ease_factor, review_count, next_review_at, created_at"
                    f") VALUES ({', '.join([p] * 12)})"
                )
                rows = [
                    (
                        str(c.get("word", "")).strip(),
                        str(c.get("phonetic", "")).strip(),
                        str(c.get("old_meaning", "")).strip(),
                        str(c.get("new_meaning", "")).strip(),
                        str(c.get("mnemonic", "")).strip(),
                        str(c.get("example", "")).strip(),
                        str(c.get("tags", "")).strip(),
                        int(c.get("interval_days", 0)),
                        float(c.get("ease_factor", 2.5)),
                        int(c.get("review_count", 0)),
                        int(c.get("next_review_at", now_sec)),
                        int(c.get("created_at", now_sec)),
                    )
                    for c in cards
                    if str(c.get("word", "")).strip()
                ]
                if rows:
                    cur.executemany(sql, rows)

            cur.execute(
                f"""
                INSERT INTO app_meta (key, value) VALUES ({self.p}, {self.p})
                ON CONFLICT (key) DO UPDATE SET value = excluded.value
                """,
                ("starter_cards_seeded", "1"),
            )
            cur.execute(
                f"""
                INSERT INTO app_meta (key, value) VALUES ({self.p}, {self.p})
                ON CONFLICT (key) DO UPDATE SET value = excluded.value
                """,
                ("starter_cards_v2_cleaned", "1"),
            )

    def _sanitize_legacy_starter_cards(self, cur: Any, starter_path: Path) -> None:
        """One-time cleanup for early starter cards that carried regional/year markers, keeping SM-2 state intact."""
        cur.execute(f"SELECT value FROM app_meta WHERE key = {self.p}", ("starter_cards_v2_cleaned",))
        if cur.fetchone() is not None:
            return

        payload = json.loads(starter_path.read_text(encoding="utf-8"))
        by_word = {
            str(c.get("word") or "").strip().lower(): c
            for c in payload.get("cards", [])
            if str(c.get("word") or "").strip()
        }
        legacy_tokens = ("199" + "0", "199" + "2", "Fu" + "zhou", "Gu" + "shan", "West Lake", "\u798f\u5dde")
        cur.execute("SELECT id, word, mnemonic, example FROM micro_cards")
        p = self.p
        for row in cur.fetchall():
            r = dict(row)
            w_key = str(r.get("word") or "").strip().lower()
            replacement = by_word.get(w_key)
            if not replacement:
                continue
            combined = f"{r.get('mnemonic', '')} {r.get('example', '')}"
            if any(tok in combined for tok in legacy_tokens):
                cur.execute(
                    f"""
                    UPDATE micro_cards
                    SET old_meaning = {p}, new_meaning = {p}, mnemonic = {p}, example = {p}, tags = {p}
                    WHERE id = {p}
                    """,
                    (
                        str(replacement.get("old_meaning", "")).strip(),
                        str(replacement.get("new_meaning", "")).strip(),
                        str(replacement.get("mnemonic", "")).strip(),
                        str(replacement.get("example", "")).strip(),
                        str(replacement.get("tags", "")).strip(),
                        r["id"],
                    ),
                )

        cur.execute(
            f"""
            INSERT INTO app_meta (key, value) VALUES ({p}, {p})
            ON CONFLICT (key) DO UPDATE SET value = excluded.value
            """,
            ("starter_cards_v2_cleaned", "1"),
        )

    def get_health(self) -> dict[str, Any]:
        en_count = 0
        zh_count = 0
        db_ok = True
        if not (self.seeding and not self.is_postgres):
            try:
                with self.connection() as conn:
                    cur = conn.cursor()
                    if not self._seeding_en:
                        cur.execute("SELECT COUNT(*) AS c FROM entries_en")
                        row_en = cur.fetchone()
                        en_count = int((row_en["c"] if isinstance(row_en, dict) else row_en[0]) or 0)
                    if not self._seeding_zh:
                        cur.execute("SELECT COUNT(*) AS c FROM entries_zh")
                        row_zh = cur.fetchone()
                        zh_count = int((row_zh["c"] if isinstance(row_zh, dict) else row_zh[0]) or 0)
            except Exception:
                db_ok = False

        return {
            "ok": db_ok,
            "dbBackend": self.backend_name,
            "seeding": self.seeding,
            "seedingEn": self._seeding_en,
            "seedingZh": self._seeding_zh,
            "seedStatus": self.seed_status,
            "seedError": self.seed_error,
            "enReady": (not self._seeding_en) and en_count > 0,
            "enCount": en_count,
            "zhBound": True,
            "zhReady": (not self._seeding_zh) and zh_count > 0,
            "zhCount": zh_count,
        }

    def suggest_en(self, q: str, limit: int = 10) -> list[dict[str, Any]]:
        q_lower = q.strip().lower()
        if not q_lower or self._seeding_en:
            return []
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                f"""
                SELECT word, MIN(display_word) AS display_word
                FROM entries_en
                WHERE word >= {p} AND word < {p}
                GROUP BY word
                ORDER BY word ASC
                LIMIT {p}
                """,
                (q_lower, f"{q_lower}\uffff", limit),
            )
            return self._rows_to_dicts(cur.fetchall())

    def search_en(self, raw_query: str, limit: int = 20) -> dict[str, Any]:
        q = raw_query.strip()
        if not q:
            return {
                "query": "",
                "seeding": False,
                "exactGroups": [],
                "prefixMatches": [],
                "reverseMatches": [],
                "existingCard": None,
                "juniorHint": None,
            }

        q_lower = q.lower()
        junior_hint = lookup_junior_hint(q_lower)
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                f"SELECT * FROM micro_cards WHERE lower(word) = {p} ORDER BY id DESC LIMIT 1",
                (q_lower,),
            )
            card_row = cur.fetchone()
            existing_card = dict(card_row) if card_row else None

            if self._seeding_en:
                return {
                    "query": q,
                    "seeding": True,
                    "exactGroups": [],
                    "prefixMatches": [],
                    "reverseMatches": [],
                    "existingCard": existing_card,
                    "juniorHint": junior_hint,
                }

            cur.execute(
                f"SELECT id, word, display_word, dict_source, phonetic, definition FROM entries_en WHERE word = {p} LIMIT 60",
                (q_lower,),
            )
            exact_rows = self._rows_to_dicts(cur.fetchall())
            exact_groups = group_rows_by_source(exact_rows, EN_DICT_ORDER)

            cur.execute(
                f"""
                SELECT word, MIN(display_word) AS display_word, MAX(phonetic) AS phonetic
                FROM entries_en
                WHERE word >= {p} AND word < {p}
                GROUP BY word
                ORDER BY word ASC
                LIMIT {p}
                """,
                (q_lower, f"{q_lower}\uffff", limit),
            )
            prefix_matches = [
                r for r in self._rows_to_dicts(cur.fetchall()) if r["word"] != q_lower
            ]

            reverse_matches: list[dict[str, Any]] = []
            # Only fall back to scoped LIKE scan when B-Tree Chinese->English lookup found almost nothing
            if has_chinese_chars(q) and len(exact_rows) == 0 and len(prefix_matches) < 2:
                pattern = f"%{escape_like(q)}%"
                src_placeholders = ", ".join(p for _ in CORE_REVERSE_SOURCES)
                cur.execute(
                    f"""
                    SELECT id, word, display_word, dict_source, phonetic, definition
                    FROM entries_en
                    WHERE dict_source IN ({src_placeholders}) AND definition LIKE {p} ESCAPE '\\'
                    LIMIT {p}
                    """,
                    (*CORE_REVERSE_SOURCES, pattern, min(limit, 15)),
                )
                reverse_matches = self._rows_to_dicts(cur.fetchall())

        return {
            "query": q,
            "seeding": False,
            "exactGroups": exact_groups,
            "prefixMatches": prefix_matches,
            "reverseMatches": reverse_matches,
            "existingCard": existing_card,
            "juniorHint": junior_hint,
        }

    def search_zh(self, raw_query: str, limit: int = 20) -> dict[str, Any]:
        q = raw_query.strip()
        if not q:
            return {"available": True, "seeding": False, "query": "", "groups": [], "prefixMatches": []}
        if self._seeding_zh:
            return {"available": True, "seeding": True, "query": q, "groups": [], "prefixMatches": []}

        q_lower = q.lower()
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(
                f"SELECT id, word, pinyin, dict_source, definition FROM entries_zh WHERE word = {p} LIMIT 40",
                (q_lower,),
            )
            exact_rows = self._rows_to_dicts(cur.fetchall())
            groups = group_rows_by_source(exact_rows, ZH_DICT_ORDER)

            cur.execute(
                f"""
                SELECT word, MAX(pinyin) AS pinyin
                FROM entries_zh
                WHERE word >= {p} AND word < {p}
                GROUP BY word
                ORDER BY length(word) ASC, word ASC
                LIMIT {p}
                """,
                (q_lower, f"{q_lower}\uffff", limit),
            )
            prefix_matches = [
                r for r in self._rows_to_dicts(cur.fetchall()) if r["word"] != q_lower
            ]

        return {
            "available": True,
            "seeding": False,
            "query": q,
            "groups": groups,
            "prefixMatches": prefix_matches,
        }

    def lookup_phonetics(self, words: list[str]) -> dict[str, str]:
        if self._seeding_en:
            return {}
        clean_words = sorted({w.strip().lower() for w in words if w.strip()})[:150]
        if not clean_words:
            return {}

        p = self.p
        result: dict[str, str] = {}
        try:
            with self.connection() as conn:
                cur = conn.cursor()
                placeholders = ", ".join(p for _ in clean_words)
                cur.execute(
                    f"""
                    SELECT word, dict_source, phonetic
                    FROM entries_en
                    WHERE word IN ({placeholders}) AND phonetic <> ''
                    """,
                    tuple(clean_words),
                )
                rank_map = {name: idx for idx, name in enumerate(EN_DICT_ORDER)}
                best_rank: dict[str, int] = {}
                for row in self._rows_to_dicts(cur.fetchall()):
                    w = row["word"]
                    r = rank_map.get(row["dict_source"], 999)
                    if w not in result or r < best_rank[w]:
                        result[w] = row["phonetic"]
                        best_rank[w] = r
        except Exception:
            return {}
        return result

    def list_cards(self, status: str = "all", tag: str = "", q: str = "") -> dict[str, Any]:
        now_sec = int(time.time())
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM micro_cards ORDER BY next_review_at ASC, id DESC")
            all_cards = self._rows_to_dicts(cur.fetchall())

        due_count = 0
        mastered_count = 0
        tag_set: set[str] = set()
        for c in all_cards:
            is_due = int(c["next_review_at"]) <= now_sec
            if is_due:
                due_count += 1
            elif int(c["interval_days"]) >= 6:
                mastered_count += 1
            if c.get("tags"):
                for t in re.split(r"[,，]", c["tags"]):
                    clean = t.strip()
                    if clean:
                        tag_set.add(clean)

        q_lower = q.strip().lower()
        tag_lower = tag.strip().lower()
        filtered: list[dict[str, Any]] = []
        for c in all_cards:
            if status == "due" and int(c["next_review_at"]) > now_sec:
                continue
            if status == "mastered" and not (
                int(c["interval_days"]) >= 6 and int(c["next_review_at"]) > now_sec
            ):
                continue
            if tag_lower:
                card_tags = [x.strip().lower() for x in re.split(r"[,，]", c.get("tags") or "") if x.strip()]
                if tag_lower not in card_tags:
                    continue
            if q_lower:
                hay = f"{c['word']} {c['old_meaning']} {c['new_meaning']} {c['mnemonic']} {c['tags']}".lower()
                if q_lower not in hay:
                    continue
            filtered.append(c)

        return {
            "cards": filtered,
            "dueCount": due_count,
            "masteredCount": mastered_count,
            "totalCount": len(all_cards),
            "tags": sorted(tag_set),
        }

    def create_card(self, payload: dict[str, Any]) -> dict[str, Any]:
        now_sec = int(time.time())
        p = self.p
        phonetic = str(payload.get("phonetic") or "").strip()
        if not phonetic:
            phonetic = self.lookup_phonetics([payload["word"]]).get(payload["word"].lower(), "")
        params = (
            payload["word"],
            phonetic,
            payload.get("old_meaning", ""),
            payload.get("new_meaning", ""),
            payload.get("mnemonic", ""),
            payload.get("example", ""),
            payload.get("tags", ""),
            now_sec,
            now_sec,
        )
        with self.connection() as conn:
            cur = conn.cursor()
            if self.is_postgres:
                cur.execute(
                    f"""
                    INSERT INTO micro_cards (
                      word, phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                      interval_days, ease_factor, review_count, next_review_at, created_at
                    ) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, 0, 2.5, 0, {p}, {p})
                    RETURNING *
                    """,
                    params,
                )
                return dict(cur.fetchone())
            else:
                cur.execute(
                    f"""
                    INSERT INTO micro_cards (
                      word, phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                      interval_days, ease_factor, review_count, next_review_at, created_at
                    ) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, 0, 2.5, 0, {p}, {p})
                    """,
                    params,
                )
                cur.execute("SELECT * FROM micro_cards WHERE id = ?", (cur.lastrowid,))
                return dict(cur.fetchone())

    def batch_upsert_cards(
        self,
        items: list[dict[str, Any]],
        duplicate_mode: str = "skip",
    ) -> dict[str, Any]:
        """Batch create or merge MicroCards while preserving SM-2 progress on existing cards."""
        cleaned: list[dict[str, str]] = []
        for item in items[:200]:
            if not isinstance(item, dict):
                continue
            word = str(item.get("word") or "").strip()
            old_m = str(item.get("old_meaning") or "").strip()
            new_m = str(item.get("new_meaning") or "").strip()
            if not word or (not old_m and not new_m):
                continue
            cleaned.append({
                "word": word,
                "phonetic": str(item.get("phonetic") or "").strip(),
                "old_meaning": old_m,
                "new_meaning": new_m,
                "mnemonic": str(item.get("mnemonic") or "").strip(),
                "example": str(item.get("example") or "").strip(),
                "tags": str(item.get("tags") or "").strip(),
            })

        if not cleaned:
            return {"inserted": 0, "updated": 0, "skipped": 0, "total": 0}

        missing_ph_words = [c["word"] for c in cleaned if not c["phonetic"]]
        ph_map = self.lookup_phonetics(missing_ph_words)

        now_sec = int(time.time())
        p = self.p
        inserted = 0
        updated = 0
        skipped = 0

        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM micro_cards")
            existing_by_word: dict[str, dict[str, Any]] = {}
            for row in cur.fetchall():
                r = dict(row)
                existing_by_word[r["word"].strip().lower()] = r

            for item in cleaned:
                key = item["word"].lower()
                ph = item["phonetic"] or ph_map.get(key, "")
                existing = existing_by_word.get(key)

                if existing:
                    if duplicate_mode != "merge":
                        skipped += 1
                        continue
                    merged_tags = existing.get("tags") or ""
                    if item["tags"]:
                        merged_parts = [t.strip() for t in re.split(r"[,，]", merged_tags) if t.strip()]
                        for t in re.split(r"[,，]", item["tags"]):
                            ct = t.strip()
                            if ct and ct not in merged_parts:
                                merged_parts.append(ct)
                        merged_tags = ", ".join(merged_parts)

                    cur.execute(
                        f"""
                        UPDATE micro_cards
                        SET phonetic = {p}, old_meaning = {p}, new_meaning = {p},
                            mnemonic = {p}, example = {p}, tags = {p}
                        WHERE id = {p}
                        """,
                        (
                            ph or existing.get("phonetic") or "",
                            item["old_meaning"] or existing.get("old_meaning") or "",
                            item["new_meaning"] or existing.get("new_meaning") or "",
                            item["mnemonic"] or existing.get("mnemonic") or "",
                            item["example"] or existing.get("example") or "",
                            merged_tags,
                            existing["id"],
                        ),
                    )
                    updated += 1
                else:
                    cur.execute(
                        f"""
                        INSERT INTO micro_cards (
                          word, phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                          interval_days, ease_factor, review_count, next_review_at, created_at
                        ) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, 0, 2.5, 0, {p}, {p})
                        """,
                        (
                            item["word"],
                            ph,
                            item["old_meaning"],
                            item["new_meaning"],
                            item["mnemonic"],
                            item["example"],
                            item["tags"],
                            now_sec,
                            now_sec,
                        ),
                    )
                    existing_by_word[key] = {"id": -1, **item}
                    inserted += 1

        return {
            "inserted": inserted,
            "updated": updated,
            "skipped": skipped,
            "total": inserted + updated,
        }

    def bulk_update_cards(self, card_ids: list[int], action: str, tag: str = "") -> dict[str, int]:
        clean_ids = sorted({int(x) for x in card_ids if int(x) > 0})[:500]
        if not clean_ids:
            return {"affected": 0}

        p = self.p
        placeholders = ", ".join(p for _ in clean_ids)
        now_sec = int(time.time())

        with self.connection() as conn:
            cur = conn.cursor()
            if action == "delete":
                cur.execute(f"DELETE FROM micro_cards WHERE id IN ({placeholders})", tuple(clean_ids))
                return {"affected": cur.rowcount}

            if action == "reset_due":
                cur.execute(
                    f"UPDATE micro_cards SET next_review_at = {p} WHERE id IN ({placeholders})",
                    (now_sec, *clean_ids),
                )
                return {"affected": cur.rowcount}

            if action == "add_tag":
                new_tags = [t.strip() for t in re.split(r"[,，]", tag) if t.strip()]
                if not new_tags:
                    raise ValueError("请填写要添加的标签")
                cur.execute(
                    f"SELECT id, tags FROM micro_cards WHERE id IN ({placeholders})",
                    tuple(clean_ids),
                )
                rows = self._rows_to_dicts(cur.fetchall())
                affected = 0
                for row in rows:
                    parts = [t.strip() for t in re.split(r"[,，]", row.get("tags") or "") if t.strip()]
                    changed = False
                    for nt in new_tags:
                        if nt not in parts:
                            parts.append(nt)
                            changed = True
                    if changed:
                        cur.execute(
                            f"UPDATE micro_cards SET tags = {p} WHERE id = {p}",
                            (", ".join(parts), row["id"]),
                        )
                        affected += 1
                return {"affected": affected}

        raise ValueError("不支持的批量操作")

    def update_card(self, card_id: int, body: dict[str, Any]) -> dict[str, Any] | None:
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT * FROM micro_cards WHERE id = {p}", (card_id,))
            row = cur.fetchone()
            if row is None:
                return None
            existing = dict(row)

            word = str(body.get("word", existing["word"])).strip()
            if not word:
                raise ValueError("单词不能为空")

            cur.execute(
                f"""
                UPDATE micro_cards
                SET word = {p}, phonetic = {p}, old_meaning = {p}, new_meaning = {p},
                    mnemonic = {p}, example = {p}, tags = {p}
                WHERE id = {p}
                """,
                (
                    word,
                    str(body.get("phonetic", existing["phonetic"])).strip(),
                    str(body.get("old_meaning", existing["old_meaning"])).strip(),
                    str(body.get("new_meaning", existing["new_meaning"])).strip(),
                    str(body.get("mnemonic", existing["mnemonic"])).strip(),
                    str(body.get("example", existing["example"])).strip(),
                    str(body.get("tags", existing["tags"])).strip(),
                    card_id,
                ),
            )
            cur.execute(f"SELECT * FROM micro_cards WHERE id = {p}", (card_id,))
            return dict(cur.fetchone())

    def delete_card(self, card_id: int) -> bool:
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(f"DELETE FROM micro_cards WHERE id = {p}", (card_id,))
            return cur.rowcount > 0

    def review_card(self, card_id: int, rating: str) -> dict[str, Any] | None:
        p = self.p
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(f"SELECT * FROM micro_cards WHERE id = {p}", (card_id,))
            row = cur.fetchone()
            if row is None:
                return None
            card = dict(row)
            nxt = compute_next_review(card, rating)
            cur.execute(
                f"""
                UPDATE micro_cards
                SET interval_days = {p}, ease_factor = {p}, review_count = {p}, next_review_at = {p}
                WHERE id = {p}
                """,
                (
                    nxt["interval_days"],
                    nxt["ease_factor"],
                    nxt["review_count"],
                    nxt["next_review_at"],
                    card_id,
                ),
            )
            cur.execute(f"SELECT * FROM micro_cards WHERE id = {p}", (card_id,))
            updated = dict(cur.fetchone())
            return {"card": updated, "intervalLabel": nxt["intervalLabel"]}

    def export_cards(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM micro_cards ORDER BY id ASC")
            return self._rows_to_dicts(cur.fetchall())

    def import_cards(self, cards: list[dict[str, Any]], mode: str = "merge") -> dict[str, int]:
        now_sec = int(time.time())
        p = self.p
        inserted = 0
        updated = 0

        with self.connection() as conn:
            cur = conn.cursor()
            existing_by_word: dict[str, int] = {}
            if mode == "replace":
                cur.execute("DELETE FROM micro_cards")
            else:
                cur.execute("SELECT id, lower(word) AS w FROM micro_cards")
                for row in cur.fetchall():
                    r = dict(row)
                    existing_by_word[r["w"]] = int(r["id"])

            for item in cards:
                if not isinstance(item, dict):
                    continue
                word = str(item.get("word") or "").strip()
                if not word:
                    continue
                phonetic = str(item.get("phonetic") or "").strip()
                old_meaning = str(item.get("old_meaning") or "").strip()
                new_meaning = str(item.get("new_meaning") or "").strip()
                mnemonic = str(item.get("mnemonic") or "").strip()
                example = str(item.get("example") or "").strip()
                tags = str(item.get("tags") or "").strip()
                interval_days = int(item.get("interval_days") or 0)
                ease_factor = float(item.get("ease_factor") or 2.5)
                review_count = int(item.get("review_count") or 0)
                next_review_at = int(item.get("next_review_at") or now_sec)
                created_at = int(item.get("created_at") or now_sec)

                existing_id = existing_by_word.get(word.lower()) if mode == "merge" else None
                if existing_id:
                    cur.execute(
                        f"""
                        UPDATE micro_cards
                        SET phonetic = {p}, old_meaning = {p}, new_meaning = {p}, mnemonic = {p},
                            example = {p}, tags = {p}, interval_days = {p}, ease_factor = {p},
                            review_count = {p}, next_review_at = {p}
                        WHERE id = {p}
                        """,
                        (
                            phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                            interval_days, ease_factor, review_count, next_review_at, existing_id,
                        ),
                    )
                    updated += 1
                else:
                    cur.execute(
                        f"""
                        INSERT INTO micro_cards (
                          word, phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                          interval_days, ease_factor, review_count, next_review_at, created_at
                        ) VALUES ({', '.join([p] * 12)})
                        """,
                        (
                            word, phonetic, old_meaning, new_meaning, mnemonic, example, tags,
                            interval_days, ease_factor, review_count, next_review_at, created_at,
                        ),
                    )
                    inserted += 1

            cur.execute(
                f"""
                INSERT INTO app_meta (key, value) VALUES ({p}, {p})
                ON CONFLICT (key) DO UPDATE SET value = excluded.value
                """,
                ("starter_cards_seeded", "1"),
            )

        return {
            "inserted": inserted,
            "updated": updated,
            "imported": inserted + updated,
            "total": inserted + updated,
        }
