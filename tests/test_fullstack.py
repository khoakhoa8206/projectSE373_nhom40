"""Kiểm lớp /api/ui/* trên graph thật của nhóm (planner giả): lập lịch, duyệt, kiểm chứng, tách dữ liệu theo người dùng."""

import sys
import time

import pytest

from agent.db import repo

FORM = {"start_date": "2026-11-25", "end_date": "2026-11-26", "adults": 2, "children": [{"age": 6}], "budget_total_vnd": 8000000,
        "interests": ["history"], "pace": "relaxed", "language": "vi", "mobility_notes": None}  # fmt: skip


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ui")
    import agent.src.api.server  # noqa: F401 — load_dotenv của server chạy TRƯỚC khi xoá LLM_API_KEY bên dưới
    patch = pytest.MonkeyPatch()
    patch.setenv("DB_PATH", str(tmp / "t.db"))
    patch.setenv("TRACE_DIR", str(tmp / "traces"))
    patch.setenv("LLM_API_KEY", "")  # rỗng chứ không xoá: load_dotenv() không ghi đè biến đã có, máy có .env vẫn chạy planner giả
    patch.setenv("WEATHER_BASE_URL", "http://127.0.0.1:9")  # không có mock: tool phải báo không có dự báo, không giả định
    from agent.db.init import init_db
    from scripts import load_destination

    init_db()
    patch.setattr(sys, "argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    from fastapi.testclient import TestClient

    from fullstack.api import app

    yield TestClient(app)
    patch.undo()


def login(client, user):
    assert client.post("/api/session", json={"user_id": user}).status_code == 200


def wait(run_id):
    for _ in range(300):
        status = repo.query("SELECT status FROM runs WHERE run_id = ?", (run_id,))[0]["status"]
        if status != "running":
            return status
        time.sleep(0.2)
    raise AssertionError("run chưa xong")


def test_form_goes_through_real_graph_and_is_private(client):
    login(client, "u-ha")
    assert client.post("/api/ui/start-form", json=FORM | {"start_date": None}).status_code == 400
    assert client.post("/api/ui/start-form", json=FORM | {"adults": 6}).status_code == 400  # 6 người lớn + 1 trẻ
    started = client.post("/api/ui/start-form", json=FORM).json()
    trip, run = started["trip_id"], started["run_id"]
    assert wait(run) == "interrupted"

    detail = client.get(f"/api/ui/trips/{trip}").json()
    assert detail["pending"]["kind"] == "itinerary_approval" and detail["itinerary"]["slots"] and detail["claims"]
    assert all(c["status"] != "contradicted" or c["corrected_text"] for c in detail["claims"])
    assert len(client.get(f"/api/ui/trips/{trip}").json()["claims"]) == len(detail["claims"])  # không kiểm lại lần hai

    resumed = client.post(f"/api/trips/{trip}/resume?background=true",
                          json={"approval_id": detail["pending"]["approval_id"], "decision": "approved", "response": None}).json()  # fmt: skip
    assert wait(resumed["run_id"]) == "interrupted"
    assert client.get(f"/api/ui/trips/{trip}").json()["pending"]["kind"] == "memory_save"
    assert any(t["trip_id"] == trip and t["waiting"] for t in client.get("/api/ui/trips").json())

    login(client, "u-emma")
    assert client.get(f"/api/ui/trips/{trip}").status_code == 404
    assert client.delete(f"/api/ui/trips/{trip}").status_code == 404
    login(client, "u-ha")
    assert client.delete(f"/api/ui/trips/{trip}").status_code == 200
    assert not repo.query("SELECT 1 FROM trips WHERE trip_id = ?", (trip,))


def test_chats_list_reopen_and_delete(client):
    """Nhiều hội thoại song song: chưa có hồ sơ vẫn thấy trong danh sách, xoá được, đang chạy thì chặn xoá."""
    login(client, "u-ha")
    old, new = repo.create_trip("u-ha"), repo.create_trip("u-ha")
    repo.create_trip("u-ha")  # chưa nhắn gì: không phải hội thoại
    for trip, text in ((old, "Đi Huế mùa nào đẹp?"), (old, "Còn tháng 3?"), (new, "Bún bò Huế có gì đặc biệt?")):
        repo.add_message(trip, "u-ha", "user", text)
    run = repo.create_run("UC-01", old, "u-ha")
    chats = {c["trip_id"]: c for c in client.get("/api/ui/chats").json()}
    assert set(chats) == {old, new}
    assert chats[old]["title"] == "Đi Huế mùa nào đẹp?" and chats[old]["run_id"] == run
    assert chats[new]["run_id"] is None and not chats[new]["has_itinerary"]

    assert client.delete(f"/api/ui/trips/{old}").status_code == 409
    repo.finish_run(run, "succeeded", 0, 0, 0, 0)
    login(client, "u-emma")
    assert client.get("/api/ui/chats").json() == [] and client.delete(f"/api/ui/trips/{old}").status_code == 404
    login(client, "u-ha")
    assert client.delete(f"/api/ui/trips/{old}").status_code == 200
    assert [c["trip_id"] for c in client.get("/api/ui/chats").json()] == [new]
    assert not repo.query("SELECT 1 FROM messages WHERE trip_id = ?", (old,))


def test_text_entry_never_guesses(client):
    login(client, "u-minh")
    missing = client.post("/api/ui/start-text", json={"text": "Cuối tháng 11 đi Huế"})
    assert missing.status_code == 422 and "khởi hành" in missing.json()["detail"]
    assert "Huế" in client.post("/api/ui/start-text", json={"text": "đi Bangkok 3 ngày, 2 người lớn, 5 triệu"}).json()["detail"]


def test_verify_corrects_wrong_price(client):
    login(client, "u-minh")
    out = client.post("/api/ui/verify", json={"text": "Đại Nội Huế giá vé 300.000đ."}).json()
    assert "200.000" in out["text"] and "300.000" not in out["text"]
    assert [c["reason"] for c in out["claims"]] == ["mismatch"]  # UI nói rõ vì sao

    lines = client.post("/api/ui/verify", json={"text": "Lăng Tự Đức giá vé 150.000đ. Lăng Khải Định giá vé 150.000đ. Huế rất đẹp."}).json()["lines"]
    assert [len(x["claims"]) for x in lines] == [1, 1, 0]  # cùng con số vẫn nằm đúng câu của nó


def test_verify_records_llm_usage_and_closes_failed_run(client, monkeypatch):
    """Token LLM tách claim vào runs (dashboard); verifier lỗi thì lượt chạy đóng 'failed', không kẹt 'running'."""
    import fullstack.api as ui

    def fake(text, run_id, target_id, *, ctx, extractor):
        ctx["usage"].update({"in": 900, "out": 60, "cost": 0.0001})
        return {"text": text, "claims": [], "blocked": False}

    login(client, "u-minh")
    monkeypatch.setattr(ui, "verify_and_fix", fake)
    run = client.post("/api/ui/verify", json={"text": "Huế đẹp."}).json()["run_id"]
    row = repo.query("SELECT status, tokens_in, tokens_out, cost_usd FROM runs WHERE run_id = ?", (run,))[0]
    assert dict(row) == {"status": "succeeded", "tokens_in": 900, "tokens_out": 60, "cost_usd": 0.0001}

    monkeypatch.setattr(ui, "verify_and_fix", lambda *a, **k: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        client.post("/api/ui/verify", json={"text": "Huế đẹp."})
    last = repo.query("SELECT status FROM runs WHERE uc = 'UC-11' ORDER BY rowid DESC LIMIT 1")[0]
    assert last["status"] == "failed"


def test_by_line_keeps_claims_when_text_was_replaced():
    from fullstack.api import by_line

    claim = {"claim_text": "9h", "corrected_text": "08:30"}
    assert by_line("Thông tin đã bị chặn.", [claim])[0]["claims"] == [claim]


def test_route_uses_osrm_geometry_and_falls_back_when_offline(client, monkeypatch):
    import httpx

    from fullstack import api as ui

    login(client, "u-ha")
    ui._osrm_route.cache_clear()
    sent = []

    def fake_get(url, **kw):
        sent.append(url)
        geometry = {"coordinates": [[107.5446, 16.4535], [107.56, 16.46], [107.5778, 16.4695]]}
        return httpx.Response(200, json={"routes": [{"geometry": geometry, "distance": 4321.4, "duration": 600}]},
                              request=httpx.Request("GET", url))  # fmt: skip

    monkeypatch.setattr(ui.httpx, "get", fake_get)
    r = client.get("/api/ui/route", params={"pois": "hue-chua-thien-mu,hue-dai-noi"}).json()
    assert r["source"] == "osrm" and r["coordinates"][1] == [16.46, 107.56] and r["duration_min"] == 10
    assert sent[0].startswith(ui.OSRM_URLS[0]) and "107.54461,16.45355;" in sent[0]  # chỉ toạ độ POI, lon trước lat

    def first_down(url, **kw):  # máy chủ chính chết → dùng máy chủ dự phòng
        if url.startswith(ui.OSRM_URLS[0]):
            raise httpx.ConnectTimeout("timed out")
        return fake_get(url, **kw)

    monkeypatch.setattr(ui.httpx, "get", first_down)
    r = client.get("/api/ui/route", params={"pois": "hue-dai-noi,hue-chua-thien-mu"}).json()
    assert r["source"] == "osrm" and sent[-1].startswith(ui.OSRM_URLS[1])

    def offline(url, **kw):
        raise httpx.ConnectError("mất mạng")

    monkeypatch.setattr(ui.httpx, "get", offline)
    assert client.get("/api/ui/route", params={"pois": "hue-dai-noi,hue-lang-tu-duc"}).json() == {"coordinates": None, "source": None}
    assert client.get("/api/ui/route", params={"pois": "hue-dai-noi"}).status_code == 422
    assert client.get("/api/ui/route", params={"pois": "hue-dai-noi,khong-co"}).status_code == 404


def test_demo_planner_follows_edit_note(client):
    """Không có key: nút "Sửa" vẫn có tác dụng trong demo (bỏ / thêm điểm, ăn chay theo ghi chú)."""
    from fullstack.demo_llm import _slots

    profile = {"hard_constraints": [], "start_date": "2026-12-05", "end_date": "2026-12-06", "language": "vi",
               "pace": "moderate"}  # fmt: skip
    before = [s["poi_id"] for s in _slots(profile)]
    after = _slots(profile, "Bỏ Lăng Tự Đức, thêm Chùa Diệu Đế ngày 2, tôi ăn chay")
    ids = [s["poi_id"] for s in after]
    assert "hue-lang-tu-duc" in before and "hue-lang-tu-duc" not in ids
    assert any(s["poi_id"] == "hue-chua-dieu-de" and s["day_index"] == 2 for s in after)
    assert "hue-com-hen-hoa-dong" in before and "hue-com-hen-hoa-dong" not in ids  # bữa ăn đổi sang quán chay
