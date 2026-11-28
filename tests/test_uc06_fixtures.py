"""W10-P2-3 · ≥ 10 lịch trình lỗi cài sẵn cho UC-06: schema hợp lệ, slot_ref tồn tại, lỗi cài là lỗi thật.

"Lỗi thật" = validator/fabrication checker của P2 (code, không LLM) bắt được đúng rule ở đúng slot trên dữ liệu
Huế thật; và slot KHÔNG có trong đáp án thì không bị báo vi phạm (để chấm precision của reviewer không bị nhiễu).
"""

import json
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import pytest

from agent.db import repo
from agent.db.init import init_db
from agent.schemas import Itinerary, TripProfile
from agent.src.validation.validator import fabrication_with_facts, party_size, validate_with_facts
from scripts import load_destination

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "evals" / "fixtures" / "itineraries"
EXPECTED = [json.loads(line) for line in (ROOT / "evals/uc06/expected_findings.jsonl").read_text("utf-8").splitlines()]
BY_FIXTURE = defaultdict(list)
for row in EXPECTED:
    BY_FIXTURE[row["fixture"]].append(row)
FILES = sorted(p.name for p in FIX.glob("bad_*.json"))
CODE_RULES = {"opening_hours", "budget", "restricted_area", "overload", "overlap", "weather", "fabricated_value"}


def test_at_least_ten_fixtures_each_with_one_or_two_errors():
    assert len(FILES) >= 10
    assert set(BY_FIXTURE) == set(FILES)
    assert all(1 <= len(BY_FIXTURE[f]) <= 2 for f in FILES)
    assert {r["reviewer"] for r in EXPECTED} == {"local_expert", "budget", "safety"}


@pytest.mark.parametrize("name", FILES)
def test_schema_and_slot_refs(name):
    doc = json.loads((FIX / name).read_text(encoding="utf-8"))
    it = Itinerary.model_validate(doc["itinerary"])
    TripProfile.model_validate(doc["profile"])
    ids = {s.slot_id for s in it.slots}
    for row in BY_FIXTURE[name]:
        assert set(row) == {"fixture", "slot_ref", "rule", "reviewer", "message"}
        assert row["slot_ref"] is None or row["slot_ref"] in ids, row


@pytest.fixture(scope="module")
def facts(tmp_path_factory):
    db = tmp_path_factory.mktemp("uc06") / "uc06.db"
    mp = pytest.MonkeyPatch()
    mp.setenv("DB_PATH", str(db))
    init_db()
    mp.setattr("sys.argv", ["load_destination.py", "hue", "--complete"])
    load_destination.main()
    with closing(repo.get_conn()) as conn:
        conn.executescript((ROOT / "evals/fixtures/uc06_restricted_poi.sql").read_text(encoding="utf-8"))
        conn.commit()
    out = repo.destination_facts()
    mp.undo()
    return out


@pytest.mark.parametrize("name", FILES)
def test_seeded_errors_are_real_and_rest_is_clean(name, facts):
    doc = json.loads((FIX / name).read_text(encoding="utf-8"))
    it = Itinerary.model_validate(doc["itinerary"])
    prof = TripProfile.model_validate(doc["profile"])
    weather = {}
    if doc.get("weather_mode") == "heavy_rain":
        weather = {s.slot_date.isoformat(): {"condition": "heavy_rain", "precip_mm": 80} for s in it.slots}
    found = validate_with_facts(it, prof, weather, facts) + fabrication_with_facts(it, facts, party_size(prof))
    got = {(v.rule, v.slot_id) for v in found}
    expected = BY_FIXTURE[name]
    for row in expected:
        if row["rule"] in CODE_RULES:
            hit = (row["rule"], row["slot_ref"]) in got or (
                row["slot_ref"] is None and any(r == row["rule"] for r, _ in got)
            )
            assert hit, f"{name}: lỗi cài {row} không được code bắt; code báo {sorted(got, key=str)}"
        else:  # unpriced_item: dữ liệu chưa có giá nhưng lịch trình khai đã đủ giá
            slot = next(s for s in it.slots if s.slot_id == row["slot_ref"])
            assert facts["pois"][slot.poi_id]["ticket_price_vnd"] is None and not it.has_unpriced_item
    seeded_slots = {r["slot_ref"] for r in expected}
    noise = [(r, s) for r, s in got if s is not None and s not in seeded_slots]
    assert not noise, f"{name}: slot không cài lỗi vẫn bị báo: {noise}"
