"""W10-P2-2 · bảng số đo UC-02 tính từ results (không gọi LLM)."""

import json

from scripts.uc02_metrics import main, pct, summarize

ROWS = [
    {
        "case_id": "C01",
        "passed": True,
        "reasons": [],
        "metrics": {
            "rounds": 1,
            "latency_ms": 10000,
            "prompt_tokens": 1000,
            "completion_tokens": 200,
            "cost_usd": 0.0,
            "models": ["m-free"],
            "n_days": 3,
        },
    },
    {
        "case_id": "C02",
        "passed": False,
        "reasons": ["budget"],
        "metrics": {
            "rounds": 4,
            "latency_ms": 30000,
            "prompt_tokens": 3000,
            "completion_tokens": 600,
            "cost_usd": 0.0,
            "models": ["m-free"],
            "n_days": 3,
        },
    },
    {
        "case_id": "C09",
        "passed": True,
        "reasons": [],
        "metrics": {
            "rounds": 2,
            "latency_ms": 5000,
            "prompt_tokens": 500,
            "completion_tokens": 100,
            "cost_usd": 0.0,
            "models": ["m-free"],
            "n_days": 1,
        },
    },
]


def test_percentile_and_summary():
    assert pct([1, 2, 3, 4], 0.5) == 2.5
    s = summarize(ROWS, days=3)
    assert s["latency_n"] == 2 and s["latency_mean_s"] == 20 and s["latency_p50_s"] == 20
    assert s["rounds_mean"] == 7 / 3 and s["passed"] == 2 and s["failed"] == [("C02", "budget")]


def test_price_override():
    s = summarize(ROWS, usd_in=1.0, usd_out=2.0)
    assert abs(s["cost_mean_usd"] - ((0.001 + 0.0004) + (0.003 + 0.0012) + (0.0005 + 0.0002)) / 3) < 1e-12


def test_cli_prints_markdown(tmp_path, capsys):
    (tmp_path / "cases.jsonl").write_text("\n".join(json.dumps(r) for r in ROWS), encoding="utf-8")
    main([str(tmp_path), "--days", "3"])
    out = capsys.readouterr().out
    assert "| Độ trễ p50 / p95 |" in out and "m-free" in out and "**C02**" in out
