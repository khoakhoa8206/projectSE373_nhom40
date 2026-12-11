"""Tìm ảnh Wikimedia Commons (giấy phép mở) cho 27 điểm tham quan mới của ticket W12-P2-3.

Chạy trên máy có Internet (Commons API, không cần key). Dùng lại hàm của fix_duplicate_poi_images.

    python -m scripts.fetch_attraction_images_w12                    # xem ứng viên, chưa đổi gì
    python -m scripts.fetch_attraction_images_w12 --only hue-ky-dai  # chỉ xem 1 điểm
    python -m scripts.fetch_attraction_images_w12 --apply            # lấy ứng viên [0] cho mọi điểm CHƯA có ảnh
    python -m scripts.fetch_attraction_images_w12 --apply --pick "hue-ky-dai=Tên file.jpg"   # tự chọn ảnh

Quy tắc (giống fix_duplicate_poi_images):
- chỉ nhận JPEG có giấy phép Public domain / CC0 / CC BY / CC BY-SA (đọc từ metadata Commons);
- không dùng lại ảnh mà POI khác đang dùng; tải bản rộng 800 px vào web/public/poi/<poi_id>.jpg;
- tác giả/giấy phép/URL ghi đúng như Commons.

Cột `illustrative`: ảnh lấy tự động (ứng viên đầu tiên) ghi 1 = "ảnh minh hoạ, chưa xác nhận đúng địa điểm".
Chỉ khi bạn tự mở ảnh, xem đúng địa điểm rồi chọn bằng --pick thì ghi 0.
LUÔN mở từng ảnh (đường link in ra) để kiểm tra trước khi commit.
"""

import argparse
import csv
import io
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

from scripts.fix_duplicate_poi_images import CSV_PATH, IMG_DIR, UA, candidates, info

