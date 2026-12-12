"""Bài nâng cao C: đo latency tự động. Test offline, dùng LatencyBreakdown thật của Pipecat."""

from __future__ import annotations

import pytest
from pipecat.observers.user_bot_latency_observer import (
    FunctionCallMetrics,
    LatencyBreakdown,
    MeasuredFrom,
    TTFBBreakdownMetrics,
)

from voice_agent.cli import main
from voice_agent.latency import (
    LATENCY_ROLE,
    breakdown_record,
    load_latency_records,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def _ttfb(processor: str, secs: float) -> TTFBBreakdownMetrics:
    return TTFBBreakdownMetrics(processor=processor, start_time=0.0, duration_secs=secs)


def _breakdown(total: float, measured_from=MeasuredFrom.USER_SILENCE) -> LatencyBreakdown:
    return LatencyBreakdown(
        ttfb=[
            _ttfb("OpenAISTTService#0", 0.4),
            _ttfb("OpenRouterLLMService#0", 0.8),
            _ttfb("OpenRouterLLMService#0", 0.6),
            _ttfb("OpenRouterTTSService#0", 0.9),
        ],
        function_calls=[
            FunctionCallMetrics(function_name="search_knowledge", start_time=0, duration_secs=0.01)
        ],
        measured_from=measured_from,
        total_secs=total,
        user_turn_secs=0.5,
    )


def test_breakdown_record_sums_llm_ttfb_per_service():
    record = breakdown_record(_breakdown(3.21))
    assert record == {
        "latency_s": 3.21,
        "user_turn_s": 0.5,
        "tool_s": 0.01,
        "ttfb": {
            "OpenAISTTService": 0.4,
            "OpenRouterLLMService": 1.4,
            "OpenRouterTTSService": 0.9,
        },
    }


@pytest.mark.parametrize("measured_from", [MeasuredFrom.CLIENT_CONNECTED, None])
def test_greeting_and_empty_cycles_are_skipped(measured_from):
    assert breakdown_record(_breakdown(1.0, measured_from)) is None


@pytest.mark.parametrize(
    ("pct", "expected"),
    [(50, 5), (90, 9), (100, 10), (1, 1)],
)
def test_percentile_nearest_rank(pct, expected):
    assert percentile(list(range(10, 0, -1)), pct) == expected


def test_percentile_rejects_empty():
    with pytest.raises(ValueError):
        percentile([], 90)


def test_metric_rows_roundtrip_and_skip_dialogue(tmp_path):
    log = TranscriptLogger("abc", log_dir=tmp_path)
    log.write("user", "xe máy vượt đèn đỏ")
    for total in (2.0, 3.0, 4.0):
        log.write_metric(LATENCY_ROLE, **breakdown_record(_breakdown(total)))
    log.write("assistant", "Phạt 4 đến 6 triệu đồng.")

    rows = read_transcript(log.path)
    assert [r["role"] for r in rows] == ["user", "latency", "latency", "latency", "assistant"]

    summary = summarize(load_latency_records([log.path]))
    assert summary["latency"]["n"] == 3
    assert summary["latency"]["mean"] == pytest.approx(3.0)
    assert summary["latency"]["p90"] == 4.0
    assert summary["ttfb_mean"]["OpenRouterLLMService"] == pytest.approx(1.4)


def test_cli_latency_command(tmp_path, capsys):
    log = TranscriptLogger("cli", log_dir=tmp_path)
    log.write_metric(LATENCY_ROLE, **breakdown_record(_breakdown(2.5)))
    assert main(["latency", str(log.path)]) == 0
    out = capsys.readouterr().out
    assert "mean=2.50s" in out and "p90=2.50s" in out


def test_cli_latency_without_records_fails(tmp_path):
    empty = tmp_path / "transcript-x.jsonl"
    empty.write_text('{"role": "user", "text": "hi"}\n', encoding="utf-8")
    assert main(["latency", str(empty)]) == 1


async def test_real_observer_emits_turn_latency_from_user_silence():
    """Đẩy chuỗi frame của một lượt qua UserBotLatencyObserver thật (như trong bot.py)."""
    import asyncio
    from types import SimpleNamespace

    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        TranscriptionFrame,
        UserStoppedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import FramePushed
    from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
    from pipecat.processors.frame_processor import FrameDirection

    observer = UserBotLatencyObserver()
    records = []

    @observer.event_handler("on_latency_breakdown")
    async def on_breakdown(_, breakdown):
        records.append(breakdown_record(breakdown))

    processor = SimpleNamespace(name="OpenAISTTService#0")

    async def push(frame):
        await observer.on_push_frame(
            FramePushed(
                source=processor,
                destination=processor,
                frame=frame,
                direction=FrameDirection.DOWNSTREAM,
                timestamp=0,
                first_push=True,
            )
        )

    await push(VADUserStartedSpeakingFrame())
    await push(VADUserStoppedSpeakingFrame(stop_secs=0.2))
    await push(TranscriptionFrame(text="xe máy vượt đèn đỏ", user_id="u", timestamp="t"))
    await push(UserStoppedSpeakingFrame())
    await asyncio.sleep(0.1)
    await push(BotStartedSpeakingFrame())
    await asyncio.sleep(0.05)  # event handler chạy trong task riêng

    assert len(records) == 1 and records[0] is not None
    # Tính từ lúc người dùng thực sự ngừng nói: gồm 0.2s chờ VAD + 0.1s giả lập.
    assert 0.29 <= records[0]["latency_s"] < 1.0
