"""Scorer UC-06 với reviewer giả: bắt đúng lỗi cài → pass; im lặng → fail, đếm đúng số bỏ sót."""

import importlib
import json
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from agent.db import repo
from agent.db.init import init_db
from agent.src.tools import weather
from mocks.mock_weather import app as mock
from scripts import load_destination
from tests.test_uc02 import TOOLS
from tests.test_uc06_review import APPROVE, ReviewerLLM

scorer = importlib.import_module("evals.uc06.scorer")
CASES = [json.loads(x) for x in (scorer.HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def hue(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "uc06.db"))
    monkeypatch.setenv("TRACE_DIR", str(tmp_path / "traces"))
    init_db()
    monkeypatch.setattr("sys.argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    monkeypatch.setattr(weather, "_client", lambda: TestClient(mock.app, base_url="http://localhost:8081"))


def grade(case, reports):
    run_id = scorer.run_case(case, ReviewerLLM(reports), TOOLS)
    with closing(repo.get_conn()) as conn:
        return scorer.score(case, conn, run_id)


def test_cases_cover_every_fixture():
    assert {c["itinerary"] for c in CASES} - {"01-hop-le.json"} == {e["fixture"] for e in scorer.EXPECTED}


CASE_01 = next(c for c in CASES if c["case_id"] == "uc06-01")


def test_caught_and_false_alarm(hue):
    right = {"slot_ref": "bad-01:d1-s3", "severity": "high", "rule": "opening_hours_violation", "message": "Đóng cửa 17:00"}
    wrong = {"slot_ref": "bad-01:d1-s1", "severity": "medium", "rule": "route_order", "message": "đi vòng"}
    good = grade(CASE_01, {"local_expert": {"verdict": "request_changes", "findings": [right, wrong]}})
    assert good["passed"] and good["metrics"]["slot_exact"] == 1 and good["metrics"]["false_alarms"] == 1
    assert good["metrics"]["code_caught"] == 1  # validator code cũng bắt được lỗi này


def test_silent_reviewer_fails(hue):
    silent = grade(CASE_01, {"local_expert": APPROVE})
    assert not silent["passed"] and silent["metrics"]["caught"] == 0
