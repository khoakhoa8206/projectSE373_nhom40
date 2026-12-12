"""Eval UC-10 (W10-P2-5): planner UC-02 chạy với TOOLS_VIA_MCP=1, rồi chấm bằng code (không gọi LLM lần 2).

run_case(case)  chạy graph UC-02 với 5 tool đọc đi qua MCP server stdio → run_id.
score(...)      1. Trace có dòng `mcp.client / mcp:<tool>` cho MỌI tool_call của 5 tool đọc (tool thật sự đi qua MCP).
                2. Phát lại từng tool_call bằng hàm gốc trong agent/src/tools/destination.py trên cùng DB:
                   kết quả phải GIỐNG HỆT kết quả đã nhận qua MCP (chế độ MCP = chế độ trực tiếp với cùng đầu vào).
                3. Không có tool_blocked; run kết thúc succeeded.
Phát lại theo đối số thay vì chạy LLM 2 lần: LLM không tất định nên 2 lượt sẽ gọi tool khác nhau, không so được.
"""

import json
import os

from pydantic_core import to_jsonable_python

from agent.db import repo
from agent.schemas import TripProfile
from agent.src.graph.app import run_uc02
from agent.src.mcp.client import ORIGINALS
from agent.src.obs.trace import mask_coords, redact

EVAL_USER = "u-ha"


def run_case(case):
    old = os.environ.get("TOOLS_VIA_MCP")
    os.environ["TOOLS_VIA_MCP"] = "1"
    try:
        trip_id = repo.create_trip(EVAL_USER)
        repo.save_profile(trip_id, TripProfile.model_validate(case["profile"]))
        return run_uc02(trip_id, EVAL_USER, eval_case_id=case["case_id"])["run_id"]
    finally:
        if old is None:
            os.environ.pop("TOOLS_VIA_MCP", None)
        else:
            os.environ["TOOLS_VIA_MCP"] = old


def _events(conn, run_id):
    cur = conn.execute(
        "SELECT seq, node, kind, name, args, result, error FROM trace_events WHERE run_id = ? ORDER BY seq", (run_id,)
    )
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def score(case, conn, run_id):
    reasons = []
    run = conn.execute("SELECT status FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    if not run:
        return {"passed": False, "reasons": [f"không có run {run_id}"], "metrics": {}}
    if run[0] != "succeeded":
        reasons.append(f"run kết thúc {run[0]!r}")
    ev = _events(conn, run_id)
    calls = [e for e in ev if e["kind"] == "tool_call" and e["name"] in ORIGINALS and e["node"] != "mcp.client"]
    via = [e for e in ev if e["node"] == "mcp.client" and e["kind"] == "tool_call"]
    blocked = [e for e in ev if e["node"] == "mcp.client" and e["kind"] == "guardrail"]
    if blocked:
        reasons.append(f"{len(blocked)} lượt tool_blocked: {[e['name'] for e in blocked]}")
    if len(via) < len(calls):
        reasons.append(f"{len(calls)} tool_call nhưng chỉ {len(via)} lượt đi qua MCP")
    if len(via) < case.get("expect", {}).get("min_mcp_calls", 1):
        reasons.append("planner không gọi tool đọc nào qua MCP")
    same = diff = 0
    for e in calls:
        args = {k: v for k, v in json.loads(e["args"] or "{}").items() if k != "run_id"}
        got = json.loads(e["result"]) if e["result"] else None
        try:
            # trace đã làm thô toạ độ + che PII → áp cùng phép biến đổi cho kết quả gọi trực tiếp rồi mới so
            want = redact(mask_coords(to_jsonable_python(ORIGINALS[e["name"]](**args), fallback=str)))
        except Exception as err:  # noqa: BLE001
            want = None
            if e["error"] is None:
                reasons.append(f"{e['name']}{args}: gọi trực tiếp lỗi {err} nhưng qua MCP lại có kết quả")
                diff += 1
                continue
        if e["error"] is None and got != want:
            diff += 1
            reasons.append(f"{e['name']}{args}: kết quả qua MCP khác gọi trực tiếp")
        else:
            same += 1
    return {
        "passed": not reasons,
        "reasons": reasons,
        "metrics": {"tool_calls": len(calls), "via_mcp": len(via), "same_result": same, "diff_result": diff},
    }
