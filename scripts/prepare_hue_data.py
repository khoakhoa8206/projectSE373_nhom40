"""Tái tạo dữ liệu tuyển chọn từ snapshot OSM công khai; không tự suy đoán giá/giờ."""

import argparse
import csv
import json
from pathlib import Path

from agent.schemas import POI

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "destinations" / "hue"
VERIFIED = "2026-10-25"
WIKI = "https://en.wikivoyage.org/w/index.php?title=Hue&oldid=5384053"
# Mã tương thích KB P3; phần còn lại là mã ổn định theo địa điểm, không theo thứ tự CSV.
WIKI_POIS = [
    ("hue-chua-thien-mu", "Chùa Thiên Mụ", "Thien Mu Pagoda", 16.45355, 107.54461, "See"),
    ("hue-dai-noi", "Đại Nội Huế", "Imperial City of Hue", 16.46955, 107.57782, "Imperial_Citadel"),
    ("hue-lang-tu-duc", "Lăng Tự Đức", "Tomb of Tu Duc", 16.4332, 107.5653, "Tombs_of_the_Emperors"),
    ("hue-lang-khai-dinh", "Lăng Khải Định", "Tomb of Khai Dinh", 16.39892, 107.59028, "Tombs_of_the_Emperors"),
]
OSM_POIS = [
    ("way", 240266284, "hue-bao-tang-ho-chi-minh", "attraction"),
    ("way", 695810710, "hue-bao-tang-co-vat", "attraction"),
    ("way", 118540998, "hue-diem-phung-thi", "attraction"),
    ("way", 1170979640, "hue-chua-bao-quoc", "attraction"),
    ("way", 771244228, "hue-chua-dieu-de", "attraction"),
    ("way", 683524977, "hue-cau-thanh-toan", "attraction"),
    ("way", 695810698, "hue-vien-co-mat", "attraction"),
    ("way", 1473275556, "hue-lang-huong-thuy-xuan", "attraction"),
    ("node", 5299153429, "hue-bia-quoc-hoc", "attraction"),
    ("way", 531031518, "hue-quoc-tu-giam", "attraction"),
    ("way", 531031566, "hue-dien-thai-hoa", "attraction"),
    ("node", 4693154298, "hue-quan-hanh", "food"),
    ("node", 5243743124, "hue-madam-thu", "food"),
    ("node", 4836391621, "hue-lac-thien", "food"),
    ("node", 5380973122, "hue-lac-thanh", "food"),
    ("node", 7223176485, "hue-com-hen-hoa-dong", "food"),
    ("node", 4634514389, "hue-chay-thanh-lieu", "food"),
    ("node", 6157857785, "hue-san-may", "food"),
    ("node", 7103878786, "hue-loving-hut", "food"),
    ("node", 11914764769, "hue-lien-hoa", "food"),
    ("node", 12412512101, "hue-spice-viet", "food"),
    ("way", 239566031, "hue-saigon-morin", "lodging"),
    ("way", 240131252, "hue-indochine-palace", "lodging"),
    ("way", 240266283, "hue-la-residence", "lodging"),
    ("way", 251616147, "hue-silk-path", "lodging"),
    ("way", 1280445132, "hue-senna", "lodging"),
    # W12-P2-3 (11/12/2026): điểm tham quan mới; tên, tag, giá do scripts/add_attractions_w12.py ghi
    ("relation", 21902122, "hue-bien-thuan-an", "attraction"),
    ("node", 4171968896, "hue-vuon-quoc-gia-bach-ma", "attraction"),
    ("way", 39418535, "hue-pho-di-bo", "attraction"),
    ("way", 1172894102, "hue-nha-tho-dong-chua-cuu-the", "attraction"),
    ("node", 2628520040, "hue-song-huong", "attraction"),
    ("way", 695810694, "hue-kinh-thanh", "attraction"),
    ("way", 486744936, "hue-lang-gia-long", "attraction"),
    ("way", 1174199427, "hue-dan-nam-giao", "attraction"),
    ("way", 218427614, "hue-ky-dai", "attraction"),
    ("node", 14379527273, "hue-cau-truong-tien", "attraction"),
    ("way", 161714451, "hue-cho-dong-ba", "attraction"),
    ("way", 631871502, "hue-chua-tu-dam", "attraction"),
    ("relation", 18005955, "hue-lang-minh-mang", "attraction"),
    ("way", 1172894104, "hue-cung-an-dinh", "attraction"),
    ("way", 264285103, "hue-lang-thieu-tri", "attraction"),
    ("relation", 17953191, "hue-lang-dong-khanh", "attraction"),
    ("node", 12411957519, "hue-lang-duc-duc", "attraction"),
    ("relation", 19381147, "hue-ho-quyen", "attraction"),
    ("way", 1075014568, "hue-dien-hon-chen", "attraction"),
    ("node", 13426351181, "hue-van-thanh", "attraction"),
    ("relation", 1843591, "hue-ho-tinh-tam", "attraction"),
    ("way", 519775822, "hue-chua-tu-hieu", "attraction"),
    ("node", 5614454822, "hue-chua-huyen-khong-son-thuong", "attraction"),
    ("way", 118792054, "hue-nha-tho-phu-cam", "attraction"),
    ("way", 1075018793, "hue-doi-vong-canh", "attraction"),
    ("node", 5285085021, "hue-pha-tam-giang", "attraction"),
    ("node", 9960123517, "hue-lang-co-phuoc-tich", "attraction"),
]
# W12-P4-3: Overpass 10/12/2026 (timestamp_osm_base 2026-12-10T16:02:33Z), verified_at riêng
VERIFIED_W12 = "2026-12-10"
OSM_POIS_W12 = [
    # bún bò Huế, chè
    ("node", 9850587987, "hue-bun-bo-di-gai", "food"),
    ("node", 11127299205, "hue-bun-bo-quan-cam", "food"),
    ("node", 4874131222, "hue-bun-bo-ba-nga", "food"),
    ("node", 4326317004, "hue-bun-bo-kim-dong", "food"),
    ("node", 12624712339, "hue-che-cam", "food"),
    ("node", 12633494663, "hue-che-thanh", "food"),
    ("node", 12620728401, "hue-che-nong-5kmh", "food"),
    # bánh bèo, bánh canh, nem lụi, cơm hến, cà phê, món Huế, chay (tag culture Ancient Hue nhập tay, nguồn #tags)
    ("node", 2628520035, "hue-banh-beo-ba-do", "food"),
    ("node", 12622681012, "hue-banh-beo-o-thao", "food"),
    ("node", 10304457911, "hue-banh-canh-nam-pho-thuy", "food"),
    ("node", 14026565802, "hue-banh-canh-a-tai", "food"),
    ("node", 12622692062, "hue-nem-lui-ku-hue", "food"),
    ("node", 6766081687, "hue-nem-lui-ba-ty", "food"),
    ("node", 12632050596, "hue-huong-com-hen", "food"),
    ("node", 13412747802, "hue-com-hen-han-mac-tu", "food"),
    ("node", 6305298885, "hue-cafe-muoi", "food"),
    ("node", 6403425082, "hue-ca-phe-muoi-dang-thai-than", "food"),
    ("node", 9185956823, "hue-di-nhien-tra-that", "food"),
    ("node", 4388564794, "hue-ancient-hue-royal-cuisine", "food"),
    ("node", 11260371137, "hue-bep-thi", "food"),
    ("node", 6168926335, "hue-quan-chay-tinh", "food"),
    ("node", 7114211887, "hue-my-chay", "food"),
    # chỗ ở tầm trung, hostel/guesthouse, homestay, resort, gần ga Huế
    ("node", 4196392989, "hue-thai-binh-2", "lodging"),
    ("node", 6315935944, "hue-hong-thien-ruby", "lodging"),
    ("node", 4510879990, "hue-tre-xanh", "lodging"),
    ("node", 668713430, "hue-tran-ly", "lodging"),
    ("node", 668605353, "hue-backpackers", "lodging"),
    ("node", 4345407089, "hue-amy-hostel", "lodging"),
    ("node", 5327180521, "hue-ibiza-guest-house", "lodging"),
    ("node", 6260139487, "hue-maily-hostel", "lodging"),
    ("node", 14369985833, "hue-ansora-homestay", "lodging"),
    ("node", 11409097934, "hue-sahi-homestay", "lodging"),
    ("node", 12386160201, "hue-hajime-homestay", "lodging"),
    ("node", 697249882, "hue-pilgrimage-village", "lodging"),
    ("node", 4401172306, "hue-huong-giang", "lodging"),
    ("node", 13296620876, "hue-nha-nghi-hoang", "lodging"),
    ("node", 6348001309, "hue-hoa-cuc-xanh", "lodging"),
]
ZONE_IDS = [1033694882, 1172668060, 1332926251, 1346325479, 1493416350]
# Tên hiển thị (vi, en) khi OSM chỉ có tên Latin không dấu, thiếu name:en hoặc name:vi bất nhất. Chỉ thêm dấu/dịch tên,
# không phải dữ kiện mới; tên gốc vẫn giữ trong osm_snapshot.json. Tên thương hiệu (Madam Thu, Loving Hut...) giữ nguyên.
NAMES = {
    "hue-chua-bao-quoc": ("Chùa Báo Quốc", "Bao Quoc Pagoda"),
    "hue-chua-dieu-de": ("Chùa Diệu Đế", "Dieu De National Pagoda"),
    "hue-vien-co-mat": ("Viện Cơ Mật - Tam Toà", "Co Mat Institute - Tam Toa"),
    "hue-lang-huong-thuy-xuan": ("Làng hương Thủy Xuân", "Thuy Xuan Incense Village"),
    "hue-bia-quoc-hoc": ("Trường Quốc Học Huế", "Quoc Hoc High School"),
    "hue-madam-thu": ("Madam Thu", "Madam Thu"),
    "hue-lac-thien": ("Lạc Thiện", "Lac Thien Restaurant"),
    "hue-lac-thanh": ("Lạc Thanh", "Lac Thanh Restaurant"),
    "hue-com-hen-hoa-dong": ("Cơm hến Hoa Đông", "Hoa Dong Clam Rice"),
    "hue-san-may": ("Sân Mây Huế", "San May Hue"),
    "hue-loving-hut": ("Loving Hut", "Loving Hut"),
    "hue-lien-hoa": ("Quán chay Liên Hoa", "Lien Hoa Vegetarian Restaurant"),
    "hue-spice-viet": ("Spice Viet", "Spice Viet"),
    "hue-saigon-morin": ("Khách sạn Saigon Morin", "Hotel Saigon Morin"),
    "hue-la-residence": ("La Résidence Huế", "La Residence Hue"),
    "hue-silk-path": ("Khách sạn Silk Path Grand Huế", "Silk Path Grand Hue Hotel"),
    "hue-senna": ("Khách sạn Senna Huế", "Senna Hue Hotel"),
    "hue-bun-bo-di-gai": ("Dì Gái Bún Bò Huế", "Di Gai Hue Beef Noodle Soup"),
    "hue-bun-bo-quan-cam": ("Quán Cẩm - Bún Bò Huế", "Cam Hue Beef Noodle Soup"),
    "hue-bun-bo-ba-nga": ("Bún bò bà Nga", "Bun Bo Mrs Nga"),
    "hue-bun-bo-kim-dong": ("Bún bò Huế Kim Đồng", "Kim Dong Hue Beef Noodle Soup"),
    "hue-che-cam": ("Chè Cầm", "Che Cam Sweet Soup"),
    "hue-che-thanh": ("Chè Thanh", "Che Thanh Sweet Soup"),
    "hue-che-nong-5kmh": ("Cà phê Chè nóng 5km/h", "5km/h Hot Sweet Soup & Coffee"),
    "hue-banh-beo-ba-do": ("Bánh Bèo Nậm Lọc Bà Đỏ", "Ba Do Banh Beo Nam Loc"),
    "hue-banh-beo-o-thao": ("Bánh Bèo O Thảo", "O Thao Banh Beo"),
    "hue-banh-canh-nam-pho-thuy": ("Bánh canh Nam Phổ Thúy", "Thuy Nam Pho Noodle Soup"),
    "hue-banh-canh-a-tai": ("Bánh canh cá lóc A Tài", "A Tai Snakehead Fish Noodle Soup"),
    "hue-nem-lui-ku-hue": ("Nem lụi Ku Huế", "Ku Hue Lemongrass Pork Skewers"),
    "hue-nem-lui-ba-ty": ("Nem lụi Ba Ty", "Ba Ty Lemongrass Pork Skewers"),
    "hue-huong-com-hen": ("Hương Cơm Hến", "Huong Clam Rice"),
    "hue-com-hen-han-mac-tu": ("Cơm hến 05 Hàn Mặc Tử", "Clam Rice 05 Han Mac Tu"),
    "hue-cafe-muoi": ("Cafe Muối", "Salted coffee"),
    "hue-ca-phe-muoi-dang-thai-than": ("Cà phê muối", "Salt coffee cafe"),
    "hue-di-nhien-tra-that": ("Di Nhiên Trà Thất", "Di Nhien Tea House"),
    "hue-ancient-hue-royal-cuisine": ("Ancient Hue Royal Gellery Cuisine", "Ancient Hue Royal Gellery Cuisine"),
    "hue-bep-thi": ("Bếp Thị", "Thi's Kitchen"),
    "hue-quan-chay-tinh": ("Quán Chay Tinh", "Tinh Vegetarian Restaurant"),
    "hue-my-chay": ("My Chay", "My Chay vegan sandwich"),
    "hue-thai-binh-2": ("Khách sạn Thai Binh 2", "Thai Binh 2 Hotel"),
    "hue-hong-thien-ruby": ("Khách sạn Hong Thien Ruby", "Hong Thien Ruby Hotel"),
    "hue-tre-xanh": ("Khách sạn Tre Xanh", "Bamboo Green Hotel"),
    "hue-tran-ly": ("Khách sạn Tran Ly", "Tran Ly Hotel"),
    "hue-backpackers": ("Hue Backpackers", "Hue Backpackers"),
    "hue-amy-hostel": ("Amy Hostel Hue", "Amy Hostel Hue"),
    "hue-ibiza-guest-house": ("Ibiza Guest House", "Ibiza Guest House"),
    "hue-maily-hostel": ("MaiLy Hostel", "MaiLy Hostel"),
    "hue-ansora-homestay": ("Ansora Homestay", "Ansora Homestay"),
    "hue-sahi-homestay": ("Sahi Homestay Retreat", "Sahi Homestay Retreat"),
    "hue-hajime-homestay": ("Hajime Homestay Huế", "Hajime Homestay Hue"),
    "hue-pilgrimage-village": ("Pilgrimage Village", "Pilgrimage Village"),
    "hue-huong-giang": ("Huong Giang Hotel Resort & Spa", "Huong Giang Hotel Resort & Spa"),
    "hue-nha-nghi-hoang": ("Nhà Nghỉ Hoàng", "Hoang Guesthouse"),
    "hue-hoa-cuc-xanh": ("Khách sạn mini Hoa Cuc Xanh", "Hoa Cuc Xanh Mini Hotel"),
    "hue-bien-thuan-an": ("Dải bãi biển Thuận An – Phú Thuận", "Thuan An – Phu Thuan beach"),
    "hue-vuon-quoc-gia-bach-ma": ("Vườn quốc gia Bạch Mã", "Bach Ma National Park"),
    "hue-pho-di-bo": ("Phố đi bộ Nguyễn Đình Chiểu", "Nguyen Dinh Chieu Walking Street"),
    "hue-nha-tho-dong-chua-cuu-the": ("Nhà thờ Dòng Chúa Cứu Thế", "Redemptorist Church of Hue"),
    "hue-song-huong": ("Đi thuyền sông Hương (bến Tòa Khâm)", "Perfume River boat trip (Toa Kham pier)"),
    "hue-kinh-thanh": ("Kinh thành Huế (Cửa Đông Ba)", "Hue Citadel (Dong Ba Gate)"),
    "hue-lang-gia-long": ("Lăng Gia Long", "Tomb of Gia Long"),
    "hue-dan-nam-giao": ("Đàn Nam Giao", "Nam Giao Esplanade"),
    "hue-ky-dai": ("Kỳ Đài", "Flag Tower"),
    "hue-cau-truong-tien": ("Cầu Trường Tiền", "Truong Tien Bridge"),
    "hue-cho-dong-ba": ("Chợ Đông Ba", "Dong Ba Market"),
    "hue-chua-tu-dam": ("Chùa Từ Đàm", "Tu Dam Pagoda"),
    "hue-lang-minh-mang": ("Lăng Minh Mạng", "Tomb of Minh Mang"),
    "hue-cung-an-dinh": ("Cung An Định", "An Dinh Palace"),
    "hue-lang-thieu-tri": ("Lăng Thiệu Trị", "Tomb of Thieu Tri"),
    "hue-lang-dong-khanh": ("Lăng Đồng Khánh", "Tomb of Dong Khanh"),
    "hue-lang-duc-duc": ("Lăng Dục Đức", "Tomb of Duc Duc"),
    "hue-ho-quyen": ("Hổ Quyền", "Tiger Arena"),
    "hue-dien-hon-chen": ("Điện Hòn Chén", "Hon Chen Temple"),
    "hue-van-thanh": ("Văn Thánh (Văn Miếu Huế)", "Temple of Literature (Van Thanh)"),
    "hue-ho-tinh-tam": ("Hồ Tịnh Tâm", "Tinh Tam Lake"),
    "hue-chua-tu-hieu": ("Chùa Từ Hiếu", "Tu Hieu Pagoda"),
    "hue-chua-huyen-khong-son-thuong": ("Chùa Huyền Không Sơn Thượng", "Huyen Khong Son Thuong Pagoda"),
    "hue-nha-tho-phu-cam": ("Nhà thờ Phủ Cam", "Phu Cam Cathedral"),
    "hue-doi-vong-canh": ("Đồi Vọng Cảnh", "Vong Canh Hill"),
    "hue-pha-tam-giang": ("Phá Tam Giang", "Tam Giang Lagoon"),
    "hue-lang-co-phuoc-tich": ("Làng cổ Phước Tích", "Phuoc Tich Ancient Village"),
}
ZONE_NAMES = {1493416350: "Bộ đội Biên phòng"}  # OSM name = "Vietnamese Border Guard"


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def prepare(snapshot: Path):
    raw = json.loads(snapshot.read_text(encoding="utf-8"))
    elements = {(e["type"], e["id"]): e for e in raw["elements"]}
    rows, provenance, selected = [], [], []
    for pid, vi, en, lat, lon, anchor in WIKI_POIS:
        row = POI(poi_id=pid, destination_id="hue", name_vi=vi, name_en=en, category="attraction",
                  lat=lat, lon=lon, source_url=f"{WIKI}#{anchor}", license="CC-BY-SA-4.0", verified_at=VERIFIED)
        rows.append(row.model_dump())
    for kind, eid, pid, category, verified in ([(*p, VERIFIED) for p in OSM_POIS]
                                                + [(*p, VERIFIED_W12) for p in OSM_POIS_W12]):
        e = elements[kind, eid]
        tags = e["tags"]
        if kind == "node":
            location = e
        else:
            bounds = e["bounds"]
            location = {"lat": (bounds["minlat"] + bounds["maxlat"]) / 2,
                        "lon": (bounds["minlon"] + bounds["maxlon"]) / 2}
        labels = ["food"] if category == "food" else (["history"] if category == "attraction" else ["lodging"])
        if tags.get("diet:vegetarian") == "only" or tags.get("diet:vegan") == "only":
            labels.append("vegetarian")
        # Không suy ra indoor/outdoor, walking_level hoặc thời lượng từ tên địa điểm.
        name_vi, name_en = NAMES[pid] if pid in NAMES else (tags.get("name:vi", tags["name"]), tags.get("name:en"))
        row = POI(poi_id=pid, destination_id="hue", name_vi=name_vi,
                  name_en=name_en, category=category, lat=location["lat"], lon=location["lon"],
                  opening_hours=tags.get("opening_hours"), tags=labels,
                  source_url=f"https://www.openstreetmap.org/{kind}/{eid}", license="ODbL-1.0", verified_at=verified)
        rows.append(row.model_dump())
        keep = {k: v for k, v in e.items() if k in ("type", "id", "lat", "lon", "center", "bounds", "geometry")}
        keep["tags"] = {k: v for k, v in tags.items() if k in (
            "name", "name:vi", "name:en", "tourism", "amenity", "opening_hours", "diet:vegetarian", "diet:vegan")}
        selected.append(keep)
    zones = []
    for eid in ZONE_IDS:
        e = elements["way", eid]
        coords = [[p["lon"], p["lat"]] for p in e["geometry"]]
        if coords[0] != coords[-1] or len(coords) < 4:
            raise ValueError(f"OSM way {eid} không phải polygon khép kín.")
        properties = {
            "zone_id": f"hue-osm-military-{eid}", "destination_id": "hue",
            "name": ZONE_NAMES.get(eid) or e["tags"].get("name", f"Vùng landuse=military OSM {eid}"), "zone_type": "military",
            "active_from": None, "active_to": None,
            "reason": "OSM gắn landuse=military: loại khỏi gợi ý du lịch; không phải xác nhận pháp lý thực địa.",
            "source_url": f"https://www.openstreetmap.org/way/{eid}", "license": "ODbL-1.0", "verified_at": VERIFIED,
        }
        zones.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [coords]},
                      "properties": properties})
        selected.append({"type": "way", "id": eid, "geometry": e["geometry"],
                         "tags": {k: v for k, v in e["tags"].items() if k in ("name", "landuse", "military")}})
    OUT.mkdir(parents=True, exist_ok=True)
    for row in rows:
        provenance.append({"record_id": row["poi_id"], "source_url": row["source_url"], "license": row["license"],
                           "verified_at": row["verified_at"], "attribution": "Wikivoyage contributors" if row["license"] ==
                           "CC-BY-SA-4.0" else "OpenStreetMap contributors"})
        row["tags"] = json.dumps(row["tags"], ensure_ascii=False)
    provenance.extend({k: p[k] for k in ("source_url", "license", "verified_at")} |
                      {"record_id": p["zone_id"], "attribution": "OpenStreetMap contributors"}
                      for p in (z["properties"] for z in zones))
    write_csv(OUT / "poi.csv", rows, list(POI.model_fields))
    write_csv(ROOT / "data" / "sources_licenses.csv", provenance,
              ["record_id", "source_url", "license", "verified_at", "attribution"])
    (OUT / "restricted_zones.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": zones}, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "osm_snapshot.json").write_text(json.dumps({"osm3s": raw.get("osm3s"), "elements": selected},
                                                    ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã tạo {len(rows)} POI, {len(zones)} vùng từ nguồn, không điền giá chưa biết.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--osm-input", type=Path, required=True)
    prepare(parser.parse_args().osm_input)
