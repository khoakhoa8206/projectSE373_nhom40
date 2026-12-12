# P2 · W12-P2-3 · Thêm điểm tham quan (giao 10/12/2026)

Người làm: P2 (Ngô Hoàng Khang). Trạng thái: 27/30 điểm mới đã thêm (15 → 42 điểm tham quan), mục C xong.

## 1. Cách làm

1. `python -m scripts.fetch_osm_candidates_w12 <thư_mục>`: hỏi Overpass theo tên (có dấu, không dấu, tiếng Anh) trong khung
   Huế, ghi file ứng viên (không commit). Chạy 2 lần ngày 11/12: lần 1 có 6 điểm lỗi do Overpass quá tải.
2. Chọn tay đúng element cho từng điểm (đối chiếu tên, loại `historic=*`/`amenity=*`, vị trí). Danh sách chọn nằm trong
   `NEW` của `scripts/add_attractions_w12.py`; loại + id OSM cũng ghi vào `scripts/prepare_hue_data.py` (ticket mục 2).
3. `python -m scripts.add_attractions_w12 --candidates <file ứng viên ...>`: thêm/cập nhật đúng các dòng này trong
   `poi.csv` + `sources_licenses.csv`, chép element vào `osm_snapshot.json`, cập nhật hash manifest. Chạy lại nhiều lần
   ra cùng kết quả. **Không** chạy lại `prepare_hue_data.py` để tạo `poi.csv` từ đầu: làm vậy mất giá vé/tag/nguồn đã
   sửa tay (đã thử: mất giá Đại Nội, Tự Đức, Khải Định và tag riverside của Thiên Mụ).
4. `python -m scripts.build_travel_matrix` (cần mạng) → `python -m scripts.add_attractions_w12` (cập nhật hash) →
   `python -m scripts.make_uc06_fixtures` → `python -m scripts.check_destination` → `python -m pytest -q`.

## 2. Đã thêm (27)

| Mục | poi_id | OSM | Giá người lớn (nguồn) |
|---|---|---|---|
| A | hue-cau-truong-tien | node 14379527273 | |
| A | hue-cho-dong-ba | way 161714451 | |
| A | hue-ky-dai | way 218427614 | |
| A | hue-dan-nam-giao | way 1174199427 | 50.000 (NQ 22/2022) |
| A | hue-lang-gia-long | way 486744936 | 150.000 (NQ 22/2022) |
| A | hue-chua-tu-dam | way 631871502 | |
| A | hue-kinh-thanh | way 695810694 (Cửa Đông Ba) | |
| A | hue-song-huong | node 2628520040 (bến Tòa Khâm) | |
| B | hue-lang-minh-mang | relation 18005955 | 150.000 (NQ 22/2022) |
| B | hue-cung-an-dinh | way 1172894104 | 50.000 (NQ 22/2022) |
| B | hue-lang-thieu-tri | way 264285103 | 50.000 (NQ 22/2022) |
| B | hue-lang-dong-khanh | relation 17953191 | 100.000 (NQ 22/2022) |
| B | hue-lang-duc-duc | node 12411957519 | 50.000 (NQ 27/2024, báo Văn Hóa) |
| B | hue-ho-quyen | relation 19381147 | |
| B | hue-dien-hon-chen | way 1075014568 | 50.000 (NQ 22/2022) |
| B | hue-van-thanh | node 13426351181 | |
| B | hue-ho-tinh-tam | relation 1843591 | |
| B | hue-chua-tu-hieu | way 519775822 | |
| B | hue-chua-huyen-khong-son-thuong | node 5614454822 | |
| B | hue-nha-tho-phu-cam | way 118792054 | |
| B | hue-nha-tho-dong-chua-cuu-the | way 1172894102 | |
| B | hue-doi-vong-canh | way 1075018793 | |
| B | hue-pho-di-bo | way 39418535 (Nguyễn Đình Chiểu, highway=footway) | |
| B | hue-pha-tam-giang | node 5285085021 | |
| B | hue-lang-co-phuoc-tich | node 9960123517 | |
| B | hue-vuon-quoc-gia-bach-ma | node 4171968896 (tourism=attraction) | 65.000 (bachmapark.com.vn) |
| B | hue-bien-thuan-an | relation 21902122 (natural=beach, không tên) | 0 |

- Toạ độ: node lấy lat/lon; way/relation lấy tâm khung bao. Relation VQG Bạch Mã có tâm khung rơi giữa rừng nên dùng
  node `tourism=attraction` của vườn.
- **Kinh thành Huế**: cả vòng thành, tâm trùng Đại Nội. Chọn một cổng thành có thật (Cửa Đông Ba, `historic=city_gate`),
  tên hiển thị ghi rõ "(Cửa Đông Ba)". Ngọ Môn không dùng vì nằm trong vé Đại Nội.
- **Biển Thuận An**: OSM chỉ có relation `natural=beach` không tên, dài ~20 km từ Thuận An tới Phú Thuận. Tâm khung bao
  (16.4975, 107.7367) rơi về phía Phú Thuận, cách bãi tắm Thuận An ~10 km, nên tên ghi "Dải bãi biển Thuận An – Phú Thuận".
  Khi OSM có node riêng cho bãi tắm Thuận An thì đổi sang node đó.
- Tag theo đúng bảng ticket; mục C (6 POI cũ) chỉ thêm tag, không xoá tag đang có.

## 3. Chưa thêm (3) và lý do

