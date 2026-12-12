"""W12-P2-3 · Thêm điểm tham quan mới vào dữ liệu Huế (15 → 45), chạy lại được nhiều lần (idempotent).

    python -m scripts.add_attractions_w12 --candidates <osm_candidates_w12.json> [<file khác> ...]

- Toạ độ, tên gốc lấy từ OpenStreetMap (ODbL-1.0); element được chọn tay sau khi đối chiếu tên, loại và vị trí
  (file ứng viên do scripts lấy qua Overpass, xem docs/internal/P2_W12_HANDOFF.md). Element đã chọn được chép vào
  osm_snapshot.json để lần sau không cần mạng.
- KHÔNG đoán giờ mở cửa, is_outdoor, walking_level, thời lượng: để trống. Giá vé chỉ ghi khi có văn bản giá
  (Nghị quyết HĐND); mỗi giá có dòng nguồn `<poi_id>#ticket_price_vnd`.
- Không tạo lại poi.csv từ đầu (prepare_hue_data.py sẽ làm mất giá/nguồn đã sửa tay): chỉ thêm/cập nhật đúng các
  dòng trong danh sách dưới đây và gắn thêm tag cho 6 POI cũ (mục C của ticket).
- Sau khi chạy: dựng lại travel_matrix.csv bằng `python -m scripts.build_travel_matrix` (cần mạng), rồi cập nhật hash.
"""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUE = ROOT / "data" / "destinations" / "hue"
POI = HUE / "poi.csv"
SNAPSHOT = HUE / "osm_snapshot.json"
SOURCES = ROOT / "data" / "sources_licenses.csv"
MANIFEST = ROOT / "data" / "manifest.md"
VERIFIED = "2026-12-11"
OSM_FETCHED = "Overpass API, lấy 11/12/2026"

NQ55 = (
    "https://dandien.hue.gov.vn/Portals/60/Uploads/VBPL/Nam2026/Thang3/37b71320-1159-487f-9794-92453e520ac4.pdf",
    "fact-cited (văn bản quy phạm pháp luật; giá vé người lớn; chỉ lấy dữ kiện)",
    "HĐND TP Huế, NQ 55/2025/NQ-HĐND (ban hành 25/12/2025, hiệu lực 04/01/2026, thay NQ 22/2022), Điều 2 khoản 1 mục I",
)

# poi_id, loại OSM, id OSM, tên vi, tên en, tag, (giá vé người lớn, nguồn) hoặc None
NEW = [
    # A. Điểm đã có bài thuyết minh của P3 (poi_id cố định theo ticket)
    ("hue-cau-truong-tien", "node", 14379527273, "Cầu Trường Tiền", "Truong Tien Bridge",
     ["history", "riverside"], None),
    ("hue-cho-dong-ba", "way", 161714451, "Chợ Đông Ba", "Dong Ba Market", ["shopping", "food", "culture"], None),
    ("hue-chua-tu-dam", "way", 631871502, "Chùa Từ Đàm", "Tu Dam Pagoda", ["history"], None),
    ("hue-ky-dai", "way", 218427614, "Kỳ Đài", "Flag Tower", ["history"], None),
    ("hue-dan-nam-giao", "way", 1174199427, "Đàn Nam Giao", "Nam Giao Esplanade", ["history"], (50000, NQ55)),
    ("hue-lang-gia-long", "way", 486744936, "Lăng Gia Long", "Tomb of Gia Long", ["history", "nature"],
     (150000, NQ55)),
    # Kinh thành là cả vòng thành: lấy một cổng thành có thật làm điểm đến (Cửa Đông Ba, OSM historic=city_gate)
    ("hue-kinh-thanh", "way", 695810694, "Kinh thành Huế (Cửa Đông Ba)", "Hue Citadel (Dong Ba Gate)", ["history"],
     None),
    ("hue-song-huong", "node", 2628520040, "Đi thuyền sông Hương (bến Tòa Khâm)",
     "Perfume River boat trip (Toa Kham pier)", ["nature", "culture", "riverside"], None),
    # B. Điểm nổi tiếng còn thiếu
    ("hue-lang-minh-mang", "relation", 18005955, "Lăng Minh Mạng", "Tomb of Minh Mang", ["history", "nature"],
     (150000, NQ55)),
    ("hue-cung-an-dinh", "way", 1172894104, "Cung An Định", "An Dinh Palace", ["history", "culture"],
     (50000, NQ55)),
    ("hue-lang-thieu-tri", "way", 264285103, "Lăng Thiệu Trị", "Tomb of Thieu Tri", ["history"], (50000, NQ55)),
    ("hue-lang-dong-khanh", "relation", 17953191, "Lăng Đồng Khánh", "Tomb of Dong Khanh", ["history"],
     (100000, NQ55)),
    ("hue-lang-duc-duc", "node", 12411957519, "Lăng Dục Đức", "Tomb of Duc Duc", ["history"],
     (50000, NQ55)),
    ("hue-ho-quyen", "relation", 19381147, "Hổ Quyền", "Tiger Arena", ["history"], None),
    ("hue-dien-hon-chen", "way", 1075014568, "Điện Hòn Chén", "Hon Chen Temple",
     ["history", "culture", "riverside"], (50000, NQ55)),
    ("hue-van-thanh", "node", 13426351181, "Văn Thánh (Văn Miếu Huế)", "Temple of Literature (Van Thanh)",
     ["history", "culture"], None),
    ("hue-ho-tinh-tam", "relation", 1843591, "Hồ Tịnh Tâm", "Tinh Tam Lake", ["history", "nature"], None),
    ("hue-chua-tu-hieu", "way", 519775822, "Chùa Từ Hiếu", "Tu Hieu Pagoda", ["history", "nature"], None),
    ("hue-chua-huyen-khong-son-thuong", "node", 5614454822, "Chùa Huyền Không Sơn Thượng",
     "Huyen Khong Son Thuong Pagoda", ["nature", "culture"], None),
    ("hue-nha-tho-phu-cam", "way", 118792054, "Nhà thờ Phủ Cam", "Phu Cam Cathedral", ["history", "culture"], None),
    ("hue-doi-vong-canh", "way", 1075018793, "Đồi Vọng Cảnh", "Vong Canh Hill", ["nature", "riverside"], None),
    ("hue-pha-tam-giang", "node", 5285085021, "Phá Tam Giang", "Tam Giang Lagoon", ["nature"], None),
    ("hue-lang-co-phuoc-tich", "node", 9960123517, "Làng cổ Phước Tích", "Phuoc Tich Ancient Village",
     ["history", "culture"], None),
    ("hue-nha-tho-dong-chua-cuu-the", "way", 1172894102, "Nhà thờ Dòng Chúa Cứu Thế", "Redemptorist Church of Hue",
     ["history", "culture"], None),
    ("hue-pho-di-bo", "way", 39418535, "Phố đi bộ Nguyễn Đình Chiểu", "Nguyen Dinh Chieu Walking Street",
     ["shopping", "food", "riverside"], None),
    # Relation natural=beach không tên, dài ~20 km (Thuận An → Phú Thuận); toạ độ = tâm khung bao, rơi về phía Phú
    # Thuận, cách bãi tắm Thuận An ~10 km → tên ghi rõ "dải bãi biển", xem handoff mục 2
    ("hue-bien-thuan-an", "relation", 21902122, "Dải bãi biển Thuận An – Phú Thuận", "Thuan An – Phu Thuan beach",
     ["nature"], None),
    ("hue-vuon-quoc-gia-bach-ma", "node", 4171968896, "Vườn quốc gia Bạch Mã", "Bach Ma National Park", ["nature"],
     None),
]

