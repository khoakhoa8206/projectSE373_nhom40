"""Nhập dữ liệu Huế đã kiểm nguồn đợt 28/11/2026 (W11-P2-2, theo docs du_lieu_can_tim.md).

Chạy lại được nhiều lần (idempotent):
    python -m scripts.apply_verified_data_2811

- Ghi giá trị vào data/destinations/hue/poi.csv.
- Mỗi trường thêm/sửa có 1 dòng `<poi_id>#<trường>` trong data/sources_licenses.csv (URL, ngày xem, attribution).
- Không có nguồn đủ tin cậy thì KHÔNG ghi (để NULL); xem report/ch_data.md mục "Chưa nhập".
- Sau khi chạy: cập nhật SHA256 của poi.csv trong data/manifest.md (script tự làm).
"""

import csv
import hashlib
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POI = ROOT / "data" / "destinations" / "hue" / "poi.csv"
SOURCES = ROOT / "data" / "sources_licenses.csv"
MANIFEST = ROOT / "data" / "manifest.md"
VIEWED = "2026-11-28"

# ---------------------------------------------------------------- nguồn (đã mở/đọc ngày 28/11/2026)
HOURS_TTBTDT = (
    "http://hueworldheritage.org.vn/TTBTDTCDH.aspx?KenhID=118&TieuDeID=52&l=vn",
    "fact-cited (giờ mở cửa; chỉ lấy dữ kiện)",
    (
        "Trung tâm Bảo tồn Di tích Cố đô Huế, mục Thời gian mở/đóng cửa (TB 554/TB-BTDT 29/05/2014): mùa hè 6h30-17h30,"
        " mùa đông 7h00-17h00. Ghi 07:00-17:00 vì khung này đúng cả hai mùa và parser chưa hỗ trợ giờ theo mùa."
    ),
)
FEE_NQ22 = (
    "https://vbpl.vn/FileData/TW/Lists/vbpq/Attachments/159764/VanBanGoc_22.2022.NQ.HDND.signed.pdf",
    "fact-cited (văn bản quy phạm pháp luật; giá vé người lớn)",
    (
        "NQ 22/2022/NQ-HĐND tỉnh Thừa Thiên Huế, bảng mức thu từng điểm; mức thu từng điểm giữ nguyên từ 2026 theo"
        " NQ 55/2025/NQ-HĐND (Báo Văn hóa 27/12/2025 https://baovanhoa.vn/van-hoa/"
        "mo-rong-doi-tuong-mien-giam-phi-tham-quan-di-tich-hue-tu-nam-2026-193079.html)"
    ),
)
HUE_GOV_MUSEUMS = (
    (
        "https://hue.gov.vn/Visitor/Visitor-detail/tid/Hue-Museums/newsid/2C577A6F-2EE8-4825-9CCF-B01C00A5A2E9"
        "/cid/6E2E2789-63BB-4C36-84B1-B01C00A7698B"
    ),
    "fact-cited (cổng thông tin UBND TP Huế; chỉ lấy dữ kiện)",
    "Cổng TTĐT TP Huế, mục Hue Museums (cập nhật 06/09/2023)",
)
BTHCM = (
    (
        "https://bthcm.hue.gov.vn/H%E1%BB%97-tr%E1%BB%A3-kh%C3%A1ch-tham-quan/Thuy%E1%BA%BFt-minh-t%E1%BB%B1-"
        "%C4%91%E1%BB%99ng/Nh%C3%A0-tr%C6%B0ng-b%C3%A0y/pid/1380/cid/162"
    ),
    "fact-cited (trang chính thức của bảo tàng; chỉ lấy dữ kiện)",
    (
        "Bảo tàng Hồ Chí Minh Thừa Thiên Huế: mở Thứ ba - Chủ nhật, sáng 07:30 (trang khác ghi 08:00) - 11:30,"
        " chiều 13:00 - 17:00. Ghi sáng từ 08:00 (giá trị chặt hơn của 2 trang)."
    ),
)
LONELY_PLANET_THIEN_MU = (
    "https://www.lonelyplanet.com/vietnam/hue/attractions/thien-mu-pagoda/a/poi-sig/1158035/357875",
    "fact-cited (chỉ lấy dữ kiện miễn phí vào cửa)",
    "Lonely Planet: chùa miễn phí tham quan",
)
VTC_QUOC_HOC = (
    "https://vtcnews.vn/nhung-diem-den-moi-la-mien-phi-du-khach-nen-ghe-khi-tham-hue-dip-nghi-le-2-9-ar1036980.html",
    "fact-cited (chỉ lấy dữ kiện miễn phí)",
    "VTC News 31/08/2026: Trường THPT Chuyên Quốc học Huế là điểm du lịch miễn phí; bài không ghi giờ",
)
KIENTHUC_KHAI_DINH = (
    "https://kienthuc.net.vn/di-san/anh-quy-nhu-vang-lang-khai-dinh-mot-the-ky-truoc-nhin-tu-may-bay-1881094.html",
    "fact-cited (chỉ lấy dữ kiện số bậc)",
    "Báo Kiến Thức: lăng là khối hình chữ nhật vươn cao với 127 bậc cấp → walking_level=high",
)
TUOITRE_THANH_TOAN = (
    "https://tuoitre.vn/khoanh-khac-tet-cua-toi-ve-cau-ngoi-thanh-toan-xem-hoi-bai-choi-20240222161331591.htm",
    "fact-cited (chỉ lấy dữ kiện địa lý)",
    "Tuổi Trẻ 22/02/2024: cầu ngói Thanh Toàn bắc qua sông Như Ý (cầu gỗ có mái, tham quan ngoài trời)",
)
OSM_FIX_DIEM_PHUNG_THI = (
    "https://www.openstreetmap.org/way/118540998",
    "ODbL-1.0",
    (
        "Giữ giờ gốc OSM, chỉ sửa cú pháp: bản cũ 'Tu-Su 07:30-11:30; 13:30-17:00' làm rule thứ 2 áp cho MỌI ngày"
        " (mất buổi sáng, mở cả thứ Hai). Bản sửa giữ đúng ý nguồn: Thứ ba-Chủ nhật 2 ca."
    ),
)
OUTDOOR_DESC = (
    "https://whc.unesco.org/en/list/0678/maps/",
    "fact-cited (dữ liệu di sản UNESCO; chỉ lấy dữ kiện loại hình)",
    (
        "UNESCO WHC 678: các thành phần là khu đất/quần thể (Kinh thành 159,71 ha, chùa Thiên Mụ 4,24 ha, lăng Tự Đức"
        " 12,99 ha); hồ sơ ICOMOS 1992 nêu giá trị thiết kế cảnh quan của lăng tẩm → tham quan chủ yếu ngoài trời,"
        " is_outdoor=1"
    ),
)
INDOOR_MUSEUM = (
    HUE_GOV_MUSEUMS[0],
    HUE_GOV_MUSEUMS[1],
    "Cổng TTĐT TP Huế liệt kê là bảo tàng công lập (trưng bày trong nhà) → is_outdoor=0",
)

