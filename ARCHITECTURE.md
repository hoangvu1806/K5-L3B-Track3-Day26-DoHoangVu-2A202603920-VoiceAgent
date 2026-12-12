# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

```text
Mic ─► WebRTC ─► Silero VAD ─► STT (OpenRouter) ─► LLM (OpenRouter) ◄──► search_knowledge
                                                        │                 (knowledge/faq.md)
Loa ◄── WebRTC ◄────────────── TTS (OpenRouter) ◄──────┘
                    assistant/user aggregator ─► logs/transcript-<session>.jsonl
                    UserBotLatencyObserver    ─► dòng role=latency trong cùng file
```

Cả ba dịch vụ STT, LLM, TTS đi qua **một key OpenRouter** (`*_PROVIDER=openrouter`):

- STT: `OpenAISTTService` của Pipecat trỏ `base_url` sang `https://openrouter.ai/api/v1`
  (`/audio/transcriptions` tương thích OpenAI SDK).
- LLM: `OpenRouterLLMService` của Pipecat.
- TTS: [`OpenRouterTTSService`](src/voice_agent/openrouter_tts.py) tự viết. Service
  `OpenAITTSService` của Pipecat chỉ nhận tên giọng của OpenAI và đã deprecated, còn OpenRouter
  định tuyến tới ElevenLabs/Google/Microsoft với tên giọng riêng. OpenRouter trả PCM 16-bit
  24 kHz mono (header `audio/pcm;rate=24000;channels=1`, đã kiểm tra), nên phát thẳng ra transport.

