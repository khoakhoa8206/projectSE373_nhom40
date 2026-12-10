"""prefetch_facts: harness lấy trước giờ mở cửa và vùng hạn chế cho mọi ứng viên × ngày (không gọi mạng/LLM)."""

from agent.db import repo
from agent.src.nodes.plan import prefetch_facts


def test_prefetch_hours_and_restricted(db):
    run_id = repo.create_run("UC-02", None, "u-ha")
    hours = {"a": {"2026-12-20": [[480, 1020]], "2026-12-21": []}, "b": {}}

    def get_opening_hours(poi_id, date):
        if poi_id == "bad":
            raise ValueError("POI không tồn tại")
        return {"open_intervals": hours[poi_id].get(date)}

    def check_restricted_area(poi_id, date):
        return {"poi_id": poi_id, "date": date, "status": "ok", "inside": poi_id == "b" and date == "2026-12-21",
                "zones": []}

    tools = {f.__name__: f for f in (get_opening_hours, check_restricted_area)}
    pois = [{"poi_id": "a", "category": "attraction"}, {"poi_id": "b", "category": "food"},
            {"poi_id": "h", "category": "lodging"}, {"poi_id": "bad", "category": "food"}]
    facts = prefetch_facts(pois, ["2026-12-20", "2026-12-21"], tools, run_id)

    assert facts["open_intervals_by_date"]["a"] == {"2026-12-20": [[480, 1020]], "2026-12-21": []}
    assert facts["open_intervals_by_date"]["b"] is None  # chưa xác minh mọi ngày → gộp null
    assert "h" not in facts["open_intervals_by_date"]  # khách sạn không cần giờ mở cửa
    assert [(r["poi_id"], r["date"]) for r in facts["restricted_hits"]] == [("b", "2026-12-21")]
    assert len(facts["prefetch_errors"]) == 2 and facts["prefetch_errors"][0].startswith("bad 2026-12-20")
    assert repo.query("SELECT 1 FROM trace_events WHERE run_id = ? AND name = 'prefetch_facts'", (run_id,))


def test_candidates_prefer_interest_tags_before_20_cut(db, monkeypatch):
    """>20 điểm/loại: điểm khớp sở thích phải vào danh sách dù poi_id đứng cuối bảng chữ cái."""
    from datetime import date

    from agent.schemas import TripProfile
    from agent.src.nodes import plan

    pois = [{"poi_id": f"hue-{i:02d}", "category": "attraction", "tags": []} for i in range(30)]
    pois.append({"poi_id": "hue-zz-nature", "category": "attraction", "tags": ["nature"]})

    def search_poi(destination_id, category=None, tags=None, limit=20, **_):
        rows = [p for p in pois if p["category"] == category and (not tags or set(tags) <= set(p["tags"]))]
        return rows[:limit]

    profile = TripProfile(start_date=date(2026, 12, 20), end_date=date(2026, 12, 20), adults=1, interests=["nature"])
    state = {"profile": profile, "run_id": repo.create_run("UC-02", None, "u-ha")}
    context = plan.prepare_context(state, [search_poi])
    ids = [p["poi_id"] for p in context["candidates"]]
    assert ids[0] == "hue-zz-nature" and len(ids) == 20