THIEN_MU_HOURS = (
    "https://mia.vn/cam-nang-du-lich/kham-pha-chua-thien-mu-linh-thieng-va-co-kinh-nhat-co-do-hue-2262",
    "fact-cited (đối chiếu nhiều nguồn du lịch; KHÔNG có thông báo chính thức của chùa)",
    (
        "Giao của 7 nguồn du lịch xem 28/11/2026: 8h-18h (mia.vn, tourismcantho.vn, banhlochuebavan.com,"
        " vietluxtour.com), 6h-18h (datviettour.com.vn, daivietourist.vn), 5h-18h (tauvinhhalong.com)."
        " Ghi 08:00-18:00 = khung mọi nguồn đều cho là mở. Chùa đang hoạt động tôn giáo, giờ có thể đổi ngày lễ."
    ),
)

VNEXPRESS_THUY_XUAN = (
    "https://vnexpress.net/nghe-lam-huong-700-nam-4037977.html",
    "fact-cited (chỉ lấy dữ kiện miễn phí)",
    "VnExpress: làng hương Thủy Xuân không thu phí tham quan, khách tự do chụp ảnh",
)
VNTOURISM_BAO_QUOC = (
    "https://www.vietnamtourism.com/vi/chua-thien-mu-cam-nang-ay-u-ve-bieu-tuong-ben-bo-song-huong",
    "fact-cited (hướng dẫn du lịch; KHÔNG phải thông báo của chùa)",
    "Bảng so sánh Thiên Mụ / Từ Hiếu / Báo Quốc: phí vào cửa đều miễn phí. Chùa đang hoạt động tôn giáo.",
)