| Điểm | Lý do |
|---|---|
| Chùa Thuyền Tôn (ticket ghi "Thiền Tôn") | OSM không có element của chùa (chỉ có núi Thiên Thai gần đó); quy tắc ticket: toạ độ phải lấy từ OSM. Đã có giờ/giá/đặc điểm từ vyda.hue.gov.vn, chờ có element OSM |
| Nhà vườn An Hiên | OSM không có element (chỉ có đoạn đường Nguyễn Phúc Nguyên); đã có giá 35.000đ (visithue.vn), giờ 08:00-17:00 |
| Bảo tàng Lịch sử Thừa Thiên Huế | Có node OSM 4548979091, nhưng theo TTXVN (22/07/2026) bảo tàng đã rời Quốc Tử Giám, đang tìm địa điểm mới → không có chỗ tham quan, thêm vào sẽ làm planner xếp lịch sai |

Ai thêm được element OSM cho chùa Thuyền Tôn / nhà vườn An Hiên (sửa OSM là đóng góp công khai) thì thêm 1 dòng vào `NEW`.

## 4. Giờ, vé, đặc điểm (P2 tra nguồn 11/12/2026)

26/26 điểm mới đã có ít nhất một trong các trường `opening_hours`, `ticket_price_vnd`, `is_outdoor`, `walking_level`, `avg_visit_minutes` có nguồn; mỗi giá trị
một dòng `<poi_id>#<trường>` trong `sources_licenses.csv` (danh sách đầy đủ ở `FIELDS` trong `scripts/add_attractions_w12.py`).

- **Giờ các điểm do Trung tâm BTDT quản lý** (Minh Mạng, Thiệu Trị, Đồng Khánh, Dục Đức, Gia Long, An Định, Hòn Chén,
  Nam Giao): nguồn eticket.hueworldheritage.org.vn ghi theo mùa (16/3-15/10 06:30-17:30; 16/10-15/3 07:00-17:00). Parser
  chưa hiểu giờ theo mùa nên ghi khung chung `Mo-Su 07:00-17:00`, giống các lăng đã có. Trang này render phía client;
  nội dung được đối chiếu qua chỉ mục tìm kiếm, nên ghi rõ trong dòng nguồn.
- **Mức tin cậy:** nhiều giá trị `is_outdoor`/`walking_level`/`avg_visit_minutes` và giờ chùa lấy từ trang du lịch
  (license ghi `fact-cited (trang du lịch …)`), thấp hơn văn bản nhà nước. `avg_visit_minutes` là giữa khoảng nguồn gợi ý.
- **Giá:** 8 điểm thu phí lấy từ NQ 55/2025/NQ-HĐND (hiệu lực 04/01/2026, thay NQ 22/2022; bản PDF trên
  dandien.hue.gov.vn, Điều 2 khoản 1 mục I). Mức giá 8 điểm giống NQ 22. Kỳ Đài, Hổ Quyền, Văn Thánh không có trong danh
  mục NQ 55 nên ghi 0đ kèm nguồn. Giá 4 POI cũ (Đại Nội 200.000, Tự Đức 150.000, Khải Định 150.000, Bảo tàng Cổ vật 50.000) đã đối chiếu
  NQ 55, mức không đổi, nguồn đổi sang NQ 55. Điện Thái Hòa (0đ, đã gồm vé Đại Nội) vẫn giữ nguồn NQ 22.
- **Bia Quốc Học / Trường Quốc Học (POI cũ `hue-bia-quoc-hoc`):** element OSM (node 5299153429) là "Quoc Hoc Memorial" (đài
  tưởng niệm ven sông), còn tên, ảnh và bài KB của P3 đều là Trường Quốc Học. Không tự đổi (chạm dữ liệu P3); cần nhóm chốt
  POI này là trường hay đài tưởng niệm. Nếu là đài tưởng niệm thì có giờ 24/7 (huetripo.hue.gov.vn).

Còn để trống (không đoán):

| Điểm | Trường | Lý do |
|---|---|---|
| Nhà thờ Phủ Cam, Nhà thờ Dòng Chúa Cứu Thế | opening_hours | Giáo phận chỉ công bố giờ lễ, không có giờ mở cửa tham quan |
| Làng cổ Phước Tích | ticket_price_vnd | Nguồn lệch nhau: 30.000đ (travel.com.vn), 0đ đi dạo + ~50.000đ vào nhà rường (vnguide.vn) |
| Trường Quốc Học (POI cũ) | opening_hours | Chỉ 1 blog ghi 06:45-17:00, mâu thuẫn với nguồn khác (trường đang dạy, chỉ vào buổi chiều/Chủ nhật) |
| Kinh thành (Cửa Đông Ba) | avg_visit_minutes | Không có nguồn nêu số phút |

Ghi chú: Văn Thánh đang đại trùng tu (daidoanket.vn), giờ là của nguồn du lịch, có thể hạn chế tiếp cận. VQG Bạch Mã
(thông báo chính thức 25/12/2025): phải đến Trung tâm Du khách trước 09:00 và quay lại trước 17:00 do sạt lở.

## 5. Lưu ý cho người review

- `travel_matrix.csv` dựng lại 11/12 cho 57 × 57 cặp: **43/900 chặng cũ đổi đúng 1 phút** (đo trên lần dựng thử 48 POI) vì OSRM công cộng đang
  chạy bản đồ OSM mới hơn lần dựng 25/10. Vì vậy fixture UC-06 `bad_08` được sinh lại (1 số phút).
- `tests/test_p2_bundle_integration.py` đếm theo dữ liệu, viết giống hệt bản trên nhánh `feat/W12-P1-6` để merge không
  xung đột.
- Ảnh cho điểm mới: thuộc ticket W12-P3-3 mục C (P3), chưa làm ở đây.
