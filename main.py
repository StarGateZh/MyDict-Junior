from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from app.auth import is_auth_enabled, verify_session_request
from app.config import ENABLE_OPENAPI_DOCS, HOST, PORT, PUBLIC_DIR
from app.db import DatabaseManager
from app.routes import create_api_router

PUBLIC_API_PATHS = {"/api/health", "/api/auth"}

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "media-src 'self' https://dict.youdao.com blob:; "
    "connect-src 'self'; "
    "font-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'self'"
)


def create_app() -> FastAPI:
    db = DatabaseManager()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            db.ensure_schema()
        except Exception:
            pass
        db.start_background_seed()
        yield

    application = FastAPI(
        title="MyDict · 英语分级复习与微卡片",
        lifespan=lifespan,
        docs_url="/docs" if ENABLE_OPENAPI_DOCS else None,
        redoc_url="/redoc" if ENABLE_OPENAPI_DOCS else None,
        openapi_url="/openapi.json" if ENABLE_OPENAPI_DOCS else None,
    )
    application.state.db = db

    @application.middleware("http")
    async def security_and_auth_middleware(request: Request, call_next) -> Response:
        path = request.url.path
        if request.method != "OPTIONS" and path.startswith("/api/") and path not in PUBLIC_API_PATHS:
            if is_auth_enabled() and not verify_session_request(request):
                return JSONResponse(
                    {"error": "请先输入访问密码解锁", "authRequired": True},
                    status_code=401,
                )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
        is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
        if is_https:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if not path.startswith("/api/"):
            if path.endswith((".png", ".ico", ".svg")):
                response.headers.setdefault("Cache-Control", "public, max-age=86400")
            else:
                response.headers.setdefault("Cache-Control", "no-cache")
        return response

    application.include_router(create_api_router(db))
    if PUBLIC_DIR.is_dir():
        application.mount("/", StaticFiles(directory=str(PUBLIC_DIR), html=True), name="static")
    return application


app = create_app()
application = app

if __name__ == "__main__":
    uvicorn.run("main:app", host=HOST, port=PORT)