DIEU_DE_HOURS = (
    "https://vinwonders.com/vi/bai-viet-du-lich/danh-sach-18-ngoi-chua-hue/",
    "fact-cited (hướng dẫn du lịch; KHÔNG có thông báo chính thức của chùa)",
    (
        "VinWonders (xem 28/11/2026): thời gian tham quan/chiêm bái 8h00-18h00. Đối chiếu Google Maps (Khang xem"
        " 29/11/2026, chỉ tham khảo, không lưu dữ liệu Google): 05:30-21:00 mọi ngày. Ghi 08:00-18:00 = khung cả"
        " hai nguồn đều cho là mở. Chùa đang hoạt động tôn giáo, giờ có thể đổi ngày lễ."
    ),
)

VIEWED_3011 = "2026-11-30"
BAOVANHOA_QTG = (
    "https://baovanhoa.vn/van-hoa/ha-giai-de-tu-bo-di-tich-truong-hoc-duoi-trieu-nguyen-222443.html",
    "fact-cited (báo; chỉ lấy dữ kiện)",
    (
        "Báo Văn hóa (xem 30/11/2026): Trung tâm Bảo tồn Di tích Cố đô Huế đang hạ giải công trình trong khuôn viên"
        " Quốc Tử Giám để tu bổ; dự án dự kiến hoàn thành cuối 2029 (baovanhoa.vn/.../trung-tu-di-tich-van-mieu-va-"
        "quoc-tu-giam-trieu-nguyen-198490.html). Di tích không phải điểm tham quan bình thường trong thời gian này."
    ),
)

GMAPS_REF = (
    "https://www.google.com/maps",
    "estimate (nhóm tự xem tham khảo, không sao chép dữ liệu Google)",
    (
        "Khang (nhóm 40) xem Google Maps ngày 30/11/2026 để tham khảo giờ mở cửa và mức giá/người của quán, tự tổng hợp"
        " lại. Giá là BẬC ƯỚC TÍNH (không phải giá niêm yết); giờ có thể đổi, cần đối chiếu khi quán đăng chính thức."
    ),
)
LOVING_HUT_REF = (
    "https://www.foody.vn/hue/loving-hut-mon-chay",
    "estimate (nhóm tự tổng hợp, chỉ tham khảo; không sao chép dữ liệu nền tảng)",
    (
        "Khang (nhóm 40) tra 30/11/2026: quán Loving Hut - Món Chay, 128 An Dương Vương, P. An Cựu, TP Huế (còn gọi"
        " Nhà Hàng Chay Thiên Ý). Giờ thu được không thống nhất (07:30-20:30 hoặc 08:00-21:30) nên ghi phần giao"
        " 08:00-20:30; giá tham khảo 50.000-100.000/người (một số nguồn cũ ghi cao hơn). Cần xác nhận lại với quán."
    ),
)

