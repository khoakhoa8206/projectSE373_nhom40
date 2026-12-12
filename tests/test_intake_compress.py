"""W11-P3-3: node intake nén hội thoại dài trước khi trích TripProfile (LLM giả, không mạng, không key)."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletion

from agent.db import repo
from agent.schemas import TripProfile
from agent.src.memory.compress import SUMMARY_SYSTEM, SUMMARY_TITLE
from agent.src.nodes.intake import intake

PROFILE = {"start_date": "2026-12-10", "end_date": "2026-12-12", "adults": 2, "budget_total_vnd": 8000000}
FIRST = "Lượt đầu: mình đi Huế với vợ, ngân sách 5 triệu, thích ẩm thực."


class TwoRoleLLM:
    """Trả tóm tắt khi system prompt là của compress, trả hồ sơ UC-01 khi là của intake; ghi lại mọi request."""

    def __init__(self):
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(copy.deepcopy(kwargs))
        if kwargs["messages"][0]["content"].startswith(SUMMARY_SYSTEM[:40]):
            answer = {"summary": "Hai người đi Huế, thích ẩm thực; ngân sách đổi từ 5 triệu lên 8 triệu.",
                      "constraints": ["ngân sách 8.000.000 VND (trước là 5.000.000)", "thích ẩm thực"]}
        else:
            answer = {"profile": PROFILE | {"interests": ["ẩm thực"]}, "destination_text": "Huế", "conflicts": []}
        return ChatCompletion.model_validate({
            "id": "t", "object": "chat.completion", "created": 0, "model": "fake",
            "choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "tool_calls": [
                {"id": "s", "type": "function", "function": {"name": "submit_result", "arguments": json.dumps(answer)}}]}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})


@pytest.fixture
def state(db):
    trip_id = repo.create_trip("u-ha")
    return {"trip_id": trip_id, "user_id": "u-ha", "run_id": repo.create_run("UC-01", trip_id, "u-ha")}


def add_turns(state, n):
    for i in range(n):
        role = "user" if i % 2 == 0 else "assistant"
        text = FIRST if i == 0 else f"Lượt {i}: " + "hỏi thêm về lịch trình, món ăn và chỗ ở gần sông Hương. " * 2
        repo.add_message(state["trip_id"], state["user_id"], role, text, run_id=state["run_id"])


def events(state, name):
    rows = repo.query("SELECT result FROM trace_events WHERE run_id = ? AND name = ?", (state["run_id"], name))
    return [json.loads(r["result"]) for r in rows]


def usage():
    return {"in": 0, "out": 0, "cost": 0.0}


def test_long_conversation_is_compressed_before_extraction(state):
    add_turns(state, 24)
    llm = TwoRoleLLM()
    result = intake(state, llm, usage())
    assert result["route"] == "plan" and result["profile"].budget_total_vnd == 8000000
    assert len(llm.requests) == 2  # 1 lần tóm tắt + 1 lần trích hồ sơ
    prompt = llm.requests[1]["messages"][1]["content"]  # câu hỏi gửi intake = hội thoại đã nén
    sent = json.loads(prompt)
    assert sent[0]["role"] == "system" and sent[0]["content"].startswith(SUMMARY_TITLE)
    assert len(sent) == 1 + 6 and FIRST not in prompt  # tin cũ chỉ còn trong tóm tắt
    stored = repo.query("SELECT content FROM messages WHERE trip_id = ? ORDER BY created_at, rowid", (state["trip_id"],))
    assert [m["content"] for m in sent[1:]] == [m["content"] for m in stored[-6:]]  # 6 lượt cuối nguyên văn
    event = events(state, "context_compressed")[0]
    assert event["tokens_before"] > event["tokens_after"] and event["messages_before"] == 24


def test_saved_profile_is_kept_verbatim_in_summary(state):
    repo.save_profile(state["trip_id"], TripProfile.model_validate(PROFILE | {"budget_total_vnd": 5000000}))
    add_turns(state, 24)
    llm = TwoRoleLLM()
    intake(state, llm, usage())
    summary_note = json.loads(llm.requests[1]["messages"][1]["content"])[0]["content"]
    assert '"budget_total_vnd": 5000000' in summary_note  # mốc đã chốt chép nguyên, không qua LLM
    assert '"budget_total_vnd": 5000000' in llm.requests[0]["messages"][1]["content"]  # người tóm tắt cũng thấy mốc


def test_short_conversation_is_not_compressed(state):
    """Hội thoại UC-01 bình thường (vài lượt) giữ nguyên: 1 request, không có trace nén."""
    add_turns(state, 3)
    llm = TwoRoleLLM()
    intake(state, llm, usage())
    assert len(llm.requests) == 1 and events(state, "context_compressed") == []
    assert FIRST in llm.requests[0]["messages"][1]["content"]


def test_budget_comes_from_env(state, monkeypatch):
    monkeypatch.setenv("CONTEXT_BUDGET_TOKENS", "100000")
    add_turns(state, 24)
    llm = TwoRoleLLM()
    intake(state, llm, usage())
    assert len(llm.requests) == 1 and events(state, "context_compressed") == []


def test_default_budget_leaves_uc01_eval_conversations_alone():
    """Ngưỡng mặc định không chạm hội thoại UC-01 bình thường (eval của P2: tối đa 2 lượt người dùng)."""
    from agent.src.memory.compress import DEFAULT_BUDGET_TOKENS, estimate_tokens
    from agent.src.nodes.intake import QUESTIONS
    from evals.uc01.scorer import expand_case

    lines = Path("evals/uc01/cases.jsonl").read_text(encoding="utf-8").splitlines()
    cases = [expand_case(json.loads(line)) for line in lines if line.strip()]
    sizes = []
    for lang in (0, 1):  # tin hỏi lại dài nhất có thể: 3 câu dài nhất, dạng JSON (app lưu dạng chữ, ngắn hơn)
        longest = sorted(QUESTIONS.items(), key=lambda kv: -len(kv[1][lang]))[:3]
        ask = json.dumps({"questions": [{"field": f, "text": t[lang]} for f, t in longest], "conflicts": []},
                         ensure_ascii=False)  # fmt: skip
        for case in cases:
            messages = []
            for i, text in enumerate(case["turns"]):
                messages.append({"role": "user", "content": text})
                if i < len(case["turns"]) - 1:
                    messages.append({"role": "assistant", "content": ask})
            sizes.append(estimate_tokens(messages))
    assert len(cases) == 27 and max(sizes) == 142 < DEFAULT_BUDGET_TOKENS / 2  # số ghi trong docstring compress.py
