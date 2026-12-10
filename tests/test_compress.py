"""W11-P3-3: nén context hội thoại dài với LLM giả (không mạng, không key)."""

import json

import pytest

from agent.db import repo
from agent.src.memory.compress import SUMMARY_TITLE, ConversationSummary, compress, estimate_tokens, split_point

SYSTEM = {"role": "system", "content": "Bạn là trợ lý lên lịch trình du lịch Huế."}
PROFILE = {"start_date": "2026-12-10", "end_date": "2026-12-12", "adults": 2, "budget_total_vnd": 8000000}


def conversation(turns=30):
    """System + `turns` tin xen kẽ user/assistant, mỗi tin đủ dài để vượt ngưỡng nhỏ."""
    out = [SYSTEM]
    for i in range(turns):
        role = "user" if i % 2 == 0 else "assistant"
        out.append({"role": role, "content": f"Lượt {i}: " + "mình muốn đi Huế, thích ẩm thực và chùa chiền. " * 3})
    return out


class FakeSummarizer:
    def __init__(self, text="Người dùng đi Huế 2 người, thích ẩm thực; ngân sách đổi từ 5 triệu lên 8 triệu."):
        self.text, self.calls = text, []

    def __call__(self, old, profile):
        self.calls.append((old, profile))
        return ConversationSummary(summary=self.text, constraints=["ngân sách 8.000.000 VND (đổi từ 5.000.000)"])


@pytest.fixture
def run_id(db):
    trip_id = repo.create_trip("u-ha")
    return repo.create_run("UC-01", trip_id, "u-ha")


def compressed_events(run_id):
    rows = repo.query("SELECT result FROM trace_events WHERE run_id = ? AND name = 'context_compressed'", (run_id,))
    return [json.loads(r["result"]) for r in rows]


def test_short_history_is_untouched(run_id):
    messages, summarizer = conversation(4), FakeSummarizer()
    assert compress(messages, 10_000, summarize=summarizer, run_id=run_id) is messages
    assert summarizer.calls == [] and compressed_events(run_id) == []


def test_thirty_turns_shrink_and_keep_system_and_last_six(run_id):
    messages, summarizer = conversation(30), FakeSummarizer()
    out = compress(messages, 300, keep_last=6, summarize=summarizer, profile=PROFILE, run_id=run_id)
    assert len(out) == 1 + 1 + 6 < len(messages)
    assert out[0] == SYSTEM and out[-6:] == messages[-6:]  # system + 6 lượt cuối còn nguyên
    assert out[1]["role"] == "system" and out[1]["content"].startswith(SUMMARY_TITLE)
    assert summarizer.calls[0][0] == messages[1:-6] and summarizer.calls[0][1] == PROFILE  # chỉ phần giữa đi tóm tắt
    event = compressed_events(run_id)[0]
    assert event["tokens_before"] == estimate_tokens(messages) > event["tokens_after"] == estimate_tokens(out)
    assert (event["messages_before"], event["messages_after"], event["summarized"]) == (31, 8, 24)
    assert messages[1]["content"].startswith("Lượt 0")  # danh sách gốc không bị sửa


def test_profile_is_copied_verbatim_even_if_summary_misses_it(run_id):
    out = compress(conversation(30), 300, summarize=FakeSummarizer("Nói chuyện về Huế."), profile=PROFILE)
    assert json.dumps(PROFILE, ensure_ascii=False) in out[1]["content"]
    assert compressed_events(run_id) == []  # không truyền run_id thì không ghi trace


def tool_round(i):
    calls = [{"id": f"c{i}a", "type": "function", "function": {"name": "get_weather", "arguments": "{}"}},
             {"id": f"c{i}b", "type": "function", "function": {"name": "search_poi", "arguments": "{}"}}]
    return [{"role": "assistant", "content": None, "tool_calls": calls},
            {"role": "tool", "tool_call_id": f"c{i}a", "content": "nắng " * 40},
            {"role": "tool", "tool_call_id": f"c{i}b", "content": "Đại Nội " * 40}]


def assert_tool_pairs_intact(messages):
    open_ids = set()
    for message in messages:
        if message["role"] == "assistant" and message.get("tool_calls"):
            open_ids = {c["id"] for c in message["tool_calls"]}
        elif message["role"] == "tool":
            assert message["tool_call_id"] in open_ids, f"tool {message['tool_call_id']} mất tin assistant gọi nó"


@pytest.mark.parametrize("keep_last", [1, 2, 3, 4, 5, 6])
def test_cut_never_splits_tool_call_and_result(run_id, keep_last):
    messages = [SYSTEM, {"role": "user", "content": "Lập lịch 2 ngày ở Huế."}]
    for i in range(6):
        messages += tool_round(i)
    out = compress(messages, 200, keep_last=keep_last, summarize=FakeSummarizer(), run_id=run_id)
    assert len(out) < len(messages)
    assert_tool_pairs_intact(out)
    kept = out[2:]
    assert kept == messages[len(messages) - len(kept):] and len(kept) >= keep_last
    assert kept[0]["role"] == "assistant" and kept[0].get("tool_calls")  # phần giữ mở đầu bằng tin gọi tool


def test_split_point_moves_back_over_tool_results():
    messages = [SYSTEM, {"role": "user", "content": "x"}, *tool_round(0)]
    assert split_point(messages, 1, keep_last=1) == 2  # rơi vào tool → lùi về tin assistant gọi tool
    assert split_point(messages, 1, keep_last=10) == 1  # không cắt vào system


def test_summary_longer_than_original_keeps_original(run_id):
    messages = conversation(10)
    out = compress(messages, 100, summarize=FakeSummarizer("rất dài " * 500), run_id=run_id)
    assert out is messages
    event = compressed_events(run_id)[0]
    assert event["summarized"] == 0 and event["tokens_after"] == event["tokens_before"]


def test_estimate_counts_tool_calls():
    plain = [{"role": "assistant", "content": None}]
    with_calls = [{"role": "assistant", "content": None, "tool_calls": tool_round(0)[0]["tool_calls"]}]
    assert estimate_tokens(plain) == 4 and estimate_tokens(with_calls) > 40
