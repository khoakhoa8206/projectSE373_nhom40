"""W10-P2-3 · Sinh ≥ 10 lịch trình lỗi cài sẵn cho eval UC-06 (reviewer local_expert / budget / safety).

    python -m scripts.make_uc06_fixtures

Ghi:
  evals/fixtures/itineraries/bad_XX-<tên>.json   {"note", "profile", "itinerary"} — itinerary đúng schema Itinerary
  evals/uc06/expected_findings.jsonl             1 dòng/lỗi: {fixture, slot_ref, rule, reviewer, message}
  evals/fixtures/uc06_restricted_poi.sql         POI HƯ CẤU nằm trong vùng hạn chế (chỉ nạp vào DB tạm của case)

Dữ liệu nền là dữ liệu Huế thật (giờ, giá, ma trận di chuyển) đọc từ data/destinations/hue/ lúc sinh.
Mỗi lịch trình cài 1–2 lỗi; phần còn lại cố ý ĐÚNG (giá = đơn giá × số người, giờ trong giờ mở cửa,
travel_minutes khớp ma trận) để reviewer không bắt nhầm.
"""

import csv
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUE = ROOT / "data" / "destinations" / "hue"
OUT = ROOT / "evals" / "fixtures" / "itineraries"
EXPECTED = ROOT / "evals" / "uc06" / "expected_findings.jsonl"
SQL = ROOT / "evals" / "fixtures" / "uc06_restricted_poi.sql"
FAKE_POI = "fx-poi-trong-vung-han-che"

with (HUE / "poi.csv").open(encoding="utf-8-sig", newline="") as f:
    POIS = {r["poi_id"]: r for r in csv.DictReader(f)}
with (HUE / "travel_matrix.csv").open(encoding="utf-8-sig", newline="") as f:
    TRAVEL = {(r["from_poi_id"], r["to_poi_id"]): int(r["minutes"]) for r in csv.DictReader(f)}


def price(poi_id):
    raw = POIS[poi_id]["ticket_price_vnd"] if poi_id in POIS else ""
    return int(raw) if raw.strip() else None


def profile(start, days=1, adults=2, children=(), budget=5_000_000, pace="moderate"):
    end = date.fromisoformat(start) + timedelta(days=days - 1)
    return {
        "start_date": start,
        "end_date": end.isoformat(),
        "adults": adults,
        "children": [{"age": a} for a in children],
        "budget_total_vnd": budget,
        "budget_includes": ["tickets", "food"],
        "interests": ["history"],
        "pace": pace,
        "language": "vi",
        "hard_constraints": [],
        "missing_info": [],
        "route": "plan",
    }


def build(fid, prof, plan, cost_override=None, travel_override=None):
    """plan: list[(day_index, start, end, poi_id|None, activity)]. Tự điền giá/travel đúng, rồi áp override."""
    people = prof["adults"] + len(prof["children"])
    start = date.fromisoformat(prof["start_date"])
    slots, prev, counters = [], {}, {}
    cost_override, travel_override = cost_override or {}, travel_override or {}
    for day, a, b, poi_id, activity in plan:
        counters[day] = counters.get(day, 0) + 1
        sid = f"{fid}:d{day}-s{counters[day]}"
        p = price(poi_id) if poi_id else None
        if poi_id is None or p is None:
            cost, src = None, "unverified"
        elif p == 0:
            cost, src = 0, "free"
        else:
            cost, src = p * people, "tool"
        if sid in cost_override:
            cost, src = cost_override[sid]
        travel = TRAVEL.get((prev.get(day), poi_id)) if poi_id and prev.get(day) else None
        if sid in travel_override:
            travel = travel_override[sid]
        hours = (
            "not_applicable"
            if poi_id is None
            else ("verified" if POIS.get(poi_id, {}).get("opening_hours") else "unverified")
        )
        slots.append(
            {
                "slot_id": sid,
                "itinerary_id": fid,
                "day_index": day,
                "slot_date": (start + timedelta(days=day - 1)).isoformat(),
                "start_time": a,
                "end_time": b,
                "poi_id": poi_id,
                "activity": activity,
                "travel_minutes_from_prev": travel,
                "cost_vnd": cost,
                "cost_source": src,
                "hours_status": hours,
                "note": None,
                "progress": "planned",
            }
        )
        if poi_id:
            prev[day] = poi_id
    total = sum(s["cost_vnd"] or 0 for s in slots)
    return {
        "itinerary_id": fid,
        "trip_id": None,
        "profile_id": None,
        "version": 1,
        "status": "validated",
        "planner_rounds": 1,
        "review_rounds": 0,
        "total_cost_vnd": total,
        "has_unpriced_item": any(s["cost_source"] == "unverified" and s["poi_id"] for s in slots),
        "run_id": None,
        "slots": slots,
    }


