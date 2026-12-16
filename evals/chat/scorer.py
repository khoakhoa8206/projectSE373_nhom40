"""50 câu tự hỏi cho chatbot (python -m evals.run --uc chat): ngày đã qua, nhắn rời từng mẩu, lạc đề, hỏi về Huế, xã giao, tiếng Anh.
Chạy node intake của graph với LLM thật, dừng trước bước lập lịch. Câu trả lời từ kho tri thức thay bằng nhãn [KB] vì UC-03
đã có bộ 44 câu riêng. Mỗi phần tử của `turns` là 1 lượt; phần tử là danh sách = nhiều tin nhắn liền nhau trước khi agent trả lời.
`expect`: route/chat là danh sách giá trị chấp nhận; fields so đúng bằng; asks = đúng các trường phải hỏi; question = có tra kho không."""

import json
import time
from unittest.mock import patch

from agent.db import repo
from agent.src.graph import app
from agent.src.graph.loop import make_client, ms


def run_case(case) -> str:
    trip = repo.create_trip("u-ha")
    run = repo.create_run("UC-01", trip, "u-ha", case["case_id"])
    usage, started, status = {"in": 0, "out": 0, "cost": 0.0}, time.perf_counter(), "succeeded"
    state = {"trip_id": trip, "user_id": "u-ha", "run_id": run}
    try:
        with patch.object(app, "answer_question", lambda run_id, question, *_: f"[KB] {question}"):
            for turn in case["turns"]:
                for text in [turn] if isinstance(turn, str) else turn:
                    repo.add_message(trip, "u-ha", "user", text, run_id=run)
                out = app.intake_node(state, make_client(), usage)["intake"]
                reply = repo.query("SELECT content FROM messages WHERE trip_id = ? AND role = 'assistant'"
                                   " ORDER BY rowid DESC LIMIT 1", (trip,))[0]["content"]  # fmt: skip
                repo.log_event(run, "intake", "guardrail", name="chat_turn", result=out | {"reply": reply})
    except Exception as error:  # noqa: BLE001 — giữ lỗi thật của case trong trace
        repo.log_event(run, "intake", "error", error=f"{type(error).__name__}: {error}")
        status = "failed"
    repo.finish_run(run, status, usage["in"], usage["out"], usage["cost"], ms(started))
    return run


def score(case, conn, run_id) -> dict:
    def events(name):
        rows = conn.execute("SELECT result FROM trace_events WHERE run_id = ? AND name = ? ORDER BY seq", (run_id, name))
        return [json.loads(row[0]) for row in rows]

    turns, intakes, expect, reasons = events("chat_turn"), events("intake_result"), case["expect"], []
    if len(turns) != len(case["turns"]):
        return {"passed": False, "reasons": [f"chỉ chạy được {len(turns)}/{len(case['turns'])} lượt"]}
    last, intake = turns[-1], intakes[-1]
    for key, got in (("route", last["route"]), ("chat", intake["chat"])):
        if key in expect and got not in expect[key]:
            reasons.append(f"{key}: {got!r} không thuộc {expect[key]}")
    for field, want in expect.get("fields", {}).items():
        if intake["profile"].get(field) != want:
            reasons.append(f"{field}: {intake['profile'].get(field)!r} ≠ {want!r}")
    if "question" in expect and bool(intake["question"]) != expect["question"]:
        reasons.append(f"question: {intake['question']!r}")
    if "asks" in expect and {q["field"] for q in last["questions"]} != set(expect["asks"]):
        reasons.append(f"hỏi {[q['field'] for q in last['questions']]} ≠ {expect['asks']}")
    reasons += [f"câu trả lời thiếu {text!r}" for text in expect.get("reply_has", []) if text not in last["reply"]]
    reasons += [f"câu trả lời lộ {text!r}" for text in expect.get("reply_not", []) if text in last["reply"]]
    return {"passed": not reasons, "reasons": reasons}
