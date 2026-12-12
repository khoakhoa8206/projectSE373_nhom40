"""poi_details.csv (thông tin hiển thị trên web): mỗi dòng có nguồn, không trùng, mọi POI có ảnh, địa chỉ không ghi chung chung."""

import csv
import sys
from pathlib import Path

HUE = Path(__file__).resolve().parents[1] / "data/destinations/hue"
FIELDS = {"intro", "address", "price_note", "rooms", "stars", "website", "notice"}  # = PoiFact.field trong web/src/api.ts


def _csv(name):
    with (HUE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


POIS, DETAILS, IMAGES = _csv("poi.csv"), _csv("poi_details.csv"), _csv("poi_images.csv")


def test_every_row_is_sourced_and_unique():
    ids, keys = {p["poi_id"] for p in POIS}, [(d["poi_id"], d["field"]) for d in DETAILS]
    assert len(keys) == len(set(keys))
    for d in DETAILS:
        assert d["poi_id"] in ids and d["field"] in FIELDS, d
        assert all(v.strip() for v in d.values()) and d["source_url"].startswith(("https://", "http://")), d


def test_every_poi_has_photo_and_addresses_are_real():
    assert {p["poi_id"] for p in POIS} <= {i["poi_id"] for i in IMAGES}
    assert all((HUE.parents[2] / "web/public" / i["file"].lstrip("/")).is_file() for i in IMAGES)
    assert not [d for d in DETAILS if d["field"] == "address" and "chưa có số nhà" in d["value_vi"]]


def test_api_returns_details_and_dish_article(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("KB_INDEX_DIR", str(tmp_path / "index"))
    monkeypatch.setenv("LLM_API_KEY", "")
    from agent.db.init import init_db
    from agent.src.rag.ingest import ingest
    from fullstack import api
    from scripts import load_destination
    from tests.fake_embedder import FakeEmbedder

    init_db()
    monkeypatch.setattr(sys, "argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    ingest(embedder=FakeEmbedder())
    page = api.poi("hue-bun-bo-ba-nga")
    assert {a["doc_id"] for a in page["about"]} == {"hue-bun-bo-hue-vi-01", "hue-bun-bo-hue-en-01"}
    assert {"address", "price_note"} <= {d["field"] for d in page["details"]}
    assert all(p["image"] for p in api.catalog())


def test_reload_drops_closed_places_but_keeps_ones_used_by_trips(tmp_path, monkeypatch):
    """Quán gỡ khỏi bundle phải biến mất khỏi DB cũ; quán mà chuyến đi còn trỏ tới thì giữ lại."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    from agent.db import repo
    from agent.db.init import init_db
    from scripts import load_destination

    init_db()
    monkeypatch.setattr(sys, "argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    with repo.get_conn() as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(pois)")][1:]
        for new in ("hue-dong-cua", "hue-con-dung"):
            conn.execute(f"INSERT INTO pois SELECT ?, {', '.join(cols)} FROM pois WHERE poi_id = 'hue-dai-noi'", (new,))
            conn.execute("INSERT INTO travel_matrix SELECT ?, to_poi_id, mode, minutes, distance_m, provider, computed_at"
                         " FROM travel_matrix WHERE from_poi_id = 'hue-dai-noi'", (new,))
        conn.execute("CREATE TABLE used (poi_id TEXT REFERENCES pois(poi_id))")
        conn.execute("INSERT INTO used VALUES ('hue-con-dung')")
    load_destination.main()
    left = {r["poi_id"] for r in repo.query("SELECT poi_id FROM pois")}
    assert left == {p["poi_id"] for p in POIS} | {"hue-con-dung"}
    assert repo.query("SELECT count(*) n FROM travel_matrix WHERE from_poi_id = 'hue-con-dung'")[0]["n"] == len(POIS)
