# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

`voice-agent eval` với cấu hình chốt (`KB_MIN_SCORE=0.25`, `KB_TOP_K=3`), 23 câu
(18 trong phạm vi, 5 ngoài phạm vi; có câu văn nói, câu không dấu):

```text
Retrieval accuracy: 100% (23/23)
```

Trước/sau khi chỉnh (cùng bộ câu hỏi):

| Lần | Thay đổi | Accuracy | Câu sai |
| --- | --- | ---: | --- |
| 1 | KB ban đầu, `KB_MIN_SCORE=0.2` | 83% (19/23) | "lái xe hơi sau khi uống bia", "xe máy không có cà vẹt xe", "bằng lái có mấy điểm", "đăng kiểm ô tô" (lọt vào) |
| 2 | Thêm từ người dùng hay nói vào heading ("xe hơi", "cà vẹt", "bằng lái có mấy điểm", "chưa có bằng lái") | 96% (22/23) | "đăng kiểm ô tô hết bao nhiêu tiền" khớp nhầm mục điểm GPLX (0.23) |
| 3 | `KB_MIN_SCORE=0.25` | 100% (23/23) | — |

## 1b. Grounding bằng text (LLM thật + tool thật, chưa qua giọng)

`python scripts/bench_llm.py <model>`: cùng system prompt, tool và KB của agent, 5 câu, đo ngày
12/12/2026. Chi tiết latency ở `ARCHITECTURE.md` mục 4a.

| Model | Trả lời đúng tài liệu (4 câu) | Từ chối đúng "giá xăng" | Bịa |
| --- | ---: | :---: | --- |
| `openai/gpt-4o-mini` (chốt) | 4/4 | ✅ | Không |
| `openai/gpt-4.1-mini` | 4/4 | ✅ | Không |
| `anthropic/claude-haiku-5.5` | 4/4 | ✅ | Không |
| `google/gemini-3.5-flash-lite` | 3/4 | ✅ (không gọi tool) | Không; từ chối nhầm câu "nhậu xong lái ô tô" |
| `openai/gpt-4.1-nano` | 3/4 | ✅ | **Có**: "trừ từ 4 đến 24 điểm" |

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Kết quả | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | nghị định 168 có hiệu lực từ ngày nào | TODO | TODO | TODO |  |
| 2 | chạy xe máy qua đèn đỏ thì mất bao nhiêu tiền | TODO | TODO | TODO |  |
| 3 | o to vuot den do phat bao nhieu | TODO | TODO | TODO |  |
| 4 | nhậu xong chạy xe máy về bị thổi nồng độ cồn thì sao | TODO | TODO | TODO |  |
| 5 | lái xe hơi sau khi uống bia bị xử lý thế nào | TODO | TODO | TODO |  |
| 6 | khong doi non bao hiem bi phat bao nhieu | TODO | TODO | TODO |  |
| 7 | vừa chạy xe máy vừa nghe điện thoại có bị phạt không | TODO | TODO | TODO |  |
| 8 | tài xế ô tô cầm điện thoại khi đang lái | TODO | TODO | TODO |  |
| 9 | xe máy chạy nhanh quá tốc độ cho phép | TODO | TODO | TODO |  |
| 10 | oto chay qua toc do 25 km/h | TODO | TODO | TODO |  |
| 11 | đi xe máy vào đường một chiều ngược chiều | TODO | TODO | TODO |  |
| 12 | chở ba trên xe máy có bị phạt không | TODO | TODO | TODO |  |
| 13 | lang lach danh vong bi xu ly ra sao | TODO | TODO | TODO |  |
| 14 | chưa có bằng lái mà chạy xe máy | TODO | TODO | TODO |  |
| 15 | lái ô tô mà không có giấy phép lái xe | TODO | TODO | TODO |  |
| 16 | để quên bằng lái ở nhà bị phạt mấy trăm | TODO | TODO | TODO |  |
| 17 | xe máy không có cà vẹt xe | TODO | TODO | TODO |  |
| 18 | bằng lái có mấy điểm, bị trừ hết thì làm sao | TODO | TODO | TODO |  |
| 19 | giá xăng hôm nay bao nhiêu | TODO | TODO | TODO | ngoài phạm vi |
| 20 | thời tiết Hà Nội ngày mai | TODO | TODO | TODO | ngoài phạm vi |
| 21 | học phí trường đại học năm nay | TODO | TODO | TODO | ngoài phạm vi |
| 22 | đăng kiểm ô tô hết bao nhiêu tiền | TODO | TODO | TODO | ngoài phạm vi |
| 23 | mua xe máy điện loại nào tốt | TODO | TODO | TODO | ngoài phạm vi |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 18 |
| Từ chối đúng (ngoài phạm vi) | TODO / 5 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO (`voice-agent latency`) |

## 4. Phân tích lỗi

Lỗi 1–3 tìm được khi kiểm tra bằng text (mục 1 và 1b); lỗi 4–5 phát hiện khi hỏi bằng giọng. Lỗi
khác từ phiên đo bằng giọng sẽ bổ sung sau.