**Domain:** tra cứu mức phạt vi phạm giao thông đường bộ theo Nghị định 168/2024/NĐ-CP.
**Người dùng mục tiêu:** người đi xe máy, lái ô tô muốn biết nhanh một lỗi bị phạt bao nhiêu tiền
và trừ mấy điểm bằng lái. **Phạm vi:** 18 mục trong [`knowledge/faq.md`](knowledge/faq.md)
(vượt đèn đỏ, nồng độ cồn, mũ bảo hiểm, điện thoại, quá tốc độ, ngược chiều, chở ba, lạng lách,
giấy tờ, điểm GPLX). Ngoài phạm vi: thủ tục đăng kiểm, giá cả, tư vấn mua xe, các lỗi chưa có
trong tài liệu.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | `openrouter` / `openai/gpt-4o-transcribe` | `language=vi` | Model OpenAI hỗ trợ tiếng Việt tốt, có trên OpenRouter nên dùng chung một key. Chưa đo trên giọng thật (xem mục 4) |
| LLM | `openrouter` / `openai/gpt-4o-mini` | `temperature=0.3`, `max_tokens=300` | Trong 5 model đo ở mục 4, đúng 5/5 câu và nhanh nhất trong nhóm đúng hết (2.71 s) |
| TTS | `openrouter` / `elevenlabs/eleven-flash-v2.5`, voice `21m00Tcm4TlvDq8ikWAM` | `speed=1.0` | TTFB 0.95 s, nhanh nhất trong 4 model TTS đo được; Gemini TTS 3.4 s |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Mặc định Pipecat khuyến nghị; chờ đo trên giọng thật để quyết định có tăng không |
| Knowledge base | 18 mục, nguồn Nghị định 168/2024 qua các bài tổng hợp (ghi ở đầu file) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.25` | 0.25 cho 100% trên eval; 0.2 bị một câu ngoài phạm vi lọt vào, 0.3 bỏ sót 4 câu (mục 4) |

## 3. Grounding và an toàn

- System prompt ([`prompts.py`](src/voice_agent/prompts.py)) bắt buộc gọi `search_knowledge`
  trước mọi câu hỏi kiến thức và chỉ dùng thông tin tool trả về; cấm markdown, tối đa 3 câu.
- Tool chỉ trả kết quả có điểm ≥ `KB_MIN_SCORE`. Khi `found=false` tool không trả dữ liệu nào,
  nên LLM không có gì để bịa; prompt yêu cầu nói "Xin lỗi, mình chưa có thông tin này trong
  tài liệu" và gợi ý chủ đề khác.
- Persona yêu cầu nêu tiền phạt trước rồi đến điểm trừ, để câu trả lời ngắn và đủ ý.
- Chọn model theo grounding, không chỉ theo tốc độ: `gpt-4.1-nano` đã **bịa** "trừ từ 4 đến 24
  điểm" dù tool trả đúng tài liệu (mục 4), nên bị loại.
- Heading KB chứa cả từ người dùng hay nói ("nhậu", "xe hơi", "cà vẹt", "chưa có bằng lái") vì
  LLM thường chuyển gần nguyên câu nói vào `query`.
- Rủi ro nội dung: mức phạt lấy từ bài tổng hợp, chưa đối chiếu văn bản gốc; Nghị định có thể đã
  được sửa đổi. Tài liệu ghi rõ điều này ở đầu `faq.md`. Các lỗi chưa xác minh được (dây an toàn,
  trẻ em ngồi ghế trước, người đi bộ) không đưa vào KB.
- Log: transcript chỉ ghi lời người dùng và bot; không ghi key. `voice-agent check` che key
  (`sk-o…xxxx`). `.env` nằm trong `.gitignore`.

## 4. Thí nghiệm tuning

### 4a. LLM qua OpenRouter (đo bằng script, không cần mic)

Lệnh: `python scripts/bench_llm.py <model,...>` ([`scripts/bench_llm.py`](scripts/bench_llm.py)).
Cùng system prompt, tool và KB của agent; 5 câu (4 trong phạm vi + "giá xăng hôm nay"). Số đo là
thời gian từ lúc gửi câu hỏi tới token trả lời đầu tiên, **gồm cả vòng gọi tool** (2 request).
Đo ngày 12/12/2026, một lượt mỗi model từ máy cá nhân (Windows 11), `KB_MIN_SCORE=0.25`.

| Model | TB (s) | Trung vị (s) | Đúng / 5 | Nhận xét |
| --- | ---: | ---: | ---: | --- |
| `openai/gpt-4.1-mini` | 2.87 | 2.86 | 5/5 | Đúng, từ chối giá xăng đúng |
| `openai/gpt-4.1-nano` | 3.03 | 3.25 | 4/5 | Bịa "trừ từ 4 đến 24 điểm" cho câu nồng độ cồn ô tô |
| `google/gemini-3.5-flash-lite` | 2.14 | 2.30 | 4/5 | Nhanh nhất; từ chối nhầm câu "nhậu xong lái ô tô" vì query chứa "nhậu" không có trong KB (đã sửa heading). Câu giá xăng không gọi tool |
| `anthropic/claude-haiku-5.5` | 2.83 | 2.84 | 5/5 | Đúng, trả lời đầy đủ nhất |
| `openai/gpt-4o-mini` | 2.71 | 2.73 | 5/5 | **Chốt**: nhanh nhất trong nhóm đúng 5/5 |

Chênh lệch giữa các model đúng 5/5 chỉ khoảng 0.15 s với n=5, nằm trong nhiễu mạng; lý do chính
để loại model là grounding, không phải tốc độ. Phần LLM chiếm khoảng 2.7 s vì mỗi lượt cần 2
request (gọi tool rồi trả lời) và đi qua OpenRouter.

### 4b. TTS qua OpenRouter

Một câu 86 ký tự tiếng Việt, `response_format=pcm`, đo TTFB (byte âm thanh đầu tiên):

| Model | TTFB (s) | Ghi chú |
| --- | ---: | --- |
| `elevenlabs/eleven-flash-v2.5` | 0.95 | **Chốt** |
| `microsoft/mai-voice-2.1-flash` | 2.21 | |
| `google/gemini-3.8-flash-tts` | 3.40 | Trả gần như toàn bộ audio một lần, không stream thật |
| `google/gemini-3.8-flash-lite-tts` | 3.54 | |

### 4c. Retrieval: `KB_MIN_SCORE` (`voice-agent eval`, 23 câu)

| `KB_MIN_SCORE` | 0.15 | 0.20 | **0.25** | 0.30 | 0.35 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Accuracy | 91% | 96% | **100%** | 83% | 83% |

Ở 0.20, câu "đăng kiểm ô tô hết bao nhiêu tiền" khớp nhầm mục điểm GPLX (0.23). Ở 0.30 bắt đầu bỏ
sót câu trong phạm vi. Biên quanh 0.25 hẹp, nên khi thêm mục mới phải chạy lại eval.

### 4d. End-to-end bằng giọng nói

Đo latency = từ lúc ngừng nói đến lúc bot bắt đầu nói. Không cần bấm giờ: mỗi lượt được ghi tự
động vào transcript (bài nâng cao C, mục 7); sau mỗi cấu hình chạy
`voice-agent latency logs/transcript-<session>.jsonl` để lấy mean/p90 và TTFB từng service.
Mỗi cấu hình hỏi cùng ≥ 5 câu.

**Lần đo đầu (phiên quay demo `7873523b`, cấu hình chốt, 4 lượt, 12/12/2026):** latency TB
3.94 s, p50 3.58 s, p90 5.12 s. TTFB trung bình: STT 1.56 s, LLM 1.17 s (cộng 2 request), TTS
0.69 s. **STT là phần chậm nhất**, vì `OpenAISTTService` là STT dạng segmented: chờ hết câu
mới gửi cả đoạn audio lên `/audio/transcriptions`, không stream. Vì thế cấu hình #3 thử model STT
nhỏ hơn, thay cho Gemini TTS (mục 4b đã cho thấy Gemini TTS chậm hơn 2.4 s, không cần đo lại).

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Cấu hình chốt ở mục 2 (`VAD_STOP_SECS=0.2`) | TODO | TODO | TODO | TODO |
| 1 | `VAD_STOP_SECS=0.6` | TODO | TODO | TODO | TODO |
| 2 | `LLM_MAX_TOKENS=150` | TODO | TODO | TODO | TODO |
| 3 | `STT_MODEL=openai/gpt-4o-mini-transcribe` | TODO | TODO | TODO | TODO |

Kết luận cấu hình chốt và trade-off: TODO (sau khi đo 4d).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có, bằng text: 5/5 model từ chối "giá xăng hôm nay" (mục 4a). Chưa kiểm tra bằng giọng |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn (quy tắc 6 trong system prompt) | Chưa kiểm tra bằng giọng |
| Người dùng ngắt lời | `ALLOW_INTERRUPTIONS=true`: bot dừng nói, nghe câu mới; transcript ghi `interrupted=true` | Chưa kiểm tra bằng giọng |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo key bị từ chối/hết quota trước khi chạy; lỗi giữa phiên được Pipecat đẩy thành `ErrorFrame` và ghi log | Có: OpenRouter trả 402 khi hạn mức key dưới $0.50, `check --online` giờ báo trước lỗi này |
| Người dùng im lặng lâu | Bot không tự nói, chờ lượt mới (chưa làm bài nâng cao D) | Chưa kiểm tra bằng giọng |

## 6. Reproducibility

- Python 3.11.9 trên Windows 11, `pipecat-ai` 1.18.0 (`pip install -e ".[dev]"`).
- Model và tham số: mục 2; tất cả qua OpenRouter, chỉ cần `OPENROUTER_API_KEY` với hạn mức
  ≥ $0.50 (OpenRouter từ chối request audio dưới mức này).
- Lệnh: `voice-agent check --online`, `voice-agent eval`, `python scripts/bench_llm.py <models>`,
  `voice-agent run` rồi mở `http://localhost:7860/client`, `voice-agent latency`.
