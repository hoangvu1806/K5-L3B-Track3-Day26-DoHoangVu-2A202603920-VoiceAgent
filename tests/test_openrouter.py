"""Provider openrouter: một key cho LLM, STT và TTS. Test offline, không gọi mạng."""

from __future__ import annotations

import pytest

from voice_agent.cli import openrouter_credit_status
from voice_agent.config import OPENROUTER_BASE_URL, ConfigError, load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm, build_stt, build_tts

OPENROUTER_ENV = {
    "OPENAI_API_KEY": "",
    "OPENROUTER_API_KEY": "sk-or-test-not-real",
    "LLM_PROVIDER": "openrouter",
    "STT_PROVIDER": "openrouter",
    "TTS_PROVIDER": "openrouter",
    "TTS_VOICE": "21m00Tcm4TlvDq8ikWAM",
}


@pytest.fixture
def or_cfg(base_env):
    cfg = load_config({**base_env, **OPENROUTER_ENV})
    cfg.validate()
    return cfg


def test_only_openrouter_key_needed(or_cfg):
    assert or_cfg.required_providers() == {"openrouter"}
    assert or_cfg.model_for("llm") == "openai/gpt-4.1-mini"
    assert or_cfg.model_for("stt") == "openai/gpt-4o-transcribe"
    assert or_cfg.model_for("tts") == "elevenlabs/eleven-flash-v2.5"


def test_missing_openrouter_key_reported(base_env):
    env = {**base_env, **OPENROUTER_ENV, "OPENROUTER_API_KEY": ""}
    with pytest.raises(ConfigError, match="OPENROUTER_API_KEY"):
        load_config(env).validate()


def test_openrouter_tts_requires_voice(base_env):
    env = {**base_env, **OPENROUTER_ENV, "TTS_VOICE": " "}
    with pytest.raises(ConfigError, match="TTS_VOICE"):
        load_config(env).validate()


def test_services_point_at_openrouter(or_cfg):
    llm = build_llm(or_cfg, build_system_prompt(or_cfg))
    stt = build_stt(or_cfg)
    tts = build_tts(or_cfg)
    assert type(llm).__name__ == "OpenRouterLLMService"
    assert type(stt).__name__ == "OpenAISTTService"
    assert type(tts).__name__ == "OpenRouterTTSService"
    for service in (llm, stt, tts):
        assert str(service._client.base_url).rstrip("/") == OPENROUTER_BASE_URL


def test_tts_request_accepts_non_openai_voice(or_cfg):
    params = build_tts(or_cfg).build_request("Xin chào")
    assert params == {
        "model": "elevenlabs/eleven-flash-v2.5",
        "voice": "21m00Tcm4TlvDq8ikWAM",
        "input": "Xin chào",
        "response_format": "pcm",
    }


def test_tts_request_sends_speed_and_instructions_only_when_set(base_env):
    env = {
        **base_env,
        **OPENROUTER_ENV,
        "TTS_SPEED": "1.2",
        "TTS_INSTRUCTIONS": "Đọc chậm",
    }
    params = build_tts(load_config(env)).build_request("x")
    assert params["speed"] == 1.2
    assert params["instructions"] == "Đọc chậm"


@pytest.mark.parametrize(
    ("remaining", "ok"),
    [(None, True), (5.0, True), (0.2, False)],
)
def test_credit_status_flags_low_balance(remaining, ok):
    passed, detail = openrouter_credit_status({"data": {"limit_remaining": remaining}})
    assert passed is ok
    if not ok:
        assert "0.50" in detail
