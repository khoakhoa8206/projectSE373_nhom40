"""W12-P2-3 · Tìm ứng viên OSM cho 30 điểm tham quan mới (chỉ ĐỌC Overpass, không sửa repo).

Chạy trên máy có mạng (sandbox CI không gọi mạng):
    python -m scripts.fetch_osm_candidates_w12 [thư_mục_ra]
    python -m scripts.fetch_osm_candidates_w12 [thư_mục_ra] relation/21902122   (lấy đúng element theo id)
Kết quả: osm_candidates_w12.json + .txt trong thư mục ra (mặc định: thư mục hiện tại). File ứng viên KHÔNG commit;
element đã chọn được scripts/add_attractions_w12.py chép vào osm_snapshot.json.
Mỗi điểm có thể ra nhiều ứng viên; người làm dữ liệu chọn đúng loại + id sau khi đối chiếu.
Dữ liệu OSM © OpenStreetMap contributors, ODbL-1.0.
"""

import json
import sys
import time
from pathlib import Path

import httpx

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
BBOX = "16.10,107.25,16.70,107.95"  # nam, tây, bắc, đông: TP Huế + Thuận An, Tam Giang, Phước Tích, Bạch Mã
UA = {"User-Agent": "se373-nhom40-p2/1.0 (UIT student project, one-off data check)"}

# poi_id dự kiến -> regex tên (không phân biệt hoa thường; có cả bản có dấu, không dấu, tiếng Anh)
TARGETS = {
    # A. 8 điểm đã có bài thuyết minh (poi_id bắt buộc)
    "hue-cau-truong-tien": r"Trường Tiền|Truong Tien",
    "hue-cho-dong-ba": r"Đông Ba|Dong Ba",
    "hue-chua-tu-dam": r"Từ Đàm|Tu Dam",
    "hue-kinh-thanh": r"Kinh thành|Kinh Thanh|Citadel|Phu Van Lau|Phu Văn Lâu|Phú Văn Lâu",
    # B. 22 điểm
    "hue-lang-minh-mang": r"Minh Mạng|Minh Mang|Hiếu Lăng|Hieu Lang",
    "hue-cung-an-dinh": r"An Định|An Dinh",
    "hue-lang-thieu-tri": r"Thiệu Trị|Thieu Tri|Xương Lăng",
    "hue-lang-dong-khanh": r"Đồng Khánh|Dong Khanh|Tư Lăng",
    "hue-lang-duc-duc": r"Dục Đức|Duc Duc|An Lăng",
    "hue-ho-quyen": r"Hổ Quyền|Ho Quyen",
    "hue-dien-hon-chen": r"Hòn Chén|Hon Chen|Huệ Nam",
    "hue-van-thanh": r"Văn Thánh|Van Thanh|Văn Miếu|Van Mieu",
    "hue-ho-tinh-tam": r"Tịnh Tâm|Tinh Tam",
    "hue-chua-tu-hieu": r"Từ Hiếu|Tu Hieu",
    "hue-chua-thien-ton": r"Thiền Tôn|Thien Ton",
    "hue-chua-huyen-khong-son-thuong": r"Huyền Không|Huyen Khong",
    "hue-nha-tho-phu-cam": r"Phủ Cam|Phu Cam",
    "hue-doi-vong-canh": r"Vọng Cảnh|Vong Canh",
    "hue-pha-tam-giang": r"Tam Giang",
    "hue-lang-co-phuoc-tich": r"Phước Tích|Phuoc Tich",
    # Lần 2 (cùng ngày): các điểm lần 1 lỗi do Overpass quá tải hoặc 0 kết quả, thử tên khác
    "hue-ky-dai": r"Kỳ Đài|Ky Dai|Flag Tower|Flagpole|Cột cờ|Cot co",
    "hue-dan-nam-giao": r"Nam Giao",
    "hue-lang-gia-long": r"Lăng Gia Long|Lang Gia Long|Thiên Thọ Lăng|Thien Tho|Tomb of Gia Long",
    "hue-song-huong": r"Tòa Khâm|Toà Khâm|Toa Kham|bến thuyền|ben thuyen|boat|thuyền rồng|thuyen rong|pier",
    "hue-nha-tho-dong-chua-cuu-the": r"Cứu Thế|Cuu The|Redemptorist|Dòng Chúa",
    "hue-vuon-quoc-gia-bach-ma": r"Bạch Mã|Bach Ma",
    "hue-chua-thuyen-ton": r"Thuyền Tôn|Thuyen Ton|Thiền Tôn|Thien Ton",
    "hue-nha-vuon-an-hien": r"An Hiên|An Hien|nhà vườn|nha vuon|garden house",
    "hue-pho-di-bo": r"đi bộ|di bo|walking street|chợ đêm|cho dem|night market|Nguyễn Đình Chiểu",
    "hue-bao-tang-lich-su": r"Bảo tàng|Bao tang|Museum",
    "hue-bien-thuan-an": r"bãi biển|bai bien|bãi tắm|bai tam|beach|Biển Thuận An",
}
KEEP_TAGS = ("name", "name:vi", "name:en", "tourism", "historic", "amenity", "religion", "building", "leisure",
             "natural", "place", "shop", "heritage", "wikidata", "wikipedia", "website", "opening_hours", "fee",
             "charge", "description", "boundary", "landuse", "man_made", "bridge", "highway")