KHANG_REF_3011 = (
    "https://www.google.com/search",
    "estimate (nhóm tự tra tham khảo, 1 nguồn tổng hợp, chưa đối chiếu nguồn chính thức)",
    (
        "Khang (nhóm 40) tra 30/11/2026, thông tin tổng hợp trên công cụ tìm kiếm, chỉ tham khảo. Khung giờ có dải"
        " (vd 7:00-7:30) thì ghi phần giao để không xếp khách ngoài giờ mở. Cần đối chiếu nguồn chính thức khi có."
    ),
)
BAOVANHOA_CO_MAT = (
    "https://baovanhoa.vn/van-hoa/di-tich-co-mat-vien-se-thanh-khong-gian-sang-tao-the-nghiem-188567.html",
    "fact-cited (báo; chỉ lấy dữ kiện)",
    (
        "Báo Văn hóa (xem 30/11/2026): theo Trung tâm Bảo tồn Di tích Cố đô Huế, không gian văn hóa sáng tạo ở Cơ Mật viện"
        " ban đầu mở cửa đón khách tham quan miễn phí. Di tích đang là trụ sở làm việc của Trung tâm (33 Tống Duy Tân)."
    ),
)
HOTEL_REF_3011 = (
    "https://www.google.com/travel/hotels",
    "estimate (nhóm tự tra tham khảo, giá phòng/đêm đã làm tròn, đổi theo mùa/hạng phòng)",
    (
        "Khang (nhóm 40) tra giá phòng tham khảo trên công cụ tìm kiếm khách sạn 30/11/2026, làm tròn khoảng giá/đêm"
        " (hạng phòng tiêu chuẩn đến cao hơn). KHÔNG phải giá niêm yết; lễ tân 24/24, nhận phòng 14:00, trả phòng 12:00."
    ),
)
HOTELS_3011 = {
    "hue-indochine-palace": (1400000, 2300000),
    "hue-la-residence": (4100000, 6900000),
    "hue-saigon-morin": (900000, 1600000),
    "hue-senna": (1100000, 1800000),
    "hue-silk-path": (1600000, 2400000),
}

NEW_URLS_3011 = {KHANG_REF_3011[0], BAOVANHOA_CO_MAT[0], HOTEL_REF_3011[0], BAOVANHOA_QTG[0], GMAPS_REF[0], LOVING_HUT_REF[0]}

# poi_id -> (giờ mở cửa hoặc None = giữ nguyên, (giá thấp, giá cao) ước tính/người, tags hiện có)
FOOD_3011 = {
    "hue-chay-thanh-lieu": ("Mo-Su 07:00-20:00", (0, 100000), ["food"]),
    "hue-com-hen-hoa-dong": (None, (0, 100000), ["food"]),  # giờ Maps trùng OSM 07:00-21:30
    "hue-lac-thanh": ("Mo-Su 07:00-22:00", (0, 100000), ["food"]),
    "hue-lac-thien": ("Mo-Su 09:00-21:00", (0, 100000), ["food"]),
    "hue-madam-thu": (None, (100000, 200000), ["food"]),  # giữ giờ OSM 08:00-22:00 (uc11-009 dựa vào); Maps ghi 10:00-22:30
    "hue-quan-hanh": ("Mo-Su 10:00-21:00", (100000, 200000), ["food"]),
    "hue-san-may": ("Mo-We,Fr-Su 07:00-14:00,16:00-21:00; Th 07:00-21:00", (0, 100000), ["food", "vegetarian"]),
    "hue-spice-viet": ("Mo-Su 11:00-22:00", (200000, 500000), ["food"]),
    "hue-lien-hoa": (None, (0, 100000), ["food"]),  # giờ Maps trùng OSM 06:30-21:00
}


