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
        "VinWonders (xem 28/11/2026): thời gian tham quan/chiêm bái 8h00-18h00. Chùa đang hoạt động tôn giáo,"
        " giờ có thể đổi ngày lễ."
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

BAOVANHOA_CO_MAT = (
    "https://baovanhoa.vn/van-hoa/di-tich-co-mat-vien-se-thanh-khong-gian-sang-tao-the-nghiem-188567.html",
    "fact-cited (báo; chỉ lấy dữ kiện)",
    (
        "Báo Văn hóa (xem 30/11/2026): theo Trung tâm Bảo tồn Di tích Cố đô Huế, không gian văn hóa sáng tạo ở Cơ Mật viện"
        " ban đầu mở cửa đón khách tham quan miễn phí. Di tích đang là trụ sở làm việc của Trung tâm (33 Tống Duy Tân)."
    ),
)
NEW_URLS_3011 = {BAOVANHOA_CO_MAT[0], BAOVANHOA_QTG[0]}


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
    (
        "hue-dien-thai-hoa",
        "tags",
        ["history", "included_in:hue-dai-noi"],
        (FEE_NQ22[0], FEE_NQ22[1], "Không có vé riêng; điện nằm trong Hoàng thành, vé Đại Nội đã gồm → UI ghi 'Đã gồm vé Đại Nội'"),
    ),
]
UPDATES.append(("hue-vien-co-mat", "ticket_price_vnd", 0, BAOVANHOA_CO_MAT))

# Đợt 12/12/2026: thay các ô từng lấy từ Google/Foody bằng bài viết trích được nguyên văn; ô không tìm được nguồn thì để trống.
VIEWED_1212 = "2026-12-12"
_GUIDE = "fact-cited (cẩm nang du lịch; KHÔNG phải thông báo của quán/ban quản lý)"
UPDATES_1212 = [
    ("hue-quoc-tu-giam", "opening_hours", "off", BAOVANHOA_QTG),  # đang tu bổ: coi như đóng cửa mọi ngày
    ("hue-cau-thanh-toan", "ticket_price_vnd", 0, (
        "https://junglebosstours.com/vi/kham-pha/blog-du-lich/cau-ngoi-thanh-toan-hue", _GUIDE,
        "“Khu vực cầu ngói mở cửa hoàn toàn miễn phí cho du khách vào tham quan, chụp ảnh.” Nhà trưng bày nông cụ bên cạnh thu riêng.")),
    ("hue-lac-thien", "opening_hours", "Mo-Su 10:00-21:30", (
        "https://mia.vn/cam-nang-du-lich/banh-khoai-lac-thien-vi-ngon-dac-biet-noi-tieng-khap-xu-hue-2585", _GUIDE,
        "“Giờ mở cửa: 10 giờ sáng – 21 giờ 30 tối”, 6 Đinh Tiên Hoàng.")),
    ("hue-quan-hanh", "opening_hours", "Mo-Su 09:00-21:00", (
        "https://mia.vn/cam-nang-du-lich/ve-co-do-nho-ghe-quan-banh-khoai-hanh-de-thuong-thuc-huong-vi-xu-hue-khien-du-khach-xieu-long-2186", _GUIDE,
        "“Quán sẽ bắt đầu đón khách từ 9 giờ sáng và ngừng nhận lúc 21 giờ tối.”, 11-15 Phó Đức Chính.")),
    ("hue-chay-thanh-lieu", "opening_hours", "Mo-Su 07:00-20:00", (
        "https://vinwonders.com/vi/bai-viet-du-lich/luu-ngay-21-quan-an-ngon-o-hue/", _GUIDE,
        "“Giờ mở cửa: 07h00 – 20h00”, 50 Nguyễn Công Trứ.")),
]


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


def apply(updates=None, viewed=None):
    poi_fields, pois = _read(POI)
    by_id = {p["poi_id"]: p for p in pois}
    src_fields, sources = _read(SOURCES)
    src_by_id = {s["record_id"]: s for s in sources}
    for poi_id, field, value, (url, license_, attribution) in UPDATES if updates is None else updates:
        if poi_id not in by_id:
            raise KeyError(f"không có POI {poi_id}")
        by_id[poi_id][field] = _cell(value)
        rec = {
            "record_id": f"{poi_id}#{field}",
            "source_url": url,
            "license": license_,
            "verified_at": viewed or (VIEWED_3011 if url in NEW_URLS_3011 else VIEWED),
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
    apply()
    print("poi.csv sha256:", apply(UPDATES_1212, VIEWED_1212))
