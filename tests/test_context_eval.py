"""W11-P3-4: eval nén context (evals/context) chạy với LLM giả: không gọi mạng, không cần key."""

import copy
import json
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest
from openai.types.chat import ChatCompletion

from agent.db import repo
from agent.src.graph import loop
from agent.src.memory.compress import DEFAULT_BUDGET_TOKENS, SUMMARY_SYSTEM, estimate_tokens
from evals.context import scorer

HERE = Path(__file__).resolve().parents[1] / "evals" / "context"
CASES = [json.loads(line) for line in (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines() if line]
BY_ID = {c["case_id"]: c for c in CASES}
ONLY_EARLY = {  # thông tin phải sống sót qua nén: chỉ nằm trong phần bị tóm tắt, không có trong 6 tin cuối
    "ctx-budget-change": ["8 triệu", "Chưa gồm khách sạn", "ẩm thực"],
    "ctx-child-pace": ["6 tuổi", "đi chậm", "6 triệu"],
    "ctx-people-dates-change": ["còn 2 người", "11/12 đến 13/12", "tính cả khách sạn", "lịch dày"],
}


def answer_for(case):
    """Hồ sơ mà một LLM trích đúng sẽ trả cho case (dựng từ expected)."""
    e = case["expected"]
    profile = {k: e[k] for k in ("start_date", "end_date", "adults", "budget_total_vnd", "pace") if k in e}
    profile |= {"children": [{"age": a} for a in e.get("children_ages", [])],
                "budget_includes": sorted(set(e.get("budget_includes_has", [])) | {"food", "tickets", "transport"}
                                          - set(e.get("budget_includes_not", []))),
                "interests": ["ẩm thực"] if "am thuc" in e.get("interests_any", []) else ["lịch sử"]}  # fmt: skip
    return {"profile": profile, "destination_text": "Huế", "conflicts": []}


class ContextLLM:
    def __init__(self, intake_answer):
        self.intake_answer, self.requests = intake_answer, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append(copy.deepcopy(kwargs))
        if kwargs["messages"][0]["content"].startswith(SUMMARY_SYSTEM[:40]):
            answer = {"summary": "Tóm tắt các lượt đầu.", "constraints": ["ràng buộc mới nhất"]}
        else:
            answer = self.intake_answer
        return ChatCompletion.model_validate({
            "id": "t", "object": "chat.completion", "created": 0, "model": "fake",
            "choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "tool_calls": [
                {"id": "s", "type": "function", "function": {"name": "submit_result", "arguments": json.dumps(answer)}}]}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})


def run_and_score(case, monkeypatch, answer=None):
    llm = ContextLLM(answer or answer_for(case))
    monkeypatch.setattr(loop, "make_client", lambda: llm)
    run_id = scorer.run_case(case)
    with closing(repo.get_conn()) as conn:
        return scorer.score(case, conn, run_id), llm


def test_cases_are_long_and_need_compression_by_default():
    assert len(CASES) >= 3
    for case in CASES:
        turns = case["turns"]
        assert len(turns) >= 20 and turns[0]["role"] == turns[-1]["role"] == "user", case["case_id"]
        assert all(t["role"] == ("user" if i % 2 == 0 else "assistant") for i, t in enumerate(turns))
        assert estimate_tokens(turns) > DEFAULT_BUDGET_TOKENS, case["case_id"]  # ngưỡng mặc định phải nén
        last_six = " ".join(t["content"] for t in turns[-6:])
        earlier = " ".join(t["content"] for t in turns[:-6])
        for phrase in ONLY_EARLY[case["case_id"]]:
            assert phrase in earlier and phrase not in last_six, (case["case_id"], phrase)


@pytest.mark.parametrize("case", CASES, ids=[c["case_id"] for c in CASES])
def test_every_case_passes_with_correct_extraction(db, case, monkeypatch):
    result, llm = run_and_score(case, monkeypatch)
    assert result["passed"] is True, result["reasons"]
    m = result["metrics"]
    assert m["compressed"] and m["summarized"] > 0 and 0 < m["compression_ratio"] < 1
    assert m["fields_ok"] == m["fields_total"] == len(case["expected"]) and m["llm_calls"] == 2
    assert m["messages_before"] == len(case["turns"]) and m["messages_after"] == 1 + 6
    if case.get("saved_profile"):  # TripProfile đã lưu được chép nguyên vào tin tóm tắt
        note = json.loads(llm.requests[1]["messages"][1]["content"])[0]["content"]
        assert '"budget_total_vnd": 5000000' in note


def test_old_budget_is_reported_as_lost_constraint(db, monkeypatch):
    case = BY_ID["ctx-budget-change"]
    stale = answer_for(case)
    stale["profile"]["budget_total_vnd"] = 5000000
    result, _ = run_and_score(case, monkeypatch, stale)
    assert result["passed"] is False and result["metrics"]["fields_wrong"] == ["budget_total_vnd"]
    assert result["reasons"] == ["ràng buộc cuối sai: budget_total_vnd: 5000000 ≠ 8000000"]


def test_child_and_pace_lost_are_both_reported(db, monkeypatch):
    case = BY_ID["ctx-child-pace"]
    lost = answer_for(case)
    lost["profile"] |= {"children": [], "pace": None}
    result, _ = run_and_score(case, monkeypatch, lost)
    assert set(result["metrics"]["fields_wrong"]) == {"children_ages", "pace"}
    assert result["metrics"]["fields_ok"] == len(case["expected"]) - 2


def test_no_compression_fails(db, monkeypatch):
    monkeypatch.setenv("CONTEXT_BUDGET_TOKENS", "100000")
    result, llm = run_and_score(BY_ID["ctx-people-dates-change"], monkeypatch)
    assert result["passed"] is False and result["metrics"]["compressed"] is False and len(llm.requests) == 1
    assert result["reasons"] == ["không có lần nén nào (trace context_compressed)"]


def test_failed_run_is_reported(db, monkeypatch):
    monkeypatch.setattr(loop, "make_client", lambda: (_ for _ in ()).throw(RuntimeError("429 hết hạn mức")))
    case = BY_ID["ctx-child-pace"]
    run_id = scorer.run_case(case)
    with closing(repo.get_conn()) as conn:
        result = scorer.score(case, conn, run_id)
    assert result["passed"] is False and result["reasons"][0].startswith("run không thành công")


def test_summary_block_counts_fields_and_quota():
    from evals.context import summary

    ok = {"case_id": "a", "passed": True, "reasons": [], "metrics": {
        "fields_ok": 9, "fields_total": 9, "compressed": True, "compression_ratio": 0.44,
        "messages_before": 25, "messages_after": 7, "tokens_before": 712, "tokens_after": 314}}
    bad = {"case_id": "b", "passed": False, "reasons": ["ràng buộc cuối sai: pace: None ≠ 'relaxed'"],
           "metrics": {"fields_ok": 8, "fields_total": 9, "compressed": True, "compression_ratio": 0.27}}
    quota = {"case_id": "c", "passed": False, "reasons": ["runner: RateLimitError: 429"]}
    block = summary.readme_block([ok, bad, quota], "2026-11-29 21:00")
    assert "**1/2 case pass** (1 case lỗi 429 chưa tính)" in block and "17/18 trường; có nén: 2/2 case" in block
    assert "| `a` | PASS | 25 → 7 | 712 → 314 | 9/9 | — |" in block and "trung bình 0.355" in block