# ---------------------------------------------------------------- cập nhật: (poi_id, trường, giá trị, nguồn)
UPDATES = [
    # Giờ mở cửa — Quần thể di tích do Trung tâm BTDT Cố đô Huế quản lý
    ("hue-dai-noi", "opening_hours", "Mo-Su 07:00-17:00", HOURS_TTBTDT),
    ("hue-dien-thai-hoa", "opening_hours", "Mo-Su 07:00-17:00", HOURS_TTBTDT),
    ("hue-lang-tu-duc", "opening_hours", "Mo-Su 07:00-17:00", HOURS_TTBTDT),
    ("hue-lang-khai-dinh", "opening_hours", "Mo-Su 07:00-17:00", HOURS_TTBTDT),
    ("hue-bao-tang-co-vat", "opening_hours", "Mo-Su 07:00-17:00", HOURS_TTBTDT),
    ("hue-bao-tang-ho-chi-minh", "opening_hours", "Tu-Su 08:00-11:30, 13:00-17:00", BTHCM),
    ("hue-chua-thien-mu", "opening_hours", "Mo-Su 08:00-18:00", THIEN_MU_HOURS),
    ("hue-chua-dieu-de", "opening_hours", "Mo-Su 08:00-18:00", DIEU_DE_HOURS),
    ("hue-diem-phung-thi", "opening_hours", "Tu-Su 07:30-11:30, 13:30-17:00", OSM_FIX_DIEM_PHUNG_THI),
    # Giá vé người lớn
    ("hue-bao-tang-co-vat", "ticket_price_vnd", 50000, FEE_NQ22),
    (
        "hue-dien-thai-hoa",
        "ticket_price_vnd",
        0,
        (
            FEE_NQ22[0],
            FEE_NQ22[1],
            (
                "NQ 22/2022 không có vé riêng cho Điện Thái Hòa: điện nằm trong Hoàng thành, đã gồm trong vé Đại Nội"
                " 200.000 → ghi 0 để không tính 2 lần"
            ),
        ),
    ),
    ("hue-bao-tang-ho-chi-minh", "ticket_price_vnd", 0, HUE_GOV_MUSEUMS),
    (
        "hue-diem-phung-thi",
        "ticket_price_vnd",
        30000,
        (
            HUE_GOV_MUSEUMS[0],
            HUE_GOV_MUSEUMS[1],
            (
                "Cổng TTĐT TP Huế (06/09/2023): Bảo tàng Mỹ thuật Huế (gồm Trung tâm Điềm Phùng Thị, 17 Lê Lợi)"
                " vé người lớn 30.000, trẻ em 20.000, vé gộp 50.000"
            ),
        ),
    ),
    ("hue-chua-thien-mu", "ticket_price_vnd", 0, LONELY_PLANET_THIEN_MU),
    ("hue-bia-quoc-hoc", "ticket_price_vnd", 0, VTC_QUOC_HOC),
    ("hue-lang-huong-thuy-xuan", "ticket_price_vnd", 0, VNEXPRESS_THUY_XUAN),
    ("hue-chua-bao-quoc", "ticket_price_vnd", 0, VNTOURISM_BAO_QUOC),
    ("hue-quoc-tu-giam", "tags", ["history", "closed_restoration"], BAOVANHOA_QTG),
    # Cột cho validator
    ("hue-dai-noi", "is_outdoor", 1, OUTDOOR_DESC),
    ("hue-lang-tu-duc", "is_outdoor", 1, OUTDOOR_DESC),
    ("hue-lang-khai-dinh", "is_outdoor", 1, OUTDOOR_DESC),
    ("hue-chua-thien-mu", "is_outdoor", 1, OUTDOOR_DESC),
    ("hue-cau-thanh-toan", "is_outdoor", 1, TUOITRE_THANH_TOAN),
    ("hue-bao-tang-co-vat", "is_outdoor", 0, INDOOR_MUSEUM),
    ("hue-bao-tang-ho-chi-minh", "is_outdoor", 0, INDOOR_MUSEUM),
    ("hue-diem-phung-thi", "is_outdoor", 0, INDOOR_MUSEUM),
    ("hue-lang-khai-dinh", "walking_level", "high", KIENTHUC_KHAI_DINH),
    ("hue-cau-thanh-toan", "tags", ["history", "riverside"], TUOITRE_THANH_TOAN),
    (
        "hue-dien-thai-hoa",
        "tags",
        ["history", "included_in:hue-dai-noi"],
        (FEE_NQ22[0], FEE_NQ22[1], "Không có vé riêng; điện nằm trong Hoàng thành, vé Đại Nội đã gồm → UI ghi 'Đã gồm vé Đại Nội'"),
    ),
]
for _poi, _field, _val, _src in (
    ("hue-chua-dieu-de", "ticket_price_vnd", 0, KHANG_REF_3011),
    ("hue-cau-thanh-toan", "ticket_price_vnd", 0, KHANG_REF_3011),
    ("hue-cau-thanh-toan", "opening_hours", "24/7", KHANG_REF_3011),
    ("hue-chua-bao-quoc", "opening_hours", "Mo-Su 07:30-17:00", KHANG_REF_3011),
    ("hue-lang-huong-thuy-xuan", "opening_hours", "Mo-Su 07:00-18:00", KHANG_REF_3011),
    ("hue-vien-co-mat", "ticket_price_vnd", 0, BAOVANHOA_CO_MAT),
    ("hue-vien-co-mat", "opening_hours", "Mo-Fr 07:30-11:30,13:30-17:00", KHANG_REF_3011),
):
    UPDATES.append((_poi, _field, _val, _src))
