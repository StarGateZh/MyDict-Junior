from __future__ import annotations

import time
from typing import Any


def compute_next_review(card: dict[str, Any], rating: str, now_sec: int | None = None) -> dict[str, Any]:
    """Simplified SM-2 spaced repetition calculation (timestamps in Unix seconds)."""
    now = now_sec if now_sec is not None else int(time.time())
    prev_interval = int(card.get("interval_days") or 0)
    prev_ef = float(card.get("ease_factor") or 2.5)
    prev_count = int(card.get("review_count") or 0)
    review_count = prev_count + 1

    if rating == "again":
        interval_days = 0
        ease_factor = max(1.3, round(prev_ef - 0.2, 2))
        next_review_at = now + 10 * 60
        interval_label = "10 分钟后重现"
    elif rating == "hard":
        interval_days = 1 if prev_count == 0 else max(1, round(prev_interval * 1.2))
        ease_factor = max(1.3, round(prev_ef - 0.15, 2))
        next_review_at = now + interval_days * 86400
        interval_label = f"{interval_days} 天后复习"
    elif rating == "good":
        if prev_count == 0:
            interval_days = 1
        elif prev_count == 1:
            interval_days = 6
        else:
            interval_days = max(1, round(prev_interval * prev_ef))
        ease_factor = min(3.0, max(1.3, round(prev_ef + 0.05, 2)))
        next_review_at = now + interval_days * 86400
        interval_label = f"{interval_days} 天后复习"
    else:
        raise ValueError("Invalid rating; expected again, hard, or good")

    return {
        "interval_days": interval_days,
        "ease_factor": ease_factor,
        "review_count": review_count,
        "next_review_at": next_review_at,
        "intervalLabel": interval_label,
    }