# Giờ/vé/đặc điểm do P2 tra 11/12/2026 (danh sách nguồn: docs/internal/P2_W12_HANDOFF.md mục 4). Mỗi giá trị có dòng nguồn
# `<poi_id>#<trường>`. Giờ theo mùa của Trung tâm BTDT (hè 06:30-17:30, đông 07:00-17:00) ghi khung chung 07:00-17:00
# như các lăng đã có (parser chưa hỗ trợ giờ theo mùa); giá trị mơ hồ ("ban ngày", "chưa xác minh") để trống.
TTBTDT_HOURS = (
    "https://eticket.hueworldheritage.org.vn/thoi-gian-tham-quan",
    "fact-cited (giờ mở cửa; chỉ lấy dữ kiện)",
    ("Trung tâm BTDT Cố đô Huế: 16/3-15/10 06:30-17:30, 16/10-15/3 07:00-17:00 → ghi khung chung 07:00-17:00; trang render "
    "phía client, nội dung đối chiếu qua chỉ mục tìm kiếm 11/12/2026"),
)
TRAVEL = "fact-cited (trang du lịch; chỉ lấy dữ kiện)"
GOV = "fact-cited (cổng thông tin nhà nước; chỉ lấy dữ kiện)"
PRESS = "fact-cited (báo; chỉ lấy dữ kiện)"
WIKI_VI = "CC-BY-SA-4.0 (Wikipedia tiếng Việt; chỉ lấy dữ kiện)"
HDV = "https://hdvlocal.com/blogs/du-lich/"
VINPEARL = "https://vinpearl.com/vi/"
TRAVELVN = "https://travel.com.vn/en/tin-tuc-du-lich/"
VISITHUE_DONGBA = (
    "https://visithue.vn/Kham-pha-cho-Dong-Ba-%E2%80%93-Khu-cho-tinh-hoa-cua-xu-Hue.html/?pid=MjEwMDN8Y3NkbGRs0"
)
VISITHUE_TT = "https://visithue.vn/Cau-Truong-Tien-120-nam-thang-tram.html/?pid=MTk3NDh8Y3NkbGRs0"
WIKI_TINH_TAM = "https://vi.wikipedia.org/wiki/H%E1%BB%93_T%E1%BB%8Bnh_T%C3%A2m"
NQ55_URL = NQ55[0]
KHAMPHAHUE_CA_HUE = "https://khamphahue.com.vn/Du-lich/Chi-tiet/tid/Gia-ve-ca-Hue-tren-song-Huong-khuyen-mai-moi-nhat.html/pid/17975/cid/195"
H = "opening_hours"
P = "ticket_price_vnd"
O = "is_outdoor"
W = "walking_level"
M = "avg_visit_minutes"
# poi_id -> trường -> (giá trị, url, license, ghi chú)
FIELDS = {
    "hue-lang-minh-mang": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, HDV + "lang-minh-mang-hue", TRAVEL, "quần thể lăng ngoài trời, trục thần đạo ~700 m"),
        W: ("high", "https://vietair.com.vn/du-lich-trong-nuoc/lang-minh-mang.html", TRAVEL,
            "~18 ha, trục thần đạo 700 m nhiều bậc nền, cầu 33 bậc; đối chiếu g8opentour.com"),
        M: (90, HDV + "lang-minh-mang-hue", TRAVEL, "gợi ý 1-2 giờ"),
    },
    "hue-lang-thieu-tri": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, "https://vnexpress.net/noi-an-nghi-cua-vua-trieu-nguyen-thich-lam-tho-5109132.html", PRESS,
            "khu lăng và tẩm điện song song ngoài trời"),
        W: ("medium", "https://hdvlocal.com/zh/blogs/du-lich/lang-thieu-tri-hue", TRAVEL,
            "quy mô vừa, sân thấp lên cao có bậc cấp qua 3 cầu"),
        M: (50, "https://hdvlocal.com/zh/blogs/du-lich/lang-thieu-tri-hue", TRAVEL, "gợi ý 45-60 phút"),
    },
    "hue-lang-dong-khanh": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, ("https://khamphahue.com.vn/Du-lich/Chi-tiet/tid/Dao-buoc-Lang-vua-Dong-Khanh-tha-hon-theo-nhung-con-mua-Hue"
            ".html/pid/17612/cid/242"), TRAVEL, "sân Bái đình, hồ, khu lăng trên đồi ngoài trời; có điện thờ trong nhà"),
        W: ("medium", "https://hue.gov.vn/Du-khach/Thong-tin-du-khach/Kham-pha-Hue/tb/Lang-Dong-Khanh-Tu-Lang-503980", GOV,
            "trên đồi, có bậc thang đá và đường đất lên khu lăng"),
        M: (50, "https://www.thienmupagoda.com/nearby/dong-khanh-tomb/", TRAVEL, "gợi ý 45-60 phút"),
    },
    "hue-lang-duc-duc": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, ("https://ancuu.hue.gov.vn/Du-khach/Thong-tin-du-khach/Thong-tin-can-biet/"
            "%C4%90iem-tham-quan-vui-choi-cua-Phuong/tb/Lang-Duc-Duc-An-Lang-270177"), GOV,
            "tường thành, sân Bái đình ngoài trời; có điện thờ"),
        W: ("low", VINPEARL + "lang-duc-duc-hue", TRAVEL, "sân Bái đình phẳng, bậc cấp thấp"),
        M: (40, "https://www.thienmupagoda.com/nearby/duc-duc-tomb/", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-cung-an-dinh": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (0, "https://eticket.hueworldheritage.org.vn/diem-den/cung-an-dinh", "fact-cited (Trung tâm BTDT; chỉ lấy dữ kiện)",
            "điểm tham quan chính là Lầu Khải Tường 3 tầng trong nhà"),
        W: ("low", "https://eticket.hueworldheritage.org.vn/diem-den/cung-an-dinh",
            "fact-cited (Trung tâm BTDT; chỉ lấy dữ kiện)", "khuôn viên ~2,4 ha bằng phẳng, cầu thang trong lầu"),
        M: (75, "https://vnguide.vn/entertainment/cung-an-dinh-12951151", TRAVEL, "gợi ý 60-90 phút"),
    },
    "hue-dien-hon-chen": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, "https://hue.gov.vn/Du-khach/Thong-tin-du-khach/Kham-pha-Hue/tb/Dien-Hon-Chen-954273", GOV,
            "~10 công trình trên sườn núi Ngọc Trản"),
        W: ("high", "https://hue.gov.vn/Du-khach/Thong-tin-du-khach/Kham-pha-Hue/tb/Dien-Hon-Chen-954273", GOV,
            "bậc thang đá dốc dọc sườn núi"),
        M: (75, HDV + "dien-hon-chen-hue", TRAVEL, "gợi ý 1-1,5 giờ"),
    },
    "hue-lang-gia-long": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, "https://eticket.hueworldheritage.org.vn/diem-den/lang-gia-long",
            "fact-cited (Trung tâm BTDT; chỉ lấy dữ kiện)", "quần thể lăng ngoài trời giữa đồi"),
        W: ("high", "https://nvsk.vnanet.vn/khai-truong-tuyen-du-lich-xanh-tai-lang-vua-gia-long-4-161226.vna", PRESS,
            "đi bộ trên triền đồi tự nhiên và bậc cấp đá"),
        M: (90, ("https://www.traveloka.com/vi-vn/activities/vietnam/product/"
            "tomb-of-emperor-gia-long-ticket-in-unesco-complex-of-hue-monument-8269175325509"), TRAVEL, "gợi ý 1-2 giờ"),
    },
    "hue-dan-nam-giao": {
        H: ("Mo-Su 07:00-17:00", *TTBTDT_HOURS),
        O: (1, VINPEARL + "dan-nam-giao-hue-kien-truc-co-linh-thieng-giao-hoa-cung-troi-dat", TRAVEL, "đàn tế lộ thiên"),
        W: ("medium", VINPEARL + "dan-nam-giao-hue-kien-truc-co-linh-thieng-giao-hoa-cung-troi-dat", TRAVEL,
            "~10 ha, 3 tầng đàn có bậc thềm"),
        M: (40, "https://vnguide.vn/entertainment/dan-nam-giao-6224444", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-ky-dai": {
        H: ("24/7", "https://tourtrips.org/blogs/local/ky-dai-hue", TRAVEL,
            "quảng trường và chân Kỳ Đài ngoài cổng soát vé Ngọ Môn mở tự do"),
        P: (0, NQ55_URL, "fact-cited (văn bản quy phạm pháp luật; chỉ lấy dữ kiện)",
            "Kỳ Đài không có trong danh mục thu phí NQ 55/2025/NQ-HĐND; đối chiếu tourtrips.org (không thu vé)"),
        O: (1, VINPEARL + "check-in-ky-dai-hue-ben-troi-xanh-may-trang-va-cot-co-cao-nhat-co-do", TRAVEL, "ngoài trời"),
        W: ("low", VINPEARL + "check-in-ky-dai-hue-ben-troi-xanh-may-trang-va-cot-co-cao-nhat-co-do", TRAVEL,
            "quảng trường bằng phẳng"),
        M: (40, "https://vietair.com.vn/du-lich-trong-nuoc/dai-noi-hue.html", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-chua-tu-dam": {
        H: ("Mo-Su 06:00-21:00", VINPEARL + "chua-tu-dam-hue-ngoi-chua-co-phat-giao-noi-tieng-co-do", TRAVEL,
            "nguồn du lịch; chùa không công bố giờ chính thức; đối chiếu tourhue.vn"),
        P: (0, "https://tourhue.vn/chua-tu-dam-hue/", TRAVEL, "miễn phí, không thu vé"),
        O: (1, VINPEARL + "chua-tu-dam-hue-ngoi-chua-co-phat-giao-noi-tieng-co-do", TRAVEL, "sân rộng, tháp ngoài trời"),
        W: ("low", VINPEARL + "chua-tu-dam-hue-ngoi-chua-co-phat-giao-noi-tieng-co-do", TRAVEL, "đất tương đối bằng phẳng"),
        M: (40, HDV + "chua-tu-dam-hue", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-chua-tu-hieu": {
        H: ("Mo-Su 06:00-18:00", TRAVELVN + "chua-tu-hieu-v18722.aspx", TRAVEL, "nguồn du lịch; chùa không đăng giờ"),
        P: (0, TRAVELVN + "chua-tu-hieu-v18722.aspx", TRAVEL, "miễn phí vé vào cổng"),
        O: (1, "https://visithue.vn/Kham-pha-Hue/Chi-tiet?pid=1345&cid=134", GOV, "rừng thông, hồ bán nguyệt ngoài trời"),
        W: ("medium", "https://visithue.vn/Kham-pha-Hue/Chi-tiet?pid=1345&cid=134", GOV, "~32.000 m² triền đất thoải"),
        M: (60, TRAVELVN + "chua-tu-hieu-v18722.aspx", TRAVEL, "gợi ý 45-90 phút"),
    },
    "hue-chua-huyen-khong-son-thuong": {
        H: ("Mo-Su 06:00-18:00", "https://mia.vn/cam-nang-du-lich/chua-huyen-khong-son-thuong-17005", TRAVEL,
            "nguồn du lịch, chỉ mở Ngoại viện; trang của chùa không ghi giờ"),
        P: (0, "https://travel.com.vn/tin-tuc-du-lich/huyen-khong-son-thuong-v18743.aspx", TRAVEL, "miễn phí vé"),
        O: (1, "https://khamphahue.com.vn/Van-hoa/Chi-tiet/tid/Chua-Huyen-Khong-Son-Thuong.html/pid/1226/cid/165", TRAVEL,
            "rừng thiền, vườn đá, hồ ngoài trời"),
        W: ("high", "https://khamphahue.com.vn/Van-hoa/Chi-tiet/tid/Chua-Huyen-Khong-Son-Thuong.html/pid/1226/cid/165",
            TRAVEL, "độ cao ~300 m, địa hình đồi dốc"),
        M: (105, "https://travel.com.vn/tin-tuc-du-lich/huyen-khong-son-thuong-v18743.aspx", TRAVEL, "gợi ý 1,5-2 giờ"),
    },
    "hue-nha-tho-phu-cam": {
        P: (0, HDV + "nha-tho-phu-cam-hue", TRAVEL, "miễn phí"),
        O: (0, "https://visithue.vn/Nha-tho-Phu-Cam.html/?pid=MTkyNzd8Y3NkbGRs0", GOV, "thánh đường trong nhà"),
        W: ("low", HDV + "nha-tho-phu-cam-hue", TRAVEL, "có bậc tam cấp từ sân lên"),
        M: (40, HDV + "nha-tho-phu-cam-hue", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-cho-dong-ba": {
        H: ("Mo-Su 05:00-19:00", ("https://namthientravel.com.vn/cho-dong-ba-hue-kinh-nghiem-mua-sam-khong-bi-ho-cach-nhan"
            "-biet-dac-san-that/"), TRAVEL, "visithue.vn ghi mở từ sáng sớm đến chiều tối; giờ cụ thể từ trang du lịch"),
        P: (0, "https://intour.vn/kinh-nghiem-du-lich/update-bang-gia-ve-cac-diem-tham-quan-tai-hue-moi-nhat-1619.html",
            TRAVEL, "chợ dân sinh, không thu vé"),
        O: (0, VISITHUE_DONGBA, GOV, "nhà lồng 3 tầng có mái che"),
        W: ("low", VISITHUE_DONGBA, GOV, "mặt bằng chợ bằng phẳng"),
        M: (105, "https://www.traveloka.com/vi-vn/explore/destination/cho-dong-ba/250658", TRAVEL, "gợi ý 1,5-2 giờ"),
    },
    "hue-cau-truong-tien": {
        H: ("24/7", "https://huetripo.hue.gov.vn/diem-tham-quan/khong-gian-cong-cong/cau-truong-tien-664215", GOV,
            "không gian công cộng, mở tự do"),
        P: (0, VISITHUE_TT, GOV, "công trình giao thông công cộng, miễn phí; đối chiếu daivietourist.vn"),
        O: (1, VISITHUE_TT, GOV, "cầu ngoài trời"),
        W: ("low", VISITHUE_TT, GOV, "cầu dài ~403 m, mặt phẳng có làn đi bộ"),
        M: (40, "https://daivietourist.vn/cau-truong-tien-hue/", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-doi-vong-canh": {
        H: ("24/7", "https://www.vietjetair.com/vi/diem-den/hue/doi-vong-canh", TRAVEL, "mở tự do"),
        P: (0, TRAVELVN + "doi-vong-canh-v18742.aspx", TRAVEL, "miễn phí, chỉ phí gửi xe"),
        O: (1, "https://hanoimoi.vn/doi-vong-canh-689435.html", PRESS, "đồi ngoài trời"),
        W: ("medium", "https://hanoimoi.vn/doi-vong-canh-689435.html", PRESS, "đồi cao ~43 m, lên theo dốc"),
        M: (90, TRAVELVN + "doi-vong-canh-v18742.aspx", TRAVEL, "gợi ý 1-2 giờ"),
    },
    "hue-ho-tinh-tam": {
        H: ("24/7", "https://daivietourist.vn/ho-tinh-tam-hue/", TRAVEL, "không gian cảnh quan mở"),
        P: (0, "https://daivietourist.vn/ho-tinh-tam-hue/", TRAVEL, "miễn phí"),
        O: (1, WIKI_TINH_TAM, WIKI_VI, "hồ ngoài trời"),
        W: ("low", WIKI_TINH_TAM, WIKI_VI, "chu vi bờ hồ ~1.500 m, đường dạo bằng phẳng"),
        M: (60, "https://daivietourist.vn/ho-tinh-tam-hue/", TRAVEL, "gợi ý ~1 giờ"),
    },
    "hue-pha-tam-giang": {
        H: ("24/7", "https://huongan.hue.gov.vn/Du-khach/Thong-tin-du-khach/Thong-tin-can-biet/tb/Pha-Tam-Giang-362672",
            GOV, "đầm phá, ngắm cảnh tự do"),
        P: (0, "https://visithue.vn/tour-trai-nghiem-tren-pha-tam-giang/?pid=MjI5Nzh8Y3NkbGRs0", GOV,
            "ngắm cảnh miễn phí; thuyền/ăn uống tính riêng"),
        O: (1, "https://huongan.hue.gov.vn/Du-khach/Thong-tin-du-khach/Thong-tin-can-biet/tb/Pha-Tam-Giang-362672", GOV,
            "ngoài trời"),
        W: ("low", TRAVELVN + "pha-tam-giang-v18635.aspx", TRAVEL, "khách đứng ngắm ven phá hoặc đi thuyền"),
        M: (180, TRAVELVN + "pha-tam-giang-v18635.aspx", TRAVEL, "gợi ý 2-4 giờ"),
    },
    "hue-van-thanh": {
        H: ("Mo-Su 07:00-17:00", "https://junglebosstours.com/vi/kham-pha/blog-du-lich/van-thanh-hue", TRAVEL,
            "nguồn du lịch; đang đại trùng tu (daidoanket.vn), có thể hạn chế tiếp cận"),
        P: (0, NQ55_URL, "fact-cited (văn bản quy phạm pháp luật; chỉ lấy dữ kiện)",
            "không có trong danh mục thu phí NQ 55/2025/NQ-HĐND; nguồn du lịch ghi miễn phí"),
        O: (1, "https://nguoihanoi.vn/van-mieu-hue-truoc-khi-tu-bo-ton-tao-va-phuc-hoi-94690.html", PRESS,
            "sân miếu, bia tiến sĩ ngoài trời"),
        W: ("low", "https://nguoihanoi.vn/van-mieu-hue-truoc-khi-tu-bo-ton-tao-va-phuc-hoi-94690.html", PRESS,
            "sân ~752 m², bậc cấp từ bờ sông"),
        M: (50, "https://junglebosstours.com/vi/kham-pha/blog-du-lich/van-thanh-hue", TRAVEL, "gợi ý 45-60 phút"),
    },
    "hue-ho-quyen": {
        H: ("Mo-Su 07:00-17:30", "https://huetripo.hue.gov.vn/diem-tham-quan/di-tich/ho-quyen-299952", GOV,
            "có thể đóng theo đợt tu bổ"),
        P: (0, "https://visithue.vn/gia-ve-tham-quan-cac-diem-di-tich-tai-tinh-thua-thien-hue/?pid=MjMwNjB8Y3NkbGRs0",
            GOV, "không có trong 11 điểm thu phí; NQ 55/2025 cũng không liệt kê"),
        O: (1, "https://khamphadisan.com.vn/ho-quyen-dau-truong-doc-nhat-vo-nhi-o-viet-nam/", TRAVEL, "đấu trường lộ thiên"),
        W: ("low", "https://khamphadisan.com.vn/ho-quyen-dau-truong-doc-nhat-vo-nhi-o-viet-nam/", TRAVEL,
            "đường kính 44 m, 24 bậc lên khán đài"),
        M: (40, "https://daivietourist.vn/gia-ve-tham-quan-hue/", TRAVEL, "gợi ý 30-45 phút"),
    },
    "hue-kinh-thanh": {
        H: ("24/7", "https://huetripo.hue.gov.vn/diem-tham-quan/di-tich/cua-dong-ba-chanh-dong-mon-563065", GOV,
            "cổng thành thông tuyến giao thông, đi qua tự do (cổng TP Huế ghi thêm khung hành chính 07:30-17:30)"),
        P: (0, "https://huetripo.hue.gov.vn/diem-tham-quan/di-tich/cua-dong-ba-chanh-dong-mon-563065", GOV,
            "không thu vé; đối chiếu huengaynay.vn (cửa thành thông xe)"),
        O: (1, "https://huetripo.hue.gov.vn/diem-tham-quan/di-tich/cua-dong-ba-chanh-dong-mon-563065", GOV, "cổng thành ngoài trời"),
        W: ("low", ("https://huengaynay.vn/kinh-te/xay-dung-giao-thong/phan-luong-giao-thong-qua-cua-ke-trai-dong-ba-tu-ngay-30-5"
            "-166086.html"), PRESS, "cổng thành trên đường phẳng"),
    },
    "hue-song-huong": {
        H: ("Mo-Su 08:00-22:00", "https://daivietourist.vn/du-thuyen-song-huong/", TRAVEL,
            "thuê thuyền dạo 08:00-22:00; suất Ca Huế 19:00-22:00 (khamphahue.com.vn)"),
        P: (100000, KHAMPHAHUE_CA_HUE, TRAVEL,
            "vé ghép Ca Huế/người, khách Việt Nam (khách nước ngoài 150.000đ; thuê nguyên thuyền 1,3-1,8 triệu)"),
        O: (1, KHAMPHAHUE_CA_HUE, TRAVEL, "thuyền có mái che nhưng lên xuống bến, thả hoa đăng ngoài trời"),
        W: ("low", KHAMPHAHUE_CA_HUE, TRAVEL, "ngồi thuyền, chỉ đi bộ ngắn lên xuống bến"),
        M: (50, KHAMPHAHUE_CA_HUE, TRAVEL, "Ca Huế ~45 phút + dạo sông, tổng 45-60 phút"),
    },
    "hue-nha-tho-dong-chua-cuu-the": {
        P: (0, "https://vnguide.vn/entertainment/nha-tho-dong-chua-cuu-the-hue", TRAVEL,
            "không thu vé; giờ mở cửa để trống vì giáo phận chỉ công bố giờ lễ"),
        O: (0, "https://hue.gov.vn/Du-dia-chi/tb/Nha-tho-Duc-Me-Hang-Cuu-the-555089", GOV, "thánh đường trong nhà"),
        W: ("low", "https://hue.gov.vn/Du-dia-chi/tb/Nha-tho-Duc-Me-Hang-Cuu-the-555089", GOV, "khu đất bằng phẳng"),
        M: (40, "https://vnguide.vn/entertainment/nha-tho-dong-chua-cuu-the-hue", TRAVEL, "gợi ý 30-60 phút"),
    },
    "hue-pho-di-bo": {
        H: ("Mo-Su 16:00-22:00", "https://travel.com.vn/tin-tuc-du-lich/pho-di-bo-hue-v18711.aspx", TRAVEL,
            "nguồn du lịch; có nguồn ghi Chủ nhật mở cả ngày → ghi khung chung 16:00-22:00"),
        P: (0, "https://travel.com.vn/tin-tuc-du-lich/pho-di-bo-hue-v18711.aspx", TRAVEL, "miễn phí vào phố"),
        O: (1, "https://travel.com.vn/tin-tuc-du-lich/pho-di-bo-hue-v18711.aspx", TRAVEL, "phố ven sông ngoài trời"),
        W: ("low", "https://travel.com.vn/tin-tuc-du-lich/pho-di-bo-hue-v18711.aspx", TRAVEL, "~400-450 m đường phẳng"),
        M: (90, "https://travel.com.vn/tin-tuc-du-lich/pho-di-bo-hue-v18711.aspx", TRAVEL, "gợi ý 1-2 giờ"),
    },
    "hue-vuon-quoc-gia-bach-ma": {
        H: ("Mo-Su 07:00-17:00", ("http://www.bachmapark.com.vn/c4/t4-534/vuon-quoc-gia-bach-ma-thong-bao-mo-cua-don-"
            "khach-tham-quan-tro-lai-tu-ngay-01-thang-01-nam-2026.html"), "fact-cited (trang chính thức VQG; chỉ lấy dữ kiện)",
            ("thông báo 25/12/2025: đến Trung tâm Du khách trước 09:00, quay lại trước 17:00 (sạt lở Km12); giờ 07:00 "
            "theo tixgo.vn")),
        P: (65000, "http://www.bachmapark.com.vn/c46/t46-376/bang-gia-cac-dich-vu-khac.html",
            "fact-cited (trang chính thức VQG; chỉ lấy dữ kiện)", "vé người lớn, bảng giá áp dụng từ 01/05/2025"),
        O: (1, "http://www.bachmapark.com.vn/c4/t4-534/vuon-quoc-gia-bach-ma-thong-bao-mo-cua-don-khach-tham-quan-tro-lai-tu-ngay-01-thang-01-nam-2026.html", "fact-cited (trang chính thức VQG; chỉ lấy dữ kiện)", "rừng, đường mòn, thác ngoài trời"),
        W: ("high", "http://www.bachmapark.com.vn/c4/t4-534/vuon-quoc-gia-bach-ma-thong-bao-mo-cua-don-khach-tham-quan-tro-lai-tu-ngay-01-thang-01-nam-2026.html", "fact-cited (trang chính thức VQG; chỉ lấy dữ kiện)",
            "từ 01/01/2026 sạt lở Km12 phải đi bộ ~7,5 km lên Hải Vọng Đài; thác Đỗ Quyên ~700 bậc (tixgo.vn)"),
        M: (480, "http://www.bachmapark.com.vn/c4/t4-534/vuon-quoc-gia-bach-ma-thong-bao-mo-cua-don-khach-tham-quan-tro-lai-tu-ngay-01-thang-01-nam-2026.html", "fact-cited (trang chính thức VQG; chỉ lấy dữ kiện)", "trọn ngày: đến trước 09:00, về trước 17:00"),
    },
    "hue-bien-thuan-an": {
        H: ("24/7", "https://gody.vn/chau-a/viet-nam/thua-thien-hue/bai-bien-thuan-an", TRAVEL, "bãi biển mở tự do"),
        P: (0, "https://daivietourist.vn/bien-thuan-an-hue/", TRAVEL, "miễn phí vào bãi; giữ xe thu riêng"),
        O: (1, "https://daivietourist.vn/bien-thuan-an-hue/", TRAVEL, "bãi biển ngoài trời"),
        W: ("low", "https://daivietourist.vn/bien-thuan-an-hue/", TRAVEL, "bãi cát phẳng"),
        M: (150, "https://daivietourist.vn/bien-thuan-an-hue/", TRAVEL, "gợi ý 2-3 giờ"),
    },
    "hue-lang-co-phuoc-tich": {
        H: ("Mo-Su 07:00-17:00", "https://hdvlocal.com/blogs/du-lich/lang-co-phuoc-tich-hue", TRAVEL,
            "chỉ nguồn du lịch; trang visitphuoctich.com không ghi giờ (làng dân sinh)"),
        O: (1, "https://visitphuoctich.com/", TRAVEL, "đường làng ngoài trời, có nhà rường"),
        W: ("medium", TRAVELVN + "du-lich-lang-co-phuoc-tich-v16166.aspx", TRAVEL, "làng ~49 ha, đi hết khá rộng"),
        M: (150, TRAVELVN + "du-lich-lang-co-phuoc-tich-v16166.aspx", TRAVEL, "gợi ý 2-3 giờ"),
    },
}

# Trường cố ý để trống: ghi lý do vào sources_licenses.csv (không điền số vì nguồn lệch nhau)
EMPTY_NOTES = {
    ("hue-lang-co-phuoc-tich", "ticket_price_vnd"): (
        "https://visitphuoctich.com/", TRAVEL,
        ("CHƯA CÓ GIÁ CHÍNH THỨC: các nguồn du lịch ghi lệch nhau, khoảng 0–50.000đ/người tuỳ cách vào "
         "(30.000đ, 0đ, 50.000đ); chưa có văn bản của UBND/ban quản lý nên để trống, không tính vé vào ngân sách")),
}

# C. Gắn thêm tag cho POI cũ (theo ticket W12-P2-3; chỉ thêm, không xoá tag đang có)
RETAG = {
    "hue-lang-huong-thuy-xuan": ["culture", "shopping"],
    "hue-diem-phung-thi": ["culture"],
    "hue-cau-thanh-toan": ["culture", "nature"],
    "hue-chua-thien-mu": ["culture"],
    "hue-lang-tu-duc": ["nature"],
    "hue-lang-khai-dinh": ["culture"],
}
# POI cũ: đổi nguồn giá vé sang NQ 55/2025 (P2 đối chiếu bản PDF ngày 11/12/2026; mức giá không đổi so với nguồn cũ)
OLD_PRICE_NQ55 = {"hue-dai-noi": 200000, "hue-lang-tu-duc": 150000, "hue-lang-khai-dinh": 150000,
                  "hue-bao-tang-co-vat": 50000}
KEEP_TAGS = ("name", "name:vi", "name:en", "tourism", "historic", "amenity", "religion", "leisure", "natural",
             "charge", "fee", "wikidata", "wikipedia")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def write_csv(path, fields, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def lf_sha256(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def location(element):
    if element["type"] == "node":
        return round(element["lat"], 8), round(element["lon"], 8)
    b = element["bounds"]
    return round((b["minlat"] + b["maxlat"]) / 2, 8), round((b["minlon"] + b["maxlon"]) / 2, 8)


def merge_snapshot(candidate_files):
    snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    have = {(e["type"], e["id"]): e for e in snap["elements"]}
    pool = {}
    for path in candidate_files:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for items in data["candidates"].values():
            for e in items if isinstance(items, list) else []:
                pool[e["type"], e["id"]] = e
    for _, kind, eid, *_ in NEW:
        if (kind, eid) in have:
            continue
        if (kind, eid) not in pool:
            raise SystemExit(f"Thiếu OSM {kind} {eid} trong file ứng viên; chạy lại script lấy ứng viên.")
        e = pool[kind, eid]
        keep = {k: e[k] for k in ("type", "id", "lat", "lon", "bounds") if k in e}
        keep["tags"] = {k: v for k, v in e["tags"].items() if k in KEEP_TAGS}
        snap["elements"].append(keep)
        have[kind, eid] = keep
    SNAPSHOT.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
    return have


def apply(candidate_files):
    elements = merge_snapshot(candidate_files)
    fields, rows = read_csv(POI)
    by_id = {r["poi_id"]: r for r in rows}
    sfields, srows = read_csv(SOURCES)
    sources = {r["record_id"]: r for r in srows}

    for pid, kind, eid, vi, en, tags, price in NEW:
        lat, lon = location(elements[kind, eid])
        url = f"https://www.openstreetmap.org/{kind}/{eid}"
        row = by_id.get(pid) or {f: "" for f in fields}
        row.update({"poi_id": pid, "destination_id": "hue", "name_vi": vi, "name_en": en, "category": "attraction",
                    "lat": str(lat), "lon": str(lon), "tags": json.dumps(tags, ensure_ascii=False),
                    "source_url": url, "license": "ODbL-1.0", "verified_at": VERIFIED,
                    "ticket_price_vnd": str(price[0]) if price else "", "opening_hours": "", "is_outdoor": "",
                    "walking_level": "", "avg_visit_minutes": ""})
        if pid not in by_id:
            rows.append(row)
            by_id[pid] = row
        sources[pid] = {"record_id": pid, "source_url": url, "license": "ODbL-1.0", "verified_at": VERIFIED,
                        "attribution": f"OpenStreetMap contributors ({OSM_FETCHED}); tên tiếng Việt có dấu/EN chuẩn hoá tay"}
        if price:
            src_url, lic, note = price[1]
            sources[f"{pid}#ticket_price_vnd"] = {"record_id": f"{pid}#ticket_price_vnd", "source_url": src_url,
                                                  "license": lic, "verified_at": VERIFIED, "attribution": note}
        else:
            sources.pop(f"{pid}#ticket_price_vnd", None)
        for field, (value, src_url, lic, note) in FIELDS.get(pid, {}).items():
            row[field] = str(value)
            sources[f"{pid}#{field}"] = {"record_id": f"{pid}#{field}", "source_url": src_url, "license": lic,
                                         "verified_at": VERIFIED, "attribution": note}

    for (pid, field), (src_url, lic, note) in EMPTY_NOTES.items():
        if by_id[pid][field]:
            raise SystemExit(f"{pid}#{field} đã có giá trị, bỏ khỏi EMPTY_NOTES")
        sources[f"{pid}#{field}"] = {"record_id": f"{pid}#{field}", "source_url": src_url, "license": lic,
                                     "verified_at": VERIFIED, "attribution": note}

    for pid, price in OLD_PRICE_NQ55.items():
        if by_id[pid]["ticket_price_vnd"] != str(price):
            raise SystemExit(f"{pid}: giá trong poi.csv khác NQ 55 ({by_id[pid]['ticket_price_vnd']} ≠ {price})")
        src_url, lic, note = NQ55
        sources[f"{pid}#ticket_price_vnd"] = {"record_id": f"{pid}#ticket_price_vnd", "source_url": src_url,
                                              "license": lic, "verified_at": VERIFIED, "attribution": note}

    for pid, extra in RETAG.items():
        current = json.loads(by_id[pid]["tags"] or "[]")
        by_id[pid]["tags"] = json.dumps(current + [t for t in extra if t not in current], ensure_ascii=False)

    write_csv(POI, fields, rows)
    order = [r["record_id"] for r in srows] + [k for k in sources if k not in {r["record_id"] for r in srows}]
    write_csv(SOURCES, sfields, [sources[k] for k in order if k in sources])

    text = MANIFEST.read_text(encoding="utf-8")
    for name in ("poi.csv", "osm_snapshot.json", "travel_matrix.csv", "routing_provenance.json", "poi_images.csv"):
        path = HUE / name
        text = re.sub(rf"(\| {re.escape(name)} \| )[0-9a-f]{{64}}( \|)", rf"\g<1>{lf_sha256(path)}\g<2>", text)
    MANIFEST.write_text(text, encoding="utf-8")
    counts = {}
    for r in rows:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", nargs="*", default=[], type=Path)
    print("Số POI theo loại:", apply(parser.parse_args().candidates))
