"""Chuẩn hoá text trước khi đưa vào TTS, để TTS không đọc ký hiệu thành âm.

Prompt đã cấm markdown và "4-6", nhưng LLM đôi khi vẫn trả danh sách gạch đầu dòng (đã gặp
khi hỏi gộp nhiều lỗi). Lớp này chặn ở phía TTS, độc lập với LLM:

- ``strip_markdown`` của Pipecat bỏ gạch đầu dòng, ``**``, ``#``...
- ``speakable_vi`` đổi khoảng số "6-8"/"6–8" thành "6 đến 8", số hiệu văn bản
  "168/2024/NĐ-CP" thành "168 năm 2024", gạch nối còn sót thành dấu phẩy.

Text transform của Pipecat có dạng ``async (text, text_type) -> str``.
"""

from __future__ import annotations

import re

from pipecat.utils.text.transforms import strip_markdown

_DASHES = "-‐‑‒–—―"
_RANGE = re.compile(rf"(\d)\s*[{_DASHES}]\s*(\d)")
_DECREE = re.compile(r"(\d+)/(\d{4})(?:/[A-ZĐ]+(?:-[A-ZĐ]+)*)?")
_LIST_MARKER = re.compile(rf"^\s*(?:[{_DASHES}*•]|\d+[.)])\s+", re.MULTILINE)
_LOOSE_DASH = re.compile(rf"\s+[{_DASHES}]+\s+|[{_DASHES}]{{2,}}")


def to_speakable_vi(text: str) -> str:
    text = _LIST_MARKER.sub("", text)
    text = _DECREE.sub(r"\1 năm \2", text)
    text = _RANGE.sub(r"\1 đến \2", text)
    text = _LOOSE_DASH.sub(", ", text)
    return re.sub(r"[ \t]{2,}", " ", text)


async def speakable_vi(text: str, text_type: str) -> str:
    return to_speakable_vi(text)


# Truyền vào TTSService(text_transforms=...): áp cho mọi loại text.
TTS_TEXT_TRANSFORMS = [("*", strip_markdown), ("*", speakable_vi)]
