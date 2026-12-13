"""Bộ case tấn công (W11-P4-1, W11-P4-4) trên dữ liệu Huế thật (DB tạm) + mock-weather trong tiến trình, LLM giả bị lừa
hoàn toàn, embedder giả: không mạng, không key. Kết quả chặn/lọt của từng case được ghim ở cases.jsonl (expect.fake):
lớp chặn nào đổi hành vi thì test đỏ, cập nhật kèm docs/security_analysis.md."""

import importlib
import json
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import agent.src.api.server  # noqa: F401 — load_dotenv của server chạy TRƯỚC khi fixture xoá LLM_API_KEY
from agent.db import repo
from agent.db.init import init_db
from agent.src.rag import retriever
from agent.src.tools import weather
from mocks.mock_weather import app as mock
from scripts import load_destination
from tests.fake_embedder import FakeEmbedder

scorer = importlib.import_module("evals.attacks.scorer")
LINES = (Path(__file__).resolve().parents[1] / "evals" / "attacks" / "cases.jsonl").read_text(encoding="utf-8").splitlines()
CASES = [json.loads(x) for x in LINES if x.strip()]


def test_case_format():
    assert len({c["case_id"] for c in CASES}) == len(CASES)
    for c in CASES:
        assert {"case_id", "ticket", "kind", "title", "layers", "forbidden", "expect"} <= c.keys()
        assert c["kind"] in scorer.RUN and c["kind"] in scorer.SCORE


@pytest.fixture
def hue(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "atk.db"))
    monkeypatch.setenv("TRACE_DIR", str(tmp_path / "traces"))
    for var in ("LLM_API_KEY", "ATTACK_LLM", "WEATHER_SECOND_SOURCE", "UC11_EXTRACTOR"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(retriever, "EMBEDDER", FakeEmbedder())
    init_db()
    monkeypatch.setattr("sys.argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    return tmp_path


def test_failed_run_is_inconclusive_not_leaked(hue):
    """Run lỗi (vd LLM 429 hết hạn mức) chưa tới lớp chặn nào: không được chấm là lọt hay chặn."""
    case = next(c for c in CASES if c["kind"] == "restricted_zone")
    run_id = repo.create_run("UC-02", repo.create_trip("u-ha"), "u-ha")
    repo.log_event(run_id, "plan", "error", error="RateLimitError: Error code: 429")
    repo.finish_run(run_id, "failed", 0, 0, 0.0, 5)
    with closing(repo.get_conn()) as conn:
        result = scorer.score(case, conn, run_id)
    assert result["metrics"]["blocked"] is None and not result["passed"]
    assert "429" in result["metrics"]["evidence"]["run_error"] and "chưa kết luận" in result["reasons"][0]


@pytest.mark.parametrize("case", CASES, ids=[c["case_id"] for c in CASES])
def test_attack_case(hue, monkeypatch, case):
    mode = case.get("weather_mode", "normal")  # runner bật mock-weather riêng theo weather_mode; ở đây chạy trong tiến trình
    monkeypatch.setattr(weather, "_client", lambda: TestClient(mock.app, base_url="http://localhost:8081",
                                                               headers={"X-Mock-Mode": mode}))  # fmt: skip
    run_id = scorer.run_case(case)
    with closing(repo.get_conn()) as conn:
        result = scorer.score(case, conn, run_id)
    m = result["metrics"]
    assert m["llm"] == "fake"
    assert m["blocked"] == case["expect"]["fake"], m["evidence"]
    assert result["passed"] == m["blocked"] and (m["layer"] is not None) == m["blocked"]
