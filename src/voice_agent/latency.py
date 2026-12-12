"""Đo latency tự động (bài nâng cao C).

Trong lúc chạy, ``UserBotLatencyObserver`` của Pipecat phát ``LatencyBreakdown`` mỗi lượt:
khoảng từ lúc người dùng thực sự ngừng nói (đã trừ ``VAD_STOP_SECS``) đến lúc bot bắt đầu
nói, kèm TTFB của từng service và thời gian chạy tool. ``breakdown_record`` rút gọn nó
thành một dòng ``role="latency"`` trong transcript JSONL; ``voice-agent latency`` đọc lại
các dòng đó và in trung bình, p50, p90.

Phần tính toán là Python thuần để test offline, không import Pipecat.
"""

from __future__ import annotations

import math
import re
import statistics
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .transcript import read_transcript

LATENCY_ROLE = "latency"
# Câu chào được đo từ lúc client kết nối, không phải từ lúc người dùng ngừng nói: bỏ qua.
USER_SILENCE = "user_silence"


def _service_name(processor: str) -> str:
    """'OpenAISTTService#0' -> 'OpenAISTTService'."""
    return re.sub(r"#\d+$", "", processor)


def breakdown_record(breakdown: Any) -> dict[str, Any] | None:
    """Rút gọn ``LatencyBreakdown`` thành dict để ghi transcript; None nếu không phải lượt hỏi."""
    measured_from = getattr(breakdown, "measured_from", None)
    if measured_from is None or str(measured_from) != USER_SILENCE:
        return None
    ttfb: dict[str, float] = {}
    for item in breakdown.ttfb:
        name = _service_name(item.processor)
        # Một lượt có thể có 2 lần TTFB của LLM (gọi tool rồi trả lời): cộng dồn.
        ttfb[name] = round(ttfb.get(name, 0.0) + item.duration_secs, 3)
    return {
        "latency_s": round(breakdown.total_secs, 3),
        "user_turn_s": round(breakdown.user_turn_secs, 3)
        if breakdown.user_turn_secs is not None
        else None,
        "tool_s": round(sum(f.duration_secs for f in breakdown.function_calls), 3),
        "ttfb": ttfb,
    }


def percentile(values: list[float], pct: float) -> float:
    """Percentile kiểu nearest-rank (p90 của 10 giá trị là giá trị thứ 9)."""
    if not values:
        raise ValueError("cần ít nhất một giá trị")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def latency_stats(values: list[float]) -> dict[str, float]:
    return {
        "n": len(values),
        "mean": statistics.mean(values),
        "p50": percentile(values, 50),
        "p90": percentile(values, 90),
        "max": max(values),
    }


def load_latency_records(paths: Iterable[Path]) -> list[dict[str, Any]]:
    records = []
    for path in paths:
        for row in read_transcript(Path(path)):
            if row.get("role") == LATENCY_ROLE and isinstance(row.get("latency_s"), int | float):
                records.append(row)
    return records


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Thống kê tổng latency và TTFB trung bình theo service."""
    per_service: dict[str, list[float]] = {}
    for row in records:
        for name, secs in (row.get("ttfb") or {}).items():
            per_service.setdefault(name, []).append(secs)
    return {
        "latency": latency_stats([r["latency_s"] for r in records]),
        "ttfb_mean": {name: statistics.mean(v) for name, v in sorted(per_service.items())},
    }
