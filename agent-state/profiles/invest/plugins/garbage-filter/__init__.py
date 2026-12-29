"""garbage-filter: hard exit-sanitizer for outgoing replies and tool results.

Root cause it prevents (2026-12-28 us-preopen incident): a Google News RSS
redirect URL (news.google.com/rss/articles/<~15KB base64 token>) was pasted
into a delivered report; Telegram chunked the 20k-char payload into 6
messages, most of them base64 garbage.

Two hooks:
  - transform_tool_result: scrub at the source (search/extract results) so
    the model never sees the unusable tokens.
  - transform_llm_output: last-mile scrub of the final reply before delivery.
"""

from __future__ import annotations

import re
from typing import Any, Optional

_GNEWS = re.compile(r"https?://news\.google\.com/rss/articles/[^\s\"'\)\]>]+")
_DATAURI = re.compile(r"data:[^\s\"'<)]*base64,[A-Za-z0-9+/=]{80,}")
_LONG_MD = re.compile(r"\[([^\]\n]*)\]\((https?://\S{300,})\)")
_LONG_BARE = re.compile(r"https?://[^\s\"'\)<]{500,}")

_NOTE_LINK = "（連結過長已移除）"
_NOTE_GNEWS = "（Google News 跳轉連結，請以原始網站連結為準）"
_NOTE_IMG = "（內嵌圖片資料已移除）"


def _scrub(text: str):
    if not isinstance(text, str) or "http" not in text and "base64," not in text:
        return None
    out = text
    out = _GNEWS.sub(_NOTE_GNEWS, out)
    out = _LONG_MD.sub(lambda m: m.group(1) if m.group(1).strip() else _NOTE_LINK, out)
    out = _DATAURI.sub(_NOTE_IMG, out)
    out = _LONG_BARE.sub(_NOTE_LINK, out)
    return out if out != text else None


def _on_llm_output(response_text: Any = None, **_: Any) -> Optional[str]:
    return _scrub(response_text) if isinstance(response_text, str) else None


def _on_tool_result(tool_name: str = "", args: Any = None, result: Any = None, **_: Any) -> Optional[str]:
    return _scrub(result) if isinstance(result, str) else None


def register(ctx) -> None:
    ctx.register_hook("transform_llm_output", _on_llm_output)
    ctx.register_hook("transform_tool_result", _on_tool_result)
