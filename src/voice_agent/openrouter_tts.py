"""TTS qua OpenRouter (POST /api/v1/audio/speech, tương thích OpenAI SDK).

Không dùng ``OpenAITTSService`` của Pipecat vì service đó chỉ nhận tên giọng của OpenAI
(alloy, marin...) và đã deprecated, trong khi OpenRouter định tuyến tới nhiều nhà cung cấp
(ElevenLabs, Google Gemini, Microsoft...) với tên giọng riêng của từng hãng.

OpenRouter trả ``response_format="pcm"`` dạng PCM 16-bit little-endian, mono, 24 kHz
(header ``audio/pcm;rate=24000;channels=1``), nên phát thẳng được ra transport.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass, field

from loguru import logger
from openai import APIError, AsyncOpenAI
from pipecat.frames.frames import ErrorFrame, Frame, TTSAudioRawFrame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService
from pipecat.utils.types import NOT_GIVEN, NotGiven, assert_given

from .config import OPENROUTER_BASE_URL

OPENROUTER_TTS_SAMPLE_RATE = 24000


@dataclass
class OpenRouterTTSSettings(TTSSettings):
    """``instructions``/``speed`` chỉ một số model dùng; model khác bỏ qua hoặc báo 400."""

    instructions: str | None | NotGiven = field(default_factory=lambda: NOT_GIVEN)
    speed: float | None | NotGiven = field(default_factory=lambda: NOT_GIVEN)


class OpenRouterTTSService(TTSService):
    Settings = OpenRouterTTSSettings
    _settings: OpenRouterTTSSettings

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = OPENROUTER_BASE_URL,
        settings: OpenRouterTTSSettings | None = None,
        **kwargs,
    ):
        default_settings = self.Settings(
            model="elevenlabs/eleven-flash-v2.5",
            voice=None,
            language=None,
            instructions=None,
            speed=None,
        )
        if settings is not None:
            default_settings.apply_update(settings)
        super().__init__(
            sample_rate=OPENROUTER_TTS_SAMPLE_RATE,
            push_start_frame=True,
            push_stop_frames=True,
            settings=default_settings,
            **kwargs,
        )
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    def can_generate_metrics(self) -> bool:
        return True

    def build_request(self, text: str) -> dict:
        """Tham số gửi lên /audio/speech. Tách riêng để test offline."""
        params = {
            "model": assert_given(self._settings.model),
            "voice": assert_given(self._settings.voice),
            "input": text,
            "response_format": "pcm",
        }
        instructions = self._settings.instructions
        if isinstance(instructions, str) and instructions:
            params["instructions"] = instructions
        speed = self._settings.speed
        # Chỉ gửi speed khi khác 1.0: nhiều model không hỗ trợ và trả 400 với giá trị khác mặc định.
        if isinstance(speed, int | float) and speed != 1.0:
            params["speed"] = speed
        return params

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame, None]:
        try:
            async with self._client.audio.speech.with_streaming_response.create(
                **self.build_request(text)
            ) as response:
                await self.start_tts_usage_metrics(text)
                async for chunk in response.iter_bytes(self.chunk_size):
                    if chunk:
                        await self.stop_ttfb_metrics()
                        yield TTSAudioRawFrame(chunk, self.sample_rate, 1, context_id=context_id)
        except APIError as exc:
            logger.error("{} lỗi OpenRouter TTS: {}", self, exc)
            yield ErrorFrame(error=f"OpenRouter TTS error: {exc}")