# poi_id → từ khoá tìm trên Commons (tên địa điểm, ưu tiên tên có dấu và không dấu / tiếng Anh)
TARGETS = {
    "hue-cau-truong-tien": ["Cầu Trường Tiền", "Truong Tien Bridge Hue"],
    "hue-cho-dong-ba": ["Chợ Đông Ba", "Dong Ba Market Hue"],
    "hue-ky-dai": ["Kỳ đài Huế", "Flag Tower Hue"],
    "hue-dan-nam-giao": ["Đàn Nam Giao", "Nam Giao Esplanade Hue"],
    "hue-lang-gia-long": ["Lăng Gia Long", "Tomb of Gia Long"],
    "hue-chua-tu-dam": ["Chùa Từ Đàm", "Tu Dam Pagoda Hue"],
    "hue-kinh-thanh": ["Kinh thành Huế", "Hue Citadel wall", "Cửa Đông Ba Huế"],
    "hue-song-huong": ["Sông Hương Huế thuyền rồng", "Perfume River boat Hue", "Dragon boat Hue"],
    "hue-lang-minh-mang": ["Lăng Minh Mạng", "Tomb of Minh Mang"],
    "hue-cung-an-dinh": ["Cung An Định", "An Dinh Palace Hue"],
    "hue-lang-thieu-tri": ["Lăng Thiệu Trị", "Tomb of Thieu Tri"],
    "hue-lang-dong-khanh": ["Lăng Đồng Khánh", "Tomb of Dong Khanh"],
    "hue-lang-duc-duc": ["Lăng Dục Đức", "Tomb of Duc Duc", "An Lăng Huế"],
    "hue-ho-quyen": ["Hổ Quyền", "Ho Quyen Hue arena"],
    "hue-dien-hon-chen": ["Điện Hòn Chén", "Hon Chen Temple Hue"],
    "hue-van-thanh": ["Văn Thánh Huế", "Van Thanh Temple Hue", "Văn Miếu Huế"],
    "hue-ho-tinh-tam": ["Hồ Tịnh Tâm", "Tinh Tam Lake Hue"],
    "hue-chua-tu-hieu": ["Chùa Từ Hiếu", "Tu Hieu Pagoda Hue"],
    "hue-chua-huyen-khong-son-thuong": ["Chùa Huyền Không Sơn Thượng", "Huyen Khong Son Thuong Pagoda"],
    "hue-nha-tho-phu-cam": ["Nhà thờ Phủ Cam", "Phu Cam Cathedral Hue"],
    "hue-nha-tho-dong-chua-cuu-the": ["Nhà thờ Dòng Chúa Cứu Thế Huế", "Redemptorist Church Hue"],
    "hue-doi-vong-canh": ["Đồi Vọng Cảnh", "Vong Canh Hill Hue"],
    "hue-pho-di-bo": ["Phố đi bộ Nguyễn Đình Chiểu", "Hue walking street"],
    "hue-pha-tam-giang": ["Phá Tam Giang", "Tam Giang lagoon"],
    "hue-lang-co-phuoc-tich": ["Làng cổ Phước Tích", "Phuoc Tich village"],
    "hue-vuon-quoc-gia-bach-ma": ["Vườn quốc gia Bạch Mã", "Bach Ma National Park"],
    "hue-bien-thuan-an": ["Biển Thuận An", "Thuan An beach Hue"],
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", action="append", default=[], help="chỉ xử lý poi_id này (lặp được)")
    ap.add_argument("--skip", action="append", default=[], help="bỏ qua poi_id này (để trống, không lấy ảnh)")
    ap.add_argument("--pick", action="append", default=[], help='poi_id=Tên file Commons (không có "File:")')
    a = ap.parse_args(argv)
    picks = dict(p.split("=", 1) for p in a.pick)
    targets = {k: v for k, v in TARGETS.items() if k not in a.skip and (not a.only or k in a.only or k in picks)}

    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    by_id = {r["poi_id"]: r for r in rows}
    used = {r["title"] for r in rows}
    today = datetime.now(timezone(timedelta(hours=7))).date().isoformat()
    IMG_DIR.mkdir(parents=True, exist_ok=True)

    for poi_id, keywords in targets.items():
        has = poi_id in by_id and poi_id not in picks
        print(f"\n== {poi_id}" + (f" (đã có ảnh: {by_id[poi_id]['title']}, bỏ qua)" if has else ""))
        if has:
            continue
        if poi_id in picks:
            meta = info(picks[poi_id])
            if not meta or not meta["ok"]:
                sys.exit(
                    f"  {picks[poi_id]!r}: không có hoặc giấy phép/định dạng không hợp lệ ({meta and meta['license']})"
                )
            cands = [meta]
        else:
            cands = candidates(keywords, used)
        for i, c in enumerate(cands):
            print(f"  [{i}] {c['title']} | {c['license']} | {c['author'][:50]} | {c['source_url']}")
        if not cands:
            print("  Không tìm được ảnh hợp lệ: tự tìm trên commons.wikimedia.org rồi dùng --pick")
            continue
        if a.apply:
            c = cands[0]
            req = urllib.request.Request(c["thumb"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            (IMG_DIR / f"{poi_id}.jpg").write_bytes(data)
            row = by_id.get(poi_id) or {k: "" for k in fields}
            row.update(
                poi_id=poi_id, file=f"/poi/{poi_id}.jpg", illustrative="0" if poi_id in picks else "1",
                title=c["title"], author=c["author"], license=c["license"], license_url=c["license_url"],
                source_url=c["source_url"], retrieved_at=today,
            )  # fmt: skip
            if poi_id not in by_id:
                rows.append(row)
                by_id[poi_id] = row
            used.add(c["title"])
            print(f"  → đã lưu ({len(data) // 1024} KB), illustrative={row['illustrative']}")

    if a.apply:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        CSV_PATH.write_text(buf.getvalue(), encoding="utf-8", newline="")
        print(
            "\nĐã ghi poi_images.csv. Mở từng ảnh kiểm tra, rồi chạy: python -m pytest -q tests/test_poi_images_unique.py"
        )
        print("Nhớ cập nhật hash poi_images.csv trong manifest: python -m scripts.add_attractions_w12")
    else:
        print("\n(chưa đổi gì; thêm --apply để lưu)")


if __name__ == "__main__":
    main()
