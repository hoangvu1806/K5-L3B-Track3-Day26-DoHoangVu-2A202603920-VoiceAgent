# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Do Hoang Vu - 2A202603920
- Lớp (L3A / L3B): L3B
- Domain đã chọn: Tra cứu mức phạt vi phạm giao thông đường bộ theo Nghị định 168/2024/NĐ-CP

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1xb1rjpnhOE4fWFg_UvUDZj7GX5qR2a1S/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus 5.5) | Viết provider OpenRouter cho LLM/STT/TTS (`config.py`, `services.py`, `openrouter_tts.py`), lệnh `check --online` báo hạn mức key, bài nâng cao C (`latency.py`, `voice-agent latency`) và test tương ứng |
| Claude Code (Claude Opus 5.5) | Soạn nháp `knowledge/faq.md` và tra cứu chéo mức phạt trên các trang tổng hợp pháp luật; soạn `eval/questions.json` |
| Claude Code (Claude Opus 5.5) | Viết `scripts/bench_llm.py`, chạy đo LLM/TTS qua OpenRouter và soạn `ARCHITECTURE.md`, `docs/EVALUATION.md` từ số đo |
