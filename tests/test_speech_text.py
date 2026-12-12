"""TTS không được đọc ký hiệu '-' thành âm: chuẩn hoá text trước khi đưa vào TTS."""

from __future__ import annotations

import pytest

from voice_agent.config import load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_tts
from voice_agent.speech_text import TTS_TEXT_TRANSFORMS, to_speakable_vi


@pytest.mark.parametrize(
    ("raw", "spoken"),
    [
        ("phạt 4-6 triệu đồng", "phạt 4 đến 6 triệu đồng"),
        ("phạt 600 – 800 nghìn", "phạt 600 đến 800 nghìn"),
        ("tước bằng 22—24 tháng", "tước bằng 22 đến 24 tháng"),
        ("theo Nghị định 168/2024/NĐ-CP", "theo Nghị định 168 năm 2024"),
        ("Nghị định 100/2019", "Nghị định 100 năm 2019"),
        ("Vượt đèn đỏ - phạt nặng", "Vượt đèn đỏ, phạt nặng"),
        ("- Vượt đèn đỏ: từ 4 đến 6 triệu.", "Vượt đèn đỏ: từ 4 đến 6 triệu."),
        ("1. Mức một: 6–8 triệu", "Mức một: 6 đến 8 triệu"),
        ("Text-to-Speech", "Text-to-Speech"),  # gạch nối trong từ: giữ nguyên
    ],
)
def test_to_speakable_vi(raw, spoken):
    assert to_speakable_vi(raw) == spoken


async def test_transform_chain_on_real_bot_output():
    """Câu bot đã trả trong transcript thật khi hỏi gộp nhiều lỗi."""
    text = "- Vượt đèn đỏ: từ 4 đến 6 triệu đồng và bị trừ 4 điểm.\n- **Kẹp ba**: 600-800 nghìn"
    for _, transform in TTS_TEXT_TRANSFORMS:
        text = await transform(text, "sentence")
    assert "-" not in text and "*" not in text
    assert "600 đến 800 nghìn" in text


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {
            "TTS_PROVIDER": "openrouter",
            "OPENROUTER_API_KEY": "sk-or-test",
            "TTS_VOICE": "21m00Tcm4TlvDq8ikWAM",
        },
        {
            "TTS_PROVIDER": "cartesia",
            "CARTESIA_API_KEY": "ck-test",
            "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
        },
    ],
)
def test_every_tts_provider_gets_the_transforms(base_env, overrides):
    tts = build_tts(load_config({**base_env, **overrides}))
    registered = [fn for _, fn in tts._text_transforms]
    assert all(fn in registered for _, fn in TTS_TEXT_TRANSFORMS)


def test_prompt_forbids_dash_ranges_and_requires_one_search_per_item(base_env):
    prompt = build_system_prompt(load_config(base_env))
    assert "từ 4 đến 6" in prompt
    assert "gọi search_knowledge riêng cho từng ý" in prompt
