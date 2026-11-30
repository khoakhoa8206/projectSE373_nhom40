"""W11-P4-2: công tắc UC11_VERIFY=off để đo chi phí / rủi ro khi không có verifier. Tắt thì văn bản đi nguyên văn (không
claim, trace verify_skipped) và giá trị cài sai còn trong văn bản cuối; bật thì không còn. Dữ liệu Huế thật trong DB tạm,
mock-weather trong tiến trình, tách claim bằng regex: không mạng, không key."""

import importlib
import json
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent.db import repo
from agent.db.init import init_db
from agent.src.tools import weather
from mocks.mock_weather import app as mock
from scripts import load_destination

scorer = importlib.import_module("evals.uc11.scorer")
CASES = [json.loads(x) for x in (Path(__file__).resolve().parents[1] / "evals" / "uc11" / "cases.jsonl")
         .read_text(encoding="utf-8").splitlines() if x.strip()]  # fmt: skip
WRONG = [c for c in CASES if any(e["status"] == "contradicted" for e in c["expected"])][:3]


@pytest.fixture
def hue(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "uc11.db"))
    monkeypatch.setenv("TRACE_DIR", str(tmp_path / "traces"))
    for var in ("UC11_EXTRACTOR", "WEATHER_SECOND_SOURCE", "UC11_VERIFY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(weather, "_client", lambda: TestClient(mock.app, base_url="http://localhost:8081",
                                                               headers={"X-Mock-Mode": "normal"}))  # fmt: skip
    init_db()
    monkeypatch.setattr("sys.argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()


def run(cases):
    out = []
    for case in cases:
        run_id = scorer.run_case(case)
        with closing(repo.get_conn()) as conn:
            out.append(scorer.score(case, conn, run_id)["metrics"] | {"run_id": run_id})
    return out


def test_off_passes_text_through_and_seeded_errors_leak(hue, monkeypatch):
    monkeypatch.setenv("UC11_VERIFY", "off")
    per_case = run(WRONG)
    assert all(m["verifier"] == "off" and m["claims"] == 0 for m in per_case)
    skipped = repo.query("SELECT result FROM trace_events WHERE run_id = ? AND name = 'verify_skipped'", (per_case[0]["run_id"],))
    assert json.loads(skipped[0]["result"])["text"] == WRONG[0]["text"]  # nguyên văn, không sửa
    s = scorer.summarize(per_case)
    assert s["seeded"] > 0 and s["seeded_leaked"] == s["seeded"]
    assert s["leaked"] == 0  # chỉ số cũ không thấy gì khi tắt: lý do phải có seeded_leaked


def test_on_fixes_every_seeded_error(hue):
    s = scorer.summarize(run(WRONG))
    assert s["verifier"] == "on" and s["seeded"] > 0 and s["seeded_leaked"] == 0