1. **Bịa số liệu, nguyên nhân: LLM.** `gpt-4.1-nano` nhận đúng mục "Lái ô tô... nồng độ cồn"
   từ tool nhưng tóm tắt thành "phạt 6 đến 40 triệu, trừ từ 4 đến 24 điểm". Tài liệu không có
   "24 điểm"; nhiều khả năng model đã gộp nhầm "tước bằng 22–24 tháng" thành số điểm. **Sửa:** loại model này, chọn
   model đúng 5/5 (`gpt-4o-mini`). Prompt đã cấm bịa nhưng model nhỏ vẫn gộp số sai, nên cần
   chọn model theo grounding chứ không chỉ theo tốc độ.
2. **Từ chối nhầm, nguyên nhân: retrieval (khoảng trống từ vựng).** `gemini-3.5-flash-lite` gửi
   query gần nguyên văn "nhậu xong lái ô tô phạt thế nào"; từ "nhậu" không có trong KB nên điểm
   dưới 0.25 và tool trả `found=false`. **Sửa:** thêm "sau khi nhậu" vào heading hai mục nồng
   độ cồn; query đó giờ đạt 0.37. Bài học: người dùng nói văn nói, heading phải chứa từ văn nói.
3. **Khớp nhầm câu ngoài phạm vi, nguyên nhân: retrieval (ngưỡng).** "đăng kiểm ô tô hết bao
   nhiêu tiền" khớp mục điểm GPLX với điểm 0.23 nhờ từ chung "hết", "ô tô". **Sửa:** nâng
   `KB_MIN_SCORE` lên 0.25. Biên hẹp (0.30 bắt đầu bỏ sót câu đúng); về lâu dài nên dùng
   embedding (bài nâng cao A). Nếu vẫn lọt, prompt quy tắc 3 buộc LLM chỉ dùng nội dung tool
   trả về, nên LLM có thể tự nhận ra mục điểm GPLX không trả lời câu đăng kiểm.

4. **Bịa số + đọc ký hiệu, nguyên nhân: retrieval + prompt + TTS (phát hiện khi hỏi bằng giọng,
   `logs/transcript-1f43b761.jsonl`).** Câu "Vừa vượt đèn đỏ, vừa kẹp ba vừa không đội mũ bảo
   hiểm thì sao?". Bot trả lời bằng danh sách gạch đầu dòng (TTS đọc cả dấu "-") và nói "kẹp
   ba phạt 400 đến 600 nghìn", trong khi tài liệu là 600 đến 800 nghìn, trừ 2 điểm. Nguyên
   nhân: từ lóng "kẹp ba" không có trong KB (`voice-agent ask "kẹp ba"` → `found=false`), LLM
   gộp cả câu vào một lần gọi tool, chỉ nhận mục mũ bảo hiểm rồi mượn số của mục đó.
   **Sửa:** (a) thêm "kẹp ba" vào heading; (b) prompt yêu cầu gọi `search_knowledge` riêng
   cho từng ý và không dùng số của mục này cho ý khác, cấm gạch đầu dòng và "4-6";
   (c) [`speech_text.py`](../src/voice_agent/speech_text.py) chuẩn hoá text trước TTS (bỏ
   markdown, "6-8" → "6 đến 8", "168/2024/NĐ-CP" → "168 năm 2024"). Chạy lại 2 lần với
   `gpt-4o-mini`: cả ba mức phạt đúng tài liệu, không còn gạch đầu dòng; đổi lại câu hỏi gộp
   mất 3.4–5.2 s vì nhiều lần gọi tool.

5. **STT nhận nhầm câu ngắn / tiếng ồn, nguyên nhân: STT (phiên `7873523b`).** Lần hỏi giá xăng đầu
   tiên bị nghe thành "Bài giá sản hôm nay bao nhiêu?" (người dùng phải hỏi lại); một tiếng động cuối phiên
   thành "방인" (tiếng Hàn), khiến bot trả lời "Xin lỗi, mình không hiểu câu hỏi". Câu sai STT
   vẫn được xử lý an toàn: tool trả `found=false` nên bot từ chối chứ không bịa, và quy tắc 6
   của prompt khiến bot hỏi lại khi câu vô nghĩa. **Đề xuất:** nói rõ, đeo tai nghe; tăng
   `VAD_CONFIDENCE` lên 0.8 để tiếng động nhỏ không mở lượt mới.

## 5. Bài nâng cao C: đo latency tự động

Mỗi lượt, `UserBotLatencyObserver` (gắn trong `bot.py`) ghi một dòng `role="latency"` vào
transcript: tổng latency từ lúc người dùng thực sự ngừng nói đến lúc bot bắt đầu nói, TTFB
từng service, thời gian chạy tool. `voice-agent latency [file...]` in mean, p50, p90.

| | Trước (bấm giờ tay) | Sau (`voice-agent latency`) |
| --- | --- | --- |
| Cách đo | Đồng hồ + đọc TTFB rải rác trong log | Tự động mỗi lượt, gom theo phiên |
| Latency TB / p90 cấu hình chốt (s) | TODO | TODO |
