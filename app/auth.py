from __future__ import annotations

import hashlib
import hmac
import threading
import time
from collections import deque
from urllib.parse import quote, unquote

from fastapi import Request, Response

from app.config import APP_PASSWORD, SESSION_SECRET

COOKIE_NAME = "mydict_junior_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 14  # 14 days

_RATE_LOCK = threading.Lock()
_FAILED_ATTEMPTS: dict[str, deque[float]] = {}
_AUTH_WINDOW_SECONDS = 60.0
_AUTH_MAX_FAILS = 8


def is_auth_enabled() -> bool:
    return len(APP_PASSWORD) > 0


def client_ip_from_request(request: Request) -> str:
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    if xff:
        return xff.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def is_rate_limited(ip: str) -> bool:
    now = time.monotonic()
    with _RATE_LOCK:
        dq = _FAILED_ATTEMPTS.get(ip)
        if not dq:
            return False
        while dq and now - dq[0] > _AUTH_WINDOW_SECONDS:
            dq.popleft()
        if not dq:
            _FAILED_ATTEMPTS.pop(ip, None)
            return False
        return len(dq) >= _AUTH_MAX_FAILS


def record_failed_attempt(ip: str) -> None:
    now = time.monotonic()
    with _RATE_LOCK:
        dq = _FAILED_ATTEMPTS.setdefault(ip, deque())
        while dq and now - dq[0] > _AUTH_WINDOW_SECONDS:
            dq.popleft()
        dq.append(now)


def clear_failed_attempts(ip: str) -> None:
    with _RATE_LOCK:
        _FAILED_ATTEMPTS.pop(ip, None)


def verify_password(candidate: str) -> bool:
    if not is_auth_enabled():
        return True
    return hmac.compare_digest(candidate.encode("utf-8"), APP_PASSWORD.encode("utf-8"))


def _sign_payload(payload: str) -> str:
    secret = f"{APP_PASSWORD}::{SESSION_SECRET}".encode("utf-8")
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def set_session_cookie(response: Response, request: Request) -> None:
    exp = int(time.time()) + SESSION_TTL_SECONDS
    payload = str(exp)
    token = f"{payload}.{_sign_payload(payload)}"
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        key=COOKIE_NAME,
        value=quote(token, safe=""),
        max_age=SESSION_TTL_SECONDS,
        path="/",
        httponly=True,
        samesite="lax",
        secure=is_https,
    )


def clear_session_cookie(response: Response, request: Request) -> None:
    is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=is_https,
    )


def verify_session_request(request: Request) -> bool:
    if not is_auth_enabled():
        return True
    raw_token = request.cookies.get(COOKIE_NAME)
    if not raw_token:
        return False
    token = unquote(raw_token)
    if "." not in token:
        return False
    payload, sig = token.split(".", 1)
    try:
        exp = int(payload)
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    expected = _sign_payload(payload)
    return hmac.compare_digest(sig, expected)