def query(regex):
    q = f"""[out:json][timeout:60];
(
  nwr["name"~"{regex}",i]({BBOX});
  nwr["name:vi"~"{regex}",i]({BBOX});
  nwr["name:en"~"{regex}",i]({BBOX});
);
out tags center bb;"""
    last = None
    for url in ENDPOINTS:
        for _ in range(4):
            try:
                r = httpx.post(url, data={"data": q}, headers=UA, timeout=90)
                if r.status_code == 429:
                    time.sleep(10)
                    continue
                r.raise_for_status()
                return r.json()["elements"]
            except (httpx.HTTPError, ValueError, KeyError) as e:
                last = e
                time.sleep(15)
    raise RuntimeError(f"Overpass lỗi: {last}")


def fetch_ids(ids, here):
    """Lấy đúng các element đã biết id (vd relation/21902122), cho điểm không có tên trên OSM."""
    parts = [f"{kind}({eid});" for kind, eid in (i.split("/") for i in ids)]
    q = "[out:json][timeout:60];(" + "".join(parts) + ");out tags center bb;"
    last = None
    for url in ENDPOINTS:
        try:
            r = httpx.post(url, data={"data": q}, headers=UA, timeout=90)
            r.raise_for_status()
            els = r.json()["elements"]
            break
        except (httpx.HTTPError, ValueError, KeyError) as e:
            last = e
            time.sleep(15)
    else:
        raise RuntimeError(f"Overpass lỗi: {last}")
    keep = [{k: e[k] for k in ("type", "id", "lat", "lon", "center", "bounds", "tags") if k in e} for e in els]
    meta = {"source": "OpenStreetMap via Overpass API", "license": "ODbL-1.0",
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ids": ids}
    out = here / "osm_ids_w12.json"
    out.write_text(json.dumps({"meta": meta, "candidates": {"by_id": keep}}, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in keep:
        print(e["type"], e["id"], e.get("tags", {}).get("name"), e.get("bounds") or (e.get("lat"), e.get("lon")))
    print("Xong:", out)


def main():
    args = sys.argv[1:]
    ids = [a for a in args if "/" in a and a.split("/")[0] in ("node", "way", "relation")]
    paths = [a for a in args if a not in ids]
    here = Path(paths[0]) if paths else Path.cwd()
    if ids:
        fetch_ids(ids, here)
        return
    out, lines = {}, []
    for i, (pid, regex) in enumerate(TARGETS.items(), 1):
        print(f"[{i}/{len(TARGETS)}] đang tìm {pid} ... (mỗi điểm có thể mất 10-60 giây)", flush=True)
        try:
            els = query(regex)
        except RuntimeError as e:
            print(f"!! {pid}: {e}", file=sys.stderr)
            out[pid] = {"error": str(e)}
            continue
        keep = []
        for e in els:
            tags = {k: v for k, v in e.get("tags", {}).items() if k in KEEP_TAGS}
            if not tags.get("name") and not tags.get("name:vi"):
                continue
            item = {"type": e["type"], "id": e["id"], "tags": tags}
            for k in ("lat", "lon", "center", "bounds"):
                if k in e:
                    item[k] = e[k]
            keep.append(item)
        out[pid] = keep
        lines.append(f"\n## {pid}  ({len(keep)} ứng viên)")
        for it in keep[:25]:
            t = it["tags"]
            loc = it.get("center") or {"lat": it.get("lat"), "lon": it.get("lon")}
            kind = ",".join(f"{k}={t[k]}" for k in ("tourism", "historic", "amenity", "religion", "leisure",
                                                     "natural", "place", "shop", "bridge") if k in t)
            lines.append(f"- {it['type']} {it['id']} | {t.get('name')} | vi={t.get('name:vi', '')} | "
                         f"en={t.get('name:en', '')} | {kind} | {loc.get('lat')},{loc.get('lon')}")
        print(f"    -> {len(keep)} ứng viên", flush=True)
        time.sleep(8)  # lịch sự với Overpass công cộng
    meta = {"source": "OpenStreetMap via Overpass API", "license": "ODbL-1.0",
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "bbox": BBOX}
    (here / "osm_candidates_w12.json").write_text(
        json.dumps({"meta": meta, "candidates": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    (here / "osm_candidates_w12.txt").write_text("\n".join(lines), encoding="utf-8")
    print("Xong:", here / "osm_candidates_w12.json")


if __name__ == "__main__":
    main()
