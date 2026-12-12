"""W11-P2-2 · CI chặn dữ liệu thiếu nguồn (không gọi mạng).

- Mọi bản ghi trong poi.csv, restricted_zones.geojson, sources_licenses.csv có source_url, license, verified_at.
- Trường bổ sung tay (giá, is_outdoor, walking_level, avg_visit_minutes, min_age) có giá trị thì phải có dòng
  nguồn riêng `<poi_id>#<trường>` trong sources_licenses.csv.
- Mọi poi/zone có dòng nguồn cấp bản ghi; không có dòng nguồn mồ côi (trỏ tới POI/zone không tồn tại).
"""

import csv
import json
import re
from datetime import date
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
HUE = DATA / "destinations" / "hue"
META = ("source_url", "license", "verified_at")
FIELD_LEVEL = ("ticket_price_vnd", "is_outdoor", "walking_level", "avg_visit_minutes", "min_age")


def _csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


POIS = _csv(HUE / "poi.csv")
SOURCES = _csv(DATA / "sources_licenses.csv")
ZONES = [
    f["properties"] for f in json.loads((HUE / "restricted_zones.geojson").read_text(encoding="utf-8"))["features"]
]
SOURCE_IDS = {s["record_id"] for s in SOURCES}


def _check_meta(record, label):
    for field in META:
        value = (record.get(field) or "").strip()
        assert value, f"{label} thiếu {field}"
    assert re.match(r"^https?://", record["source_url"].strip()), f"{label}: source_url không phải URL"
    date.fromisoformat(record["verified_at"].strip())  # sai định dạng ngày → ValueError
    assert date.fromisoformat(record["verified_at"].strip()) <= date(2026, 12, 31), f"{label}: verified_at ở tương lai"


@pytest.mark.parametrize("poi", POIS, ids=lambda p: p["poi_id"])
def test_poi_has_source(poi):
    _check_meta(poi, poi["poi_id"])
    assert poi["poi_id"] in SOURCE_IDS, f"{poi['poi_id']} chưa có dòng nguồn cấp bản ghi trong sources_licenses.csv"


@pytest.mark.parametrize("zone", ZONES, ids=lambda z: z["zone_id"])
def test_zone_has_source(zone):
    _check_meta(zone, zone["zone_id"])
    assert zone["zone_id"] in SOURCE_IDS


@pytest.mark.parametrize("src", SOURCES, ids=lambda s: s["record_id"])
def test_source_rows_complete(src):
    _check_meta(src, src["record_id"])


def test_manual_fields_have_field_level_source():
    missing = [
        f"{p['poi_id']}#{field}"
        for p in POIS
        for field in FIELD_LEVEL
        if (p.get(field) or "").strip() and f"{p['poi_id']}#{field}" not in SOURCE_IDS
    ]
    assert not missing, f"Có giá trị nhưng thiếu nguồn riêng: {missing}"


def test_no_orphan_source_rows():
    known = {p["poi_id"] for p in POIS} | {z["zone_id"] for z in ZONES}
    orphans = [s["record_id"] for s in SOURCES if s["record_id"].split("#")[0] not in known]
    assert not orphans, f"Dòng nguồn trỏ tới bản ghi không tồn tại: {orphans}"


def test_field_source_matches_a_real_column():
    cols = set(POIS[0])
    bad = [s["record_id"] for s in SOURCES if "#" in s["record_id"] and s["record_id"].split("#", 1)[1] not in cols]
    assert not bad, f"Tên trường sai: {bad}"


def test_free_entry_is_explicit_not_guessed():
    """0đ chỉ hợp lệ khi có nguồn (không coi NULL = miễn phí và ngược lại)."""
    for p in POIS:
        if p["ticket_price_vnd"].strip() == "0":
            assert f"{p['poi_id']}#ticket_price_vnd" in SOURCE_IDS


def test_no_search_engine_or_review_site_sources():
    """Google Maps/Search và Foody không phải nguồn trích dẫn được (điều khoản, số ước lượng): trường đó phải để trống."""
    bad = [s["record_id"] for s in SOURCES if re.search(r"//(www\.)?(google\.|foody\.vn)", s["source_url"])]
    assert not bad
    assert not [p["poi_id"] for p in POIS if "price_est" in p["tags"]]
