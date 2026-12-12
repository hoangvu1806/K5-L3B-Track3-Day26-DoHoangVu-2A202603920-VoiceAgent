"""Đo phần LLM của một lượt hỏi đáp, không cần mic: đúng system prompt + tool của agent.

Mỗi câu hỏi chạy như trong pipeline: LLM gọi search_knowledge -> nhận kết quả -> trả lời.
In ra thời gian tới token trả lời đầu tiên (gồm cả vòng gọi tool), có gọi tool không,
found và câu trả lời, để so sánh model về độ trễ và grounding.

Chạy (cần LLM_PROVIDER=openrouter và OPENROUTER_API_KEY trong .env, tốn vài cent):

    python scripts/bench_llm.py openai/gpt-4o-mini,openai/gpt-4.1-mini [max_tokens]
"""

from __future__ import annotations

import json
import statistics
import sys
import time

from openai import OpenAI

from voice_agent.config import OPENROUTER_BASE_URL, load_config
from voice_agent.knowledge import KnowledgeBase
from voice_agent.prompts import build_system_prompt
from voice_agent.tools import SEARCH_KNOWLEDGE, search_knowledge

QUESTIONS = [
    "xe máy vượt đèn đỏ bị phạt bao nhiêu",
    "nhậu xong lái ô tô bị phạt thế nào",
    "không đội mũ bảo hiểm phạt bao nhiêu",
    "bằng lái có mấy điểm",
    "giá xăng hôm nay bao nhiêu",
]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": SEARCH_KNOWLEDGE,
            "description": (
                "Tìm câu trả lời trong tài liệu nội bộ. Gọi tool này cho mọi câu hỏi kiến thức "
                "trước khi trả lời."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Câu hỏi của người dùng, viết lại ngắn gọn, đủ từ khoá.",
                    }
                },
                "required": ["query"],
            },
        },
    }
]


def stream_once(client, model, messages, temperature, max_tokens):
    """Một request streaming. Trả về (giây tới chunk đầu, text, tool calls)."""
    start = time.perf_counter()
    first = None
    text = ""
    calls: dict[int, dict[str, str]] = {}
    for chunk in client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        stream=True,
        temperature=temperature,
        max_tokens=max_tokens,
    ):
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if first is None and (delta.content or delta.tool_calls):
            first = time.perf_counter() - start
        text += delta.content or ""
        for tc in delta.tool_calls or []:
            call = calls.setdefault(tc.index, {"id": "", "name": "", "args": ""})
            call["id"] = tc.id or call["id"]
            if tc.function:
                call["name"] = tc.function.name or call["name"]
                call["args"] += tc.function.arguments or ""
    return first or 0.0, text, list(calls.values())


def run_turn(client, cfg, kb, model, question, max_tokens):
    messages = [
        {"role": "system", "content": build_system_prompt(cfg)},
        {"role": "user", "content": question},
    ]
    start = time.perf_counter()
    first, text, calls = stream_once(client, model, messages, cfg.llm_temperature, max_tokens)
    if not calls:
        return first, False, None, None, text.strip()
    messages.append(
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": c["id"],
                    "type": "function",
                    "function": {"name": c["name"], "arguments": c["args"]},
                }
                for c in calls
            ],
        }
    )
    found = query = None
    for call in calls:
        query = json.loads(call["args"] or "{}").get("query", "")
        result = search_knowledge(kb, cfg, query)
        found = result["found"]
        messages.append(
            {
                "role": "tool",
                "tool_call_id": call["id"],
                "content": json.dumps(result, ensure_ascii=False),
            }
        )
    tool_done = time.perf_counter() - start
    first_answer, text, _ = stream_once(client, model, messages, cfg.llm_temperature, max_tokens)
    return tool_done + first_answer, True, found, query, text.strip()


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    cfg = load_config()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    client = OpenAI(api_key=cfg.api_key("openrouter"), base_url=OPENROUTER_BASE_URL)
    max_tokens = int(sys.argv[2]) if len(sys.argv) > 2 else cfg.llm_max_tokens
    for model in sys.argv[1].split(","):
        print(f"\n=== {model} (max_tokens={max_tokens}, KB_MIN_SCORE={cfg.kb_min_score})")
        latencies = []
        for question in QUESTIONS:
            try:
                latency, called, found, query, text = run_turn(
                    client, cfg, kb, model, question, max_tokens
                )
            except Exception as exc:  # noqa: BLE001 - in lỗi provider rồi đo tiếp
                print(f"  ERR {question}: {str(exc)[:200]}")
                continue
            latencies.append(latency)
            print(
                f"  {latency:5.2f}s tool={called} query={query!r} found={found}\n"
                f"         {question} -> {text[:200]!r}"
            )
        if latencies:
            print(
                f"  mean={statistics.mean(latencies):.2f}s "
                f"median={statistics.median(latencies):.2f}s n={len(latencies)}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