for _poi, (_lo, _hi) in HOTELS_3011.items():
    UPDATES.append((_poi, "opening_hours", "24/7", HOTEL_REF_3011))
    UPDATES.append((_poi, "tags", ["lodging", f"price_est_night:{_lo}-{_hi}"], HOTEL_REF_3011))

UPDATES.append(("hue-loving-hut", "opening_hours", "Mo-Su 08:00-20:30", LOVING_HUT_REF))
UPDATES.append(("hue-loving-hut", "tags", ["food", "vegetarian", "price_est:0-100000"], LOVING_HUT_REF))

for _poi, (_hours, (_lo, _hi), _tags) in FOOD_3011.items():
    if _hours:
        UPDATES.append((_poi, "opening_hours", _hours, GMAPS_REF))
    UPDATES.append((_poi, "tags", [*_tags, f"price_est:{_lo}-{_hi}"], GMAPS_REF))


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def _write(path, fields, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8", newline="")


def _cell(value):
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def apply():
    poi_fields, pois = _read(POI)
    by_id = {p["poi_id"]: p for p in pois}
    src_fields, sources = _read(SOURCES)
    src_by_id = {s["record_id"]: s for s in sources}
    for poi_id, field, value, (url, license_, attribution) in UPDATES:
        if poi_id not in by_id:
            raise KeyError(f"không có POI {poi_id}")
        by_id[poi_id][field] = _cell(value)
        rec = {
            "record_id": f"{poi_id}#{field}",
            "source_url": url,
            "license": license_,
            "verified_at": VIEWED_3011 if url in NEW_URLS_3011 else VIEWED,
            "attribution": attribution,
        }
        if rec["record_id"] in src_by_id:
            src_by_id[rec["record_id"]].update(rec)
        else:
            sources.append(rec)
            src_by_id[rec["record_id"]] = rec
    _write(POI, poi_fields, pois)
    _write(SOURCES, src_fields, sources)
    digest = hashlib.sha256(POI.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    text = MANIFEST.read_text(encoding="utf-8")
    text = re.sub(r"^(\| poi\.csv \| )[0-9a-f]{64}( \|)$", rf"\g<1>{digest}\g<2>", text, flags=re.MULTILINE)
    MANIFEST.write_text(text, encoding="utf-8")
    return digest


if __name__ == "__main__":
    print("poi.csv sha256:", apply())
