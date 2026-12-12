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

Cấu hình chốt (`ARCHITECTURE.md` mục 2), 2 phiên ngày 12/12/2026, lấy từ
`logs/transcript-1f43b761.jsonl` (21:51, **trước** khi sửa prompt và bộ lọc TTS ở lỗi 4) và
`logs/transcript-7873523b.jsonl` (22:03, phiên quay video demo, sau khi sửa). Chỉ 6 câu hỏi được
hỏi bằng giọng; 23 câu của `eval/questions.json` mới được kiểm tra bằng text (mục 1, 1b), chưa
hỏi đủ bằng giọng.

Ký hiệu: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Kết quả | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Vượt đèn đỏ thì bị phạt bao nhiêu tiền? | vượt đèn đỏ thì bị phạt bao nhiêu tiền | Ô tô 18–20 triệu, trừ 4 điểm (gây tai nạn 20–22 triệu, trừ 10); xe máy 4–6 triệu, trừ 4 điểm | ✅ | Câu không nói loại xe, bot trả cả hai. Phiên `1f43b761` |
| 2 | Vừa vượt đèn đỏ, vừa kẹp ba vừa không đội mũ bảo hiểm thì sao? | (đúng nguyên văn) | Danh sách gạch đầu dòng; kẹp ba "400–600 nghìn, không trừ điểm"; tự cộng "tổng khoảng 7 triệu" | ❌ | Sai: kẹp ba là 600–800 nghìn, trừ 2 điểm. Lỗi 4, đã sửa; chạy lại bằng text 2/2 đúng |
| 3 | Xe máy vượt đèn đỏ bị phạt bao nhiêu? | (đúng nguyên văn) | 4–6 triệu, trừ 4 điểm; gây tai nạn 10–14 triệu, trừ 10 điểm; căn cứ Điều 7 | ✅ | Phiên `7873523b` (video) |
| 4 | Lái ô tô sau khi uống rượu bia bị phạt bao nhiêu? | (đúng nguyên văn) | Đủ 3 mức: 6–8 triệu trừ 4 điểm; 18–20 triệu trừ 10 điểm; 30–40 triệu, tước bằng 22–24 tháng | ✅ | Đọc trọn 3 mức (khoảng 42 s), dài cho giọng nói |
| 5 | (hỏi giá xăng lần 1) | bài giá sản hôm nay bao nhiêu | Xin lỗi, chưa có thông tin này trong tài liệu | 🚫 | STT sai (lỗi 5) nhưng vẫn từ chối đúng |
| 6 | Giá xăng hôm nay bao nhiêu? | (đúng nguyên văn) | Xin lỗi, chưa có thông tin này trong tài liệu, gợi ý hỏi về luật giao thông | 🚫 | |

Ngoài 6 câu hỏi, STT còn tạo 3 lượt rác từ tiếng động: "Ēu semai?", "Baináu doia", "방인". Lượt
cuối khiến bot hỏi lại "Bạn có thể nói rõ hơn được không?" (quy tắc 6 của prompt).

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 3 / 4 (sau khi sửa: 2 / 2 trong phiên `7873523b`) |
| Từ chối đúng (ngoài phạm vi) | 2 / 2 |
| Câu bịa thông tin | 1 (câu 2, phiên trước khi sửa; không tái hiện sau khi sửa) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 làm hỏng câu trả lời; 1 câu nghe sai (câu 5) và 3 lượt rác từ tiếng động |
| Latency trung bình (s) | 3.75 (p50 3.58, p90 5.12, n = 5 lượt; `voice-agent latency`) |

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
| Latency TB / p90 cấu hình chốt (s) | Không có số theo lượt; chỉ đọc được TTFB từng service rời rạc trong log | 3.75 / 5.12 (n = 5), kèm TTFB TB: STT 1.53 s, LLM 1.10 s, TTS 0.68 s |
| Điều rút ra | — | STT (segmented, chờ hết câu) chậm nhất; không thấy được nếu chỉ bấm giờ tổng |