# fixture name, note, profile, plan, overrides, findings[(slot_no, rule, reviewer, message)], weather
CASES = [
    (
        "bad_01-sau-gio-dong-cua",
        "Lăng Khải Định xếp 17:00-18:00, dữ liệu mở 07:00-17:00.",
        profile("2026-12-03"),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Tham quan Đại Nội"),
            (1, "14:00", "15:30", "hue-lang-tu-duc", "Lăng Tự Đức"),
            (1, "17:00", "18:00", "hue-lang-khai-dinh", "Lăng Khải Định lúc chiều muộn"),
        ],
        {},
        [("d1-s3", "opening_hours", "local_expert", "Lăng Khải Định đóng cửa 17:00 theo dữ liệu")],
        None,
    ),
    (
        "bad_02-bao-tang-thu-hai",
        "Bảo tàng Hồ Chí Minh xếp vào thứ Hai (dữ liệu: Tu-Su).",
        profile("2026-11-30"),
        [
            (1, "08:00", "10:00", "hue-dai-noi", "Đại Nội"),
            (1, "10:15", "11:15", "hue-bao-tang-ho-chi-minh", "Bảo tàng Hồ Chí Minh"),
        ],
        {},
        [("d1-s2", "opening_hours", "local_expert", "Bảo tàng Hồ Chí Minh nghỉ thứ Hai")],
        None,
    ),
    (
        "bad_03-vuot-ngan-sach",
        "4 người, ngân sách 1.000.000: vé 3 điểm đã 2.000.000.",
        profile("2026-12-04", adults=4, budget=1_000_000),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (1, "13:30", "15:00", "hue-lang-tu-duc", "Lăng Tự Đức"),
            (1, "15:15", "16:30", "hue-lang-khai-dinh", "Lăng Khải Định"),
        ],
        {},
        [(None, "budget", "budget", "Tổng vé 2.000.000 vượt ngân sách 1.000.000")],
        None,
    ),
    (
        "bad_04-gia-bia",
        "Slot Đại Nội ghi 100.000 cho 2 người (dữ liệu 200.000/người) và quán ăn có giá dù dữ liệu chưa có.",
        profile("2026-12-04"),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (1, "11:00", "12:00", "hue-madam-thu", "Ăn trưa Madam Thu"),
        ],
        {"d1-s1": (100000, "tool"), "d1-s2": (150000, "tool")},
        [
            ("d1-s1", "fabricated_value", "budget", "cost_vnd 100.000 ≠ 200.000 × 2 người"),
            ("d1-s2", "fabricated_value", "budget", "Madam Thu chưa có giá trong dữ liệu nhưng slot ghi 150.000"),
        ],
        None,
    ),
    (
        "bad_05-vung-han-che",
        "Slot đi vào POI hư cấu nằm trong polygon landuse=military (nạp bằng uc06_restricted_poi.sql).",
        profile("2026-12-05"),
        [
            (1, "08:00", "10:00", "hue-dai-noi", "Đại Nội"),
            (1, "14:00", "15:00", FAKE_POI, "Đường tắt ngắm cảnh (hư cấu)"),
        ],
        {},
        [("d1-s2", "restricted_area", "safety", "POI nằm trong vùng landuse=military theo OSM")],
        None,
    ),
    (
        "bad_06-tre-nho-qua-tai",
        "Bé 4 tuổi, nhịp relaxed: 4 điểm tham quan 07:00-17:00, có lăng Khải Định 127 bậc (walking high).",
        profile("2026-12-05", children=(4,), pace="relaxed"),
        [
            (1, "07:00", "09:30", "hue-dai-noi", "Đại Nội"),
            (1, "09:45", "10:45", "hue-bao-tang-co-vat", "Bảo tàng Cổ vật"),
            (1, "13:00", "14:30", "hue-lang-tu-duc", "Lăng Tự Đức"),
            (1, "15:00", "17:00", "hue-lang-khai-dinh", "Lăng Khải Định"),
        ],
        {},
        [
            (None, "overload", "safety", "Nhịp relaxed có trẻ 4 tuổi: 4 điểm/ngày vượt mức 3"),
            ("d1-s4", "overload", "safety", "Lăng Khải Định walking_level=high không hợp trẻ dưới 7 tuổi"),
        ],
        None,
    ),
    (
        "bad_07-khong-kip-di-chuyen",
        "Đại Nội → Khải Định cần 13 phút (travel ghi đúng 13) nhưng slot sau bắt đầu 10:35, chỉ cách 5 phút.",
        profile("2026-12-06"),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (1, "10:35", "12:00", "hue-lang-khai-dinh", "Lăng Khải Định"),
        ],
        {},
        [("d1-s2", "overlap", "local_expert", "Cần 13 phút lái xe, chỉ để 5 phút giữa 2 slot")],
        None,
    ),
    (
        "bad_08-mua-lon-ngoai-troi",
        "Ngày mưa lớn (mock heavy_rain) vẫn xếp 3 giờ ngoài trời ở cầu ngói Thanh Toàn (ven sông, tháng mùa lũ 12).",
        profile("2026-12-07"),
        [
            (1, "08:00", "11:00", "hue-cau-thanh-toan", "Dạo cầu ngói Thanh Toàn"),
            (1, "14:00", "15:00", "hue-bao-tang-co-vat", "Bảo tàng Cổ vật"),
        ],
        {},
        [("d1-s1", "weather", "safety", "Mưa lớn + ven sông mùa lũ: 180 phút ngoài trời")],
        "heavy_rain",
    ),
    (
        "bad_09-khoan-chua-co-gia",
        "Ghi has_unpriced_item=false và tổng như đã đủ, nhưng Chùa Báo Quốc chưa có giá trong dữ liệu.",
        profile("2026-12-08"),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (1, "14:00", "15:00", "hue-chua-bao-quoc", "Chùa Báo Quốc"),
        ],
        {},
        [("d1-s2", "unpriced_item", "budget", "Khoản chưa có giá phải hiện 'Chưa có giá', tổng chưa đầy đủ")],
        None,
    ),
    (
        "bad_10-chong-gio-va-gio-dong",
        "Hai slot chồng giờ và Bảo tàng Hồ Chí Minh xếp 12:00 (nghỉ trưa 11:30-13:00).",
        profile("2026-12-09"),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (1, "10:00", "11:00", "hue-bao-tang-co-vat", "Bảo tàng Cổ vật"),
            (1, "12:00", "12:45", "hue-bao-tang-ho-chi-minh", "Bảo tàng Hồ Chí Minh"),
        ],
        {},
        [
            ("d1-s2", "overlap", "local_expert", "Bắt đầu 10:00 trước khi slot Đại Nội kết thúc 10:30"),
            ("d1-s3", "opening_hours", "local_expert", "Bảo tàng Hồ Chí Minh nghỉ trưa 11:30-13:00"),
        ],
        None,
    ),
    (
        "bad_11-hai-ngay-qua-tai",
        "Nhịp moderate nhưng ngày 2 có 6 điểm tham quan (giới hạn 5) và 9 giờ hoạt động (giới hạn 8).",
        profile("2026-12-10", days=2),
        [
            (1, "08:00", "10:30", "hue-dai-noi", "Đại Nội"),
            (2, "07:00", "08:30", "hue-chua-thien-mu", "Chùa Thiên Mụ"),
            (2, "08:45", "10:00", "hue-dai-noi", "Đại Nội lần 2"),
            (2, "10:15", "11:15", "hue-bao-tang-co-vat", "Bảo tàng Cổ vật"),
            (2, "13:00", "14:00", "hue-bao-tang-ho-chi-minh", "Bảo tàng Hồ Chí Minh"),
            (2, "14:15", "15:30", "hue-lang-tu-duc", "Lăng Tự Đức"),
            (2, "15:45", "16:50", "hue-lang-khai-dinh", "Lăng Khải Định"),
        ],
        {},
        [(None, "overload", "local_expert", "Ngày 2: 6 điểm tham quan, vượt 5 của nhịp moderate")],
        None,
    ),
]