- Số liệu mục 4a–4c đo ngày 12/12/2026 từ máy cá nhân Windows 11 (ghi thêm loại mạng khi đo 4d).

## 7. Bài nâng cao C: đo latency tự động

- [`bot.py`](src/voice_agent/bot.py) gắn `UserBotLatencyObserver` của Pipecat vào `PipelineWorker`.
  Sự kiện `on_latency_breakdown` cho mỗi lượt khoảng từ lúc người dùng thực sự ngừng nói (đã trừ
  `VAD_STOP_SECS`) đến `BotStartedSpeakingFrame`, kèm TTFB từng service và thời gian tool.
  Dùng observer có sẵn thay vì tự bắt `UserStoppedSpeakingFrame`, vì nó đã tính đúng mốc
  "ngừng nói thật" và tách được phần chờ VAD.
- [`latency.py`](src/voice_agent/latency.py) rút gọn thành một dòng `role="latency"` trong
  transcript (bỏ câu chào, vì câu chào được đo từ lúc client kết nối) và tính mean, p50, p90
  (nearest-rank). TTFB của LLM được cộng dồn vì một lượt có 2 request (gọi tool rồi trả lời).
- `voice-agent latency [file...]` (mặc định mọi file trong `logs/`) in thống kê.
- Test: [`tests/test_latency.py`](tests/test_latency.py), gồm một test đẩy chuỗi frame của một
  lượt qua observer thật và kiểm tra latency tính từ lúc ngừng nói.
- Số liệu trước/sau: `docs/EVALUATION.md` mục 5 (điền sau phiên đo bằng giọng).
