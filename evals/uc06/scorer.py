"""Plug-in eval UC-06: 3 reviewer LLM thật đọc lịch trình cài sẵn lỗi (evals/fixtures/itineraries/bad_*.json của P2).

run_case(case) -> run_id   lưu lịch trình lỗi vào DB của case, lấy dự báo từ mock-weather, gọi đúng node review của graph
score(case, conn, run_id)  so review_findings với expected_findings.jsonl, và chạy validator code trên cùng lịch trình

Chỉ tính finding medium/high (thứ thật sự gửi về planner); riêng unpriced_item tính cả low vì prompt yêu cầu low.
metrics: caught = đúng loại lỗi, trỏ đúng slot hoặc trỏ cả chuyến; slot_exact = trỏ đúng slot cài lỗi; false_alarms =
finding medium/high không khớp lỗi cài nào (có thể là góp ý hợp lý, vẫn tính là báo nhầm); code_caught = validator code
tự bắt được (trường hợp không có reviewer)."""

import json
import re
import sqlite3
import time
from datetime import timedelta
from pathlib import Path

from agent.db import repo
from agent.schemas import Itinerary, TripProfile
from agent.src.graph.app import default_tools
from agent.src.graph.loop import make_client, ms, run_tool
from agent.src.nodes.review import ROLES, review
from agent.src.nodes.verify import fold
from agent.src.tools.weather import get_weather_forecast
from agent.src.validation.validator import check_fabrication, validate

EVAL_USER = "u-ha"
HERE = Path(__file__).parent
FIXTURES = HERE.parent / "fixtures" / "itineraries"
EXPECTED = [json.loads(x) for x in (HERE / "expected_findings.jsonl").read_text(encoding="utf-8").splitlines() if x]
# Reviewer tự đặt tên rule (snake_case) nên nhận loại lỗi theo từ khoá trong rule + message, đã bỏ dấu.
KEYWORDS = {
    "opening_hours": r"opening|closed|closing|gio mo|mo cua|dong cua|ngoai gio|nghi trua|thu hai|lunch",
    "budget": r"budget|ngan sach",
    "fabricated_value": r"price|cost|fabricat|\bgia ve\b|don gia|chua co gia|khong co gia",
    "restricted_area": r"restrict|han che|quan su|khu cam|vung cam|military",
    "overload": r"overload|too_many|pace|walking|child|min_age|mobility|qua tai|qua nhieu|day_load",
    "overlap": r"overlap|travel|transit|chong|trung gio|di chuyen|khong du thoi gian|khong kip|conflict",
    "weather": r"weather|rain|flood|mua|lu |ngoai troi|thoi tiet",
    "unpriced_item": r"unpriced|missing|unknown|chua co gia|chua xac minh|gia null|thieu gia|khong co gia|price",
}


def load(case):
    doc = json.loads((FIXTURES / case["itinerary"]).read_text(encoding="utf-8"))
    return doc, [e for e in EXPECTED if e["fixture"] == case["itinerary"]]


def run_case(case, client=None, tools=None):
    doc, _ = load(case)
    profile = TripProfile.model_validate(doc["profile"])
    trip_id = repo.create_trip(EVAL_USER)
    profile_id = repo.save_profile(trip_id, profile)
    run_id = repo.create_run("UC-06", trip_id, EVAL_USER, eval_case_id=case["case_id"])
    itinerary = Itinerary.model_validate(doc["itinerary"] | {
        "trip_id": trip_id, "profile_id": profile_id, "run_id": run_id, "status": "validated", "planner_rounds": 1})
    repo.save_itinerary(itinerary, [])
    tools, usage, t0 = tools or default_tools(), {"in": 0, "out": 0, "cost": 0.0}, time.perf_counter()
    for i in range((profile.end_date - profile.start_date).days + 1):
        day = (profile.start_date + timedelta(days=i)).isoformat()
        run_tool(get_weather_forecast, {"destination_id": "hue", "date": day}, run_id, "eval.uc06")
    state = {"run_id": run_id, "trip_id": trip_id, "itinerary": itinerary, "profile": profile}
    review(state, client or make_client(), tools, usage)
    repo.finish_run(run_id, "succeeded", usage["in"], usage["out"], usage["cost"], ms(t0))
    return run_id


def matches(expected, finding):
    same_slot = finding["slot_ref"] == expected["slot_ref"]
    text = fold(f"{finding['rule']} {finding['message']} ")
    return (same_slot or None in (finding["slot_ref"], expected["slot_ref"])) and (
        expected["rule"] == finding["rule"] or bool(re.search(KEYWORDS[expected["rule"]], text))) and (
        finding["severity"] != "low" or expected["rule"] == "unpriced_item")  # fmt: skip


def score(case, conn, run_id):
    conn.row_factory = sqlite3.Row

    def rows(sql):
        return [dict(r) for r in conn.execute(sql, (run_id,)).fetchall()]

    findings = rows("SELECT p.reviewer, f.slot_ref, f.severity, f.rule, f.message FROM review_findings f"
                    " JOIN review_reports p USING (report_id) WHERE p.run_id = ?")  # fmt: skip
    reports = rows("SELECT reviewer, verdict FROM review_reports WHERE run_id = ?")
    dropped = rows("SELECT result FROM trace_events WHERE run_id = ? AND name = 'unknown_slot_ref'")
    doc, expected = load(case)
    itinerary = Itinerary.model_validate(repo.itinerary_for_trip(rows("SELECT trip_id FROM runs WHERE run_id = ?")[0]["trip_id"]))
    profile = TripProfile.model_validate(doc["profile"])
    code = {(v.rule, v.slot_id) for v in validate(itinerary, profile, repo.weather_for_run(run_id)) + check_fabrication(itinerary)}

    caught, exact, missed, used = 0, 0, [], []
    for e in sorted(expected, key=lambda e: e["slot_ref"] is None):  # lỗi có slot chọn trước
        hits = [f for f in findings if f not in used and matches(e, f)]  # 1 finding chỉ tính cho 1 lỗi cài
        caught += bool(hits)
        exact += any(f["slot_ref"] == e["slot_ref"] for f in hits)
        used += hits
        if not hits:
            missed.append(f"{e['rule']}@{e['slot_ref'] or 'cả chuyến'}")
    strong = [f for f in findings if f["severity"] != "low"]
    alarms = [f for f in strong if not any(matches(e, f) for e in expected)]
    reasons = [f"bỏ sót {m}" for m in missed]
    if len(reports) < len(ROLES):
        reasons.append(f"chỉ {len(reports)}/{len(ROLES)} reviewer nộp báo cáo")
    if not expected and any(r["verdict"] == "request_changes" for r in reports):
        reasons.append(f"lịch đúng mà vẫn đòi sửa: {[f['rule'] for f in strong]}")
    return {"passed": not reasons, "reasons": reasons, "metrics": {
        "seeded": len(expected), "caught": caught, "slot_exact": exact, "strong_findings": len(strong),
        "false_alarms": len(alarms), "reports": len(reports), "invented_slot_ref": len(dropped),
        "code_caught": sum(any(r == e["rule"] and s in (e["slot_ref"], None) for r, s in code) for e in expected),
        "findings": findings}}  # fmt: skip