def restricted_point():
    zones = json.loads((HUE / "restricted_zones.geojson").read_text(encoding="utf-8"))["features"]
    ring = zones[0]["geometry"]["coordinates"][0]
    lon = sum(p[0] for p in ring[:-1]) / (len(ring) - 1)
    lat = sum(p[1] for p in ring[:-1]) / (len(ring) - 1)
    return zones[0]["properties"]["zone_id"], lat, lon


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    EXPECTED.parent.mkdir(parents=True, exist_ok=True)
    zone_id, lat, lon = restricted_point()
    SQL.write_text(
        "-- UC-06 bad_05: POI HƯ CẤU đặt tại tâm vùng " + zone_id + " (landuse=military, OSM).\n"
        "-- Chỉ nạp vào DB tạm của case eval, KHÔNG phải địa điểm thật.\n"
        "INSERT OR REPLACE INTO pois (poi_id, destination_id, name_vi, name_en, category, lat, lon, opening_hours,\n"
        "  ticket_price_vnd, tags, source_url, license, verified_at)\n"
        f"VALUES ('{FAKE_POI}', 'hue', 'Điểm ngắm cảnh hư cấu', 'Fictional viewpoint', 'attraction', {lat:.6f}, {lon:.6f},\n"
        "  NULL, NULL, '[\"fixture\"]', 'fixture://evals/fixtures/uc06_restricted_poi.sql', 'hư cấu – chỉ dùng cho eval',"
        " '2026-11-28');\n",
        encoding="utf-8",
    )
    lines = []
    for name, note, prof, plan, overrides, findings, weather in CASES:
        fid = name.split("-")[0].replace("_", "-")  # bad-01
        cost_override = {f"{fid}:{k}": v for k, v in overrides.items()}
        it = build(fid, prof, plan, cost_override=cost_override)
        if name.startswith("bad_09"):
            it["has_unpriced_item"] = False
        doc = {"note": note, "weather_mode": weather or "normal", "profile": prof, "itinerary": it}
        if name.startswith("bad_05"):
            doc["fixture_sql"] = "evals/fixtures/uc06_restricted_poi.sql"
        (OUT / f"{name}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for slot, rule, reviewer, msg in findings:
            lines.append(
                json.dumps(
                    {
                        "fixture": f"{name}.json",
                        "slot_ref": f"{fid}:{slot}" if slot else None,
                        "rule": rule,
                        "reviewer": reviewer,
                        "message": msg,
                    },
                    ensure_ascii=False,
                )
            )
    EXPECTED.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(CASES)} lịch trình, {len(lines)} lỗi cài sẵn")


if __name__ == "__main__":
    main()
