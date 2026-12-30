from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Query, Request, Response
from fastapi.responses import JSONResponse

from app.auth import (
    clear_failed_attempts,
    clear_session_cookie,
    client_ip_from_request,
    is_auth_enabled,
    is_rate_limited,
    record_failed_attempt,
    set_session_cookie,
    verify_password,
    verify_session_request,
)
from app.curriculum import get_curriculum_payload
from app.db import DatabaseManager
from app.tts import synthesize_tts


def _escape_md_cell(val: str) -> str:
    return val.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _cards_to_markdown(cards: list[dict[str, Any]]) -> str:
    lines = [
        "# MyDict Junior 英语复习微卡片导出表",
        "",
        f"共 {len(cards)} 张微卡片（课本基础义 → 现代/实用新义 → 记忆提示）。",
        "",
        "| 单词 / 短语 | 音标 | 课本基础义（旧意） | 现代/实用义（新意） | 记忆提示 / 类比 | 标签 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for c in cards:
        lines.append(
            f"| {_escape_md_cell(str(c.get('word', '')))} "
            f"| {_escape_md_cell(str(c.get('phonetic', '')))} "
            f"| {_escape_md_cell(str(c.get('old_meaning', '')))} "
            f"| {_escape_md_cell(str(c.get('new_meaning', '')))} "
            f"| {_escape_md_cell(str(c.get('mnemonic', '')))} "
            f"| {_escape_md_cell(str(c.get('tags', '')))} |"
        )
    lines.append("")
    return "\n".join(lines)


def create_api_router(db: DatabaseManager) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/health")
    def health() -> dict[str, Any]:
        info = db.get_health()
        info["authRequired"] = is_auth_enabled()
        info["ttsEngine"] = "edge-tts"
        return info

    @router.get("/auth")
    def auth_status(request: Request) -> dict[str, Any]:
        auth_req = is_auth_enabled()
        return {
            "authRequired": auth_req,
            "authenticated": verify_session_request(request) if auth_req else True,
        }

    @router.post("/auth")
    async def auth_action(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        if isinstance(body, dict) and body.get("action") == "logout":
            res = JSONResponse({"ok": True, "authenticated": False})
            clear_session_cookie(res, request)
            return res

        if not is_auth_enabled():
            return JSONResponse({"ok": True, "authRequired": False, "authenticated": True})

        ip = client_ip_from_request(request)
        if is_rate_limited(ip):
            return JSONResponse(
                {"error": "密码错误次数过多，请 1 分钟后再试", "authenticated": False},
                status_code=429,
            )

        password = str(body.get("password") or "") if isinstance(body, dict) else ""
        if not verify_password(password):
            record_failed_attempt(ip)
            return JSONResponse({"error": "访问密码错误", "authenticated": False}, status_code=401)

        clear_failed_attempts(ip)
        res = JSONResponse({"ok": True, "authRequired": True, "authenticated": True})
        set_session_cookie(res, request)
        return res

    @router.get("/curriculum")
    def curriculum() -> dict[str, Any]:
        return get_curriculum_payload()

    @router.get("/en/search")
    def search_en(q: str = "", limit: int = Query(default=20, ge=1, le=50)) -> dict[str, Any]:
        return db.search_en(q, limit)

    @router.get("/en/suggest")
    def suggest_en(q: str = "", limit: int = Query(default=10, ge=1, le=20)) -> dict[str, Any]:
        return {"query": q, "suggestions": db.suggest_en(q, limit)}

    @router.get("/zh/search")
    def search_zh(q: str = "", limit: int = Query(default=20, ge=1, le=40)) -> dict[str, Any]:
        return db.search_zh(q, limit)

    @router.get("/cards")
    def list_cards(due: str = "", status: str = "", tag: str = "", q: str = "") -> dict[str, Any]:
        effective_status = status or ("due" if due == "1" else "all")
        return db.list_cards(status=effective_status, tag=tag, q=q)

    @router.post("/cards", status_code=201)
    async def create_card(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        word = str(body.get("word") or "").strip() if isinstance(body, dict) else ""
        old_meaning = str(body.get("old_meaning") or "").strip() if isinstance(body, dict) else ""
        new_meaning = str(body.get("new_meaning") or "").strip() if isinstance(body, dict) else ""

        if not word:
            return JSONResponse({"error": "单词不能为空"}, status_code=400)
        if not old_meaning and not new_meaning:
            return JSONResponse({"error": "请至少填写「旧意」或「新意」"}, status_code=400)

        card = db.create_card({
            "word": word,
            "phonetic": str(body.get("phonetic") or "").strip(),
            "old_meaning": old_meaning,
            "new_meaning": new_meaning,
            "mnemonic": str(body.get("mnemonic") or "").strip(),
            "example": str(body.get("example") or "").strip(),
            "tags": str(body.get("tags") or "").strip(),
        })
        return JSONResponse({"card": card}, status_code=201)

    @router.post("/cards/batch")
    async def batch_cards(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        if not isinstance(body, dict) or not isinstance(body.get("cards"), list):
            return JSONResponse({"error": "缺少 cards 列表"}, status_code=400)

        duplicate_mode = "merge" if body.get("duplicateMode") == "merge" else "skip"
        res = db.batch_upsert_cards(body["cards"], duplicate_mode=duplicate_mode)
        return JSONResponse({"ok": True, "duplicateMode": duplicate_mode, **res})

    @router.post("/cards/bulk")
    async def bulk_cards_action(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        if not isinstance(body, dict) or not isinstance(body.get("ids"), list):
            return JSONResponse({"error": "缺少卡片 ids"}, status_code=400)

        action = str(body.get("action") or "").strip()
        tag = str(body.get("tag") or "").strip()
        try:
            ids = [int(x) for x in body["ids"]]
            res = db.bulk_update_cards(ids, action=action, tag=tag)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

        return JSONResponse({"ok": True, "action": action, **res})

    @router.put("/cards/{card_id}")
    async def update_card(card_id: int, request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        try:
            updated = db.update_card(card_id, body if isinstance(body, dict) else {})
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

        if updated is None:
            return JSONResponse({"error": "微卡片不存在"}, status_code=404)
        return JSONResponse({"card": updated})

    @router.delete("/cards/{card_id}")
    def delete_card(card_id: int) -> Response:
        if not db.delete_card(card_id):
            return JSONResponse({"error": "微卡片不存在"}, status_code=404)
        return JSONResponse({"ok": True, "deletedId": card_id})

    @router.post("/cards/{card_id}/review")
    async def review_card(card_id: int, request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 请求体"}, status_code=400)

        rating = body.get("rating") if isinstance(body, dict) else None
        if rating not in ("again", "hard", "good"):
            return JSONResponse({"error": "rating 必须是 again / hard / good 之一"}, status_code=400)

        res = db.review_card(card_id, rating)
        if res is None:
            return JSONResponse({"error": "微卡片不存在"}, status_code=404)
        return JSONResponse(res)

    @router.get("/export")
    def export_cards(format: str = "json") -> Response:
        cards = db.export_cards()
        if format == "md":
            return Response(
                content=_cards_to_markdown(cards),
                media_type="text/markdown; charset=utf-8",
                headers={
                    "Content-Disposition": 'attachment; filename="mydict-junior-cards.md"',
                    "Cache-Control": "no-store",
                },
            )

        payload = {"version": 1, "count": len(cards), "cards": cards}
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="mydict-junior-cards-backup.json"',
                "Cache-Control": "no-store",
            },
        )

    @router.post("/import")
    async def import_cards(request: Request) -> Response:
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "无效的 JSON 备份格式"}, status_code=400)

        if isinstance(body, list):
            cards = body
            mode = "merge"
        elif isinstance(body, dict) and isinstance(body.get("cards"), list):
            cards = body["cards"]
            mode = "replace" if body.get("mode") == "replace" else "merge"
        else:
            return JSONResponse({"error": "备份 JSON 缺少 cards 数组"}, status_code=400)

        res = db.import_cards(cards, mode=mode)
        return JSONResponse({"ok": True, "mode": mode, **res})

    @router.get("/tts")
    async def tts_proxy(text: str = "", accent: str = "us", speed: str = "normal") -> Response:
        clean = text.strip()
        if not clean or len(clean) > 160:
            return JSONResponse({"error": "text 参数无效"}, status_code=400)
        if accent not in ("us", "uk", "zh"):
            accent = "us"
        if speed not in ("normal", "slow"):
            speed = "normal"

        audio = await synthesize_tts(clean, accent=accent, speed=speed)
        if not audio:
            return JSONResponse({"error": "TTS 服务暂时不可用，请使用兜底发音"}, status_code=503)

        return Response(
            content=audio,
            media_type="audio/mpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    return router
