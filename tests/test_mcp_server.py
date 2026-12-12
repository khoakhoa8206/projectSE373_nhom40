"""W10-P2-4/5 · MCP server stdio bọc 5 tool đọc + client/cờ TOOLS_VIA_MCP (không gọi mạng, LLM giả)."""

import json

import pytest

from agent.db import repo
from agent.db.init import init_db
from agent.schemas import TripProfile
from agent.src.graph import app
from agent.src.graph.loop import tool_spec
from agent.src.mcp import client as mcp_client
from agent.src.mcp.client import ORIGINALS, MCPToolClient, load_approved, mcp_tools
from agent.src.tools import destination
from scripts import load_destination

READ = {"search_poi", "get_poi", "get_opening_hours", "get_travel_time", "check_restricted_area"}


@pytest.fixture(scope="module")
def hue_db(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setenv("DB_PATH", str(tmp_path_factory.mktemp("mcp") / "mcp.db"))
    init_db()
    mp.setattr("sys.argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    yield
    mp.undo()


@pytest.fixture(scope="module")
def client(hue_db):
    c = MCPToolClient()
    yield c
    c.close()


def test_server_lists_exactly_five_read_tools(client):
    assert set(client.tools) == READ and not client.blocked
    for tool in client.tools.values():
        assert tool.annotations.readOnlyHint is True and tool.annotations.destructiveHint is False
    assert not {"get_weather_forecast", "save_profile", "sum_expenses"} & set(client.tools)


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("get_poi", {"poi_id": "hue-dai-noi"}),
        ("search_poi", {"destination_id": "hue", "category": "attraction", "limit": 5}),
        ("get_opening_hours", {"poi_id": "hue-bao-tang-ho-chi-minh", "date": "2026-11-30"}),
        ("get_travel_time", {"from_poi_id": "hue-dai-noi", "to_poi_id": "hue-lang-tu-duc", "mode": "drive"}),
        ("check_restricted_area", {"poi_id": "hue-dai-noi", "date": "2026-12-01"}),
    ],
)
def test_call_tool_matches_direct_call(client, name, args):
    assert client.call(name, args) == json.loads(json.dumps(ORIGINALS[name](**args)))


def test_errors_pass_through_not_guessed(client):
    with pytest.raises(ValueError, match="không tồn tại"):
        client.call("get_poi", {"poi_id": "khong-co"})


def test_rug_pull_or_unknown_tool_is_blocked(hue_db):
    approved = load_approved() | {"get_poi": "0" * 64}
    c = MCPToolClient(approved=approved)
    try:
        assert "get_poi" in c.blocked and c.blocked["get_poi"]["reason"] == "mô tả khác bản đã duyệt"
        with pytest.raises(PermissionError, match="tool_blocked"):
            c.call("get_poi", {"poi_id": "hue-dai-noi"})
        with pytest.raises(PermissionError, match="tool_blocked"):
            c.call("delete_everything", {})
        assert c.call("search_poi", {"destination_id": "hue", "limit": 1})  # tool còn lại vẫn dùng được
    finally:
        c.close()


def test_proxy_has_same_tool_spec_and_logs_mcp_trace(client, hue_db):
    proxies = {f.__name__: f for f in mcp_tools(lambda: client)}
    assert list(proxies) == list(ORIGINALS)
    for name, fn in proxies.items():
        assert tool_spec(fn) == tool_spec(ORIGINALS[name])  # LLM thấy y hệt
    trip = repo.create_trip("u-ha")
    run_id = repo.create_run("UC-02", trip, "u-ha")
    assert proxies["get_poi"]("hue-dai-noi", run_id=run_id) == destination.get_poi("hue-dai-noi")
    ev = repo.query("SELECT node, kind, name, error FROM trace_events WHERE run_id = ?", (run_id,))
    assert {"node": "mcp.client", "kind": "tool_call", "name": "mcp:get_poi", "error": None} in ev


def test_flag_switches_default_tools(monkeypatch):
    monkeypatch.delenv("TOOLS_VIA_MCP", raising=False)
    assert not any(getattr(f, "via_mcp", False) for f in app.default_tools())
    monkeypatch.setenv("TOOLS_VIA_MCP", "1")
    tools = app.default_tools()
    assert [f.__name__ for f in tools if getattr(f, "via_mcp", False)] == list(ORIGINALS)
    assert tools[-1].__name__ == "get_weather_forecast"  # tool ghi snapshot thời tiết không đi qua MCP


def test_uc10_scorer_on_graph_run_with_fake_llm(client, hue_db, monkeypatch):
    """Eval UC-10 end-to-end với LLM giả: planner gọi tool qua MCP, scorer phát lại và so kết quả."""
    from contextlib import closing

    from evals.uc10 import scorer
    from tests.test_p2_bundle_integration import DemoLLM

    monkeypatch.setattr(mcp_client, "get_client", lambda: client)
    monkeypatch.setenv("TOOLS_VIA_MCP", "1")
    tools = [*mcp_tools(lambda: client), *app.default_tools()[5:]]
    trip = repo.create_trip("u-ha")
    profile = {"start_date": "2026-11-27", "end_date": "2026-11-29", "adults": 1, "budget_total_vnd": 1000000,
               "pace": "relaxed", "interests": ["history"]}  # fmt: skip
    repo.save_profile(trip, TripProfile.model_validate(profile))
    monkeypatch.setattr(app, "make_client", DemoLLM)
    from agent.src.tools import weather

    monkeypatch.setattr(weather, "get_weather_forecast", lambda *a, **k: {"status": "no_forecast"})
    res = app.run_uc02(trip, "u-ha", tools=tools)
    with closing(repo.get_conn()) as conn:
        out = scorer.score({"case_id": "M01", "expect": {"min_mcp_calls": 1}}, conn, res["run_id"])
    assert out["metrics"]["via_mcp"] >= 1 and out["metrics"]["diff_result"] == 0
    assert not [r for r in out["reasons"] if "MCP" in r or "blocked" in r], out
