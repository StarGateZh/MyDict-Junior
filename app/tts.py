from __future__ import annotations

import asyncio
from collections import OrderedDict
import edge_tts

VOICE_MAP = {
    "us": "en-US-AriaNeural",
    "uk": "en-GB-SoniaNeural",
    "zh": "zh-CN-XiaoxiaoNeural",
}

_MAX_CACHE_ITEMS = 128
_tts_cache: OrderedDict[tuple[str, str, str], bytes] = OrderedDict()


async def synthesize_tts(text: str, accent: str = "us", speed: str = "normal") -> bytes | None:
    """Generate MP3 speech audio via edge-tts with optional slow beginner cadence."""
    clean = text.strip()
    if not clean or len(clean) > 160:
        return None

    voice = VOICE_MAP.get(accent, VOICE_MAP["us"])
    rate_flag = "-20%" if speed == "slow" else "+0%"
    cache_key = (voice, rate_flag, clean.lower())
    if cache_key in _tts_cache:
        _tts_cache.move_to_end(cache_key)
        return _tts_cache[cache_key]

    try:
        async def _generate() -> bytes:
            communicate = edge_tts.Communicate(clean, voice, rate=rate_flag)
            chunks: list[bytes] = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
            return b"".join(chunks)

        audio = await asyncio.wait_for(_generate(), timeout=5.5)
        if not audio:
            return None

        _tts_cache[cache_key] = audio
        _tts_cache.move_to_end(cache_key)
        while len(_tts_cache) > _MAX_CACHE_ITEMS:
            _tts_cache.popitem(last=False)
        return audio
    except Exception:
        return None
