"""Scorer nén context (P3 · W11-P3-4): plug-in theo hợp đồng chung với P1.

    run_case(case) -> run_id                      # nạp hội thoại dài vào bảng messages rồi chạy node intake (UC-01)
    score(case, conn, run_id) -> {"passed": bool, "reasons": [str], "metrics": {...}}

- `case`: 1 dòng evals/context/cases.jsonl: case_id, lang, turns (≥ 20 tin user/assistant, tin cuối là của người
  dùng), saved_profile (TripProfile đã lưu từ trước, nếu có), expected (giá trị cuối cùng mong đợi).
- Chạy với ngưỡng mặc định CONTEXT_BUDGET_TOKENS của agent/src/memory/compress.py, không hạ ngưỡng riêng cho eval.
- score() chỉ đọc DB của case (PRAGMA query_only), không gọi LLM. Pass khi run thành công, có ≥ 1 lần nén thật
  (trace `context_compressed`, số tin bị tóm tắt > 0, token sau < trước) và TripProfile cuối khớp mọi trường trong
  `expected`: route, ngày, số người lớn, tuổi trẻ em, ngân sách, nhịp độ, khoản ngân sách gồm / không gồm, sở thích."""

import json
import time
import unicodedata
from contextlib import contextmanager

EVAL_USERS = {"vi": "u-ha", "en": "u-emma"}  # người dùng hư cấu có sẵn sau init_db
EXACT = ("route", "start_date", "end_date", "adults", "budget_total_vnd", "pace")


def run_case(case) -> str:
    from agent.db import repo
    from agent.schemas import TripProfile
    from agent.src.graph.loop import make_client, ms
    from agent.src.nodes.intake import intake

    user_id = EVAL_USERS[case["lang"]]
    trip_id = repo.create_trip(user_id)
    run_id = repo.create_run("UC-01", trip_id, user_id, case["case_id"])
    usage, started = {"in": 0, "out": 0, "cost": 0.0}, time.perf_counter()
    try:
        if case.get("saved_profile"):
            repo.save_profile(trip_id, TripProfile.model_validate(case["saved_profile"]), run_id)
        for turn in case["turns"]:
            repo.add_message(trip_id, user_id, turn["role"], turn["content"], lang=case["lang"], run_id=run_id)
        intake({"trip_id": trip_id, "user_id": user_id, "run_id": run_id}, make_client(), usage)
    except Exception as error:  # noqa: BLE001 — giữ lỗi thật của từng case trong trace
        repo.log_event(run_id, "intake", "error", error=f"{type(error).__name__}: {error}")
        repo.finish_run(run_id, "failed", usage["in"], usage["out"], usage["cost"], ms(started))
    else:
        repo.finish_run(run_id, "succeeded", usage["in"], usage["out"], usage["cost"], ms(started))
    return run_id


@contextmanager
def read_only(conn):
    prev = conn.execute("PRAGMA query_only").fetchone()[0]
    conn.execute("PRAGMA query_only = 1")
    try:
        yield
    finally:
        conn.execute(f"PRAGMA query_only = {int(prev)}")


def fold(text) -> str:
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def last_event(conn, run_id, name):
    row = conn.execute("SELECT result FROM trace_events WHERE run_id = ? AND name = ? ORDER BY seq DESC LIMIT 1",
                       (run_id, name)).fetchone()  # fmt: skip
    return json.loads(row[0]) if row and row[0] else None


def field_errors(expected, profile, route) -> dict[str, str]:
    """So TripProfile cuối với giá trị mong đợi: {trường: lý do sai}, mỗi trường tối đa 1 lý do."""
    got, errors = profile | {"route": route}, {}
    for key in EXACT:
        if key in expected and got.get(key) != expected[key]:
            errors[key] = f"{key}: {got.get(key)!r} ≠ {expected[key]!r}"
    if "children_ages" in expected:
        ages = sorted(child.get("age") for child in profile.get("children", []))
        if ages != sorted(expected["children_ages"]):
            errors["children_ages"] = f"children: tuổi {ages} ≠ {sorted(expected['children_ages'])}"
    includes = set(profile.get("budget_includes", []))
    missing = [i for i in expected.get("budget_includes_has", []) if i not in includes]
    if missing:
        errors["budget_includes_has"] = f"budget_includes {sorted(includes)} thiếu {missing}"
    extra = [i for i in expected.get("budget_includes_not", []) if i in includes]
    if extra:
        errors["budget_includes_not"] = f"budget_includes {sorted(includes)} không được có {extra}"
    interests = fold(" ".join(profile.get("interests", [])))
    if expected.get("interests_any") and not any(fold(k) in interests for k in expected["interests_any"]):
        errors["interests_any"] = f"interests {profile.get('interests', [])} thiếu một trong {expected['interests_any']}"
    return errors


def score(case, conn, run_id) -> dict:
    with read_only(conn):
        run = conn.execute("SELECT status FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        result = last_event(conn, run_id, "intake_result")
        compressed = last_event(conn, run_id, "context_compressed")
        llm_calls = conn.execute("SELECT COUNT(*) FROM trace_events WHERE run_id = ? AND kind = 'llm_call'",
                                 (run_id,)).fetchone()[0]  # fmt: skip
    metrics = {"turns": len(case["turns"]), "llm_calls": llm_calls}
    if compressed:
        metrics |= {k: compressed.get(k) for k in ("tokens_before", "tokens_after", "messages_before", "messages_after",
                                                    "summarized", "budget_tokens")}  # fmt: skip
        metrics["compression_ratio"] = round(compressed["tokens_after"] / compressed["tokens_before"], 4)
    metrics["compressed"] = bool(compressed and compressed.get("summarized") and
                                 compressed["tokens_after"] < compressed["tokens_before"])  # fmt: skip
    if not run or run[0] != "succeeded" or result is None:
        return {"passed": False, "reasons": [f"run không thành công ({run[0] if run else 'không có run'})"],
                "metrics": metrics | {"fields_ok": 0, "fields_total": len(case["expected"])}}  # fmt: skip
    reasons = [] if metrics["compressed"] else ["không có lần nén nào (trace context_compressed)"]
    errors = field_errors(case["expected"], result["profile"], result["route"])
    reasons += [f"ràng buộc cuối sai: {e}" for e in errors.values()]
    metrics |= {"fields_total": len(case["expected"]), "fields_ok": len(case["expected"]) - len(errors),
                "fields_wrong": sorted(errors)}  # fmt: skip
    return {"passed": not reasons, "reasons": reasons, "metrics": metrics}
