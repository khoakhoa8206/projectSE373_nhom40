# Chương 4 · Nguồn và giấy phép dữ liệu (W11-P2-3)

> Người viết: Ngô Hoàng Khang (P2). Số liệu khớp `data/destinations/hue/`, `data/sources_licenses.csv`,
> `data/manifest.md` tại commit chứa file này. Kiểm tự động: `tests/test_data_sources.py`, `tests/test_data_manifest.py`.

## 4.1 Nguyên tắc

1. **Không có nguồn thì để trống (NULL).** Giá/giờ NULL được trình bày là "chưa xác minh" / "Chưa có giá",
   không bao giờ coi là miễn phí hay mở cả ngày. "Miễn phí" (0đ) cũng phải có nguồn ghi rõ.
2. **Nguồn theo bản ghi và theo trường.** Mỗi POI/vùng có `source_url`, `license`, `verified_at`; mỗi trường bổ sung
   tay (giá, giờ sửa, `is_outdoor`, `walking_level`, tag) có thêm dòng `<poi_id>#<trường>` trong
   `sources_licenses.csv` (URL, giấy phép/quyền dùng, ngày xem, attribution). CI chặn thiếu nguồn
   (`tests/test_data_sources.py`).
3. **Chỉ trích dữ kiện, không chép văn bản.** Giờ, giá, số bậc là dữ kiện; không sao chép đoạn bài báo/blog.
4. **Ưu tiên nguồn chính thức** (văn bản pháp luật, cổng TTĐT TP Huế, Trung tâm Bảo tồn Di tích Cố đô Huế, trang của
   bảo tàng) > báo chí chính thống/Lonely Planet > blog. Blog thương mại (Vinpearl, VinWonders, Mia…) **không dùng làm
   nguồn**, chỉ để đối chiếu; nhiều blog ghi giờ mâu thuẫn nhau.
5. Mọi ngày trong dữ liệu là ngày **đối chiếu nguồn**, không phải ngày khảo sát thực địa.

## 4.2 Bảng nguồn

| Nhóm dữ liệu | Nguồn | Giấy phép / quyền dùng | Cách dùng | Ngày xem |
|---|---|---|---|---|
| 92 POI: 42 điểm tham quan, 30 quán ăn, 20 chỗ ở (toạ độ, tên, loại, giờ một số quán) | OpenStreetMap (88 POI) qua Overpass; Wikivoyage "Hue" rev. 5384053 (4 POI) | ODbL-1.0; CC BY-SA 4.0 | Trích xuất, chuẩn hoá tên/ID, chuyển CSV | 25/10, 10/12 và 11/12/2026 |
| 5 vùng hạn chế | OSM `landuse=military` | ODbL-1.0 | Polygon gốc; là **policy loại khỏi gợi ý**, không phải xác nhận pháp lý | 25/10/2026 |
| Ma trận 8464 cặp (drive) | OSRM trên dữ liệu OSM | ODbL (dẫn xuất) | Cache CSV, tool chỉ đọc cache | 12/12/2026 |
| Ảnh 54 POI và 1 ảnh đầu trang | Wikimedia Commons (54 ảnh); Bảo tàng Hồ Chí Minh (1 ảnh, xin phép) | CC0 / PD / CC BY / CC BY-SA theo từng ảnh; 1 ảnh theo phép của bảo tàng | Hiển thị kèm tác giả + giấy phép (`poi_images.csv`) | 09/11 đến 11/12/2026 |
| Giá vé Đại Nội 200.000, lăng Tự Đức/Khải Định 150.000 | Tuổi Trẻ 15/08/2025 + Báo Văn hoá 27/12/2025 (NQ 55/2025 giữ nguyên mức từng điểm) | Trích dữ kiện | Giá vé người lớn | 25/10/2026 |
| Giá vé Bảo tàng Cổ vật 50.000; Điện Thái Hoà gồm trong vé Đại Nội (0đ để không tính 2 lần; tag `included_in:hue-dai-noi` → UI/verify ghi "Đã gồm vé Đại Nội", không ghi "Miễn phí") | NQ 22/2022/NQ-HĐND (vbpl.vn) + Báo Văn hoá 27/12/2025 | Văn bản QPPL, trích dữ kiện | Giá vé người lớn | 28/11/2026 |
| Bảo tàng Hồ Chí Minh miễn phí; Bảo tàng Mỹ thuật Huế (Điềm Phùng Thị) 30.000 | Cổng TTĐT TP Huế, mục Hue Museums (cập nhật 06/09/2023) | Trích dữ kiện | Giá vé người lớn | 28/11/2026 |
| Chùa Thiên Mụ miễn phí | Lonely Planet | Trích dữ kiện | 0đ (UI hiện "Miễn phí") | 28/11/2026 |
| Giờ chùa Diệu Đế `Mo-Su 08:00-18:00` | VinWonders 8h–18h | Trích dữ kiện | Nguồn du lịch, độ tin cậy thấp hơn nguồn nhà nước | 29/11/2026 |
| Giờ chùa Thiên Mụ `Mo-Su 08:00-18:00` | Giao của 7 nguồn du lịch (8h/6h/5h mở – 18h đóng); **không có thông báo chính thức** | Trích dữ kiện | Khung mọi nguồn đều cho là mở; ghi rõ độ tin cậy thấp hơn nguồn nhà nước | 28/11/2026 |
| Trường Quốc Học miễn phí | VTC News 31/08/2026 | Trích dữ kiện | 0đ | 28/11/2026 |
| Làng hương Thủy Xuân miễn phí | VnExpress (làng không thu phí tham quan) | Trích dữ kiện | 0đ | 28/11/2026 |
| Chùa Báo Quốc miễn phí | vietnamtourism.com (hướng dẫn du lịch, không phải thông báo của chùa) | Trích dữ kiện | 0đ, độ tin cậy thấp hơn nguồn nhà nước | 28/11/2026 |
| Giờ Đại Nội, Điện Thái Hoà, lăng Tự Đức, lăng Khải Định, Bảo tàng Cổ vật: `Mo-Su 07:00-17:00` | Trung tâm BTDT Cố đô Huế, mục "Thời gian mở/đóng cửa" (TB 554/TB-BTDT): hè 6h30–17h30, đông 7h00–17h00 | Trích dữ kiện | Ghi khung 07:00–17:00 vì đúng cả 2 mùa (parser chưa hỗ trợ giờ theo mùa) | 28/11/2026 |
| Giờ Bảo tàng Hồ Chí Minh: `Tu-Su 08:00-11:30, 13:00-17:00` (nghỉ thứ Hai) | bthcm.hue.gov.vn (trang chính thức) | Trích dữ kiện | 2 trang của bảo tàng ghi sáng 07:30 và 08:00 → lấy 08:00 (chặt hơn) | 28/11/2026 |
| Giờ Điềm Phùng Thị: sửa cú pháp `Tu-Su 07:30-11:30, 13:30-17:00` | OSM way 118540998 | ODbL-1.0 | Giữ giờ gốc; bản cũ dùng `;` khiến ca chiều áp cho mọi ngày, mất ca sáng | 28/11/2026 |
| `is_outdoor` (8 điểm) | UNESCO WHC 678 (diện tích từng thành phần, hồ sơ ICOMOS 1992), Cổng TTĐT TP Huế (bảo tàng), Tuổi Trẻ (cầu ngói) | Trích dữ kiện | 1 = Đại Nội, 2 lăng, Thiên Mụ, cầu ngói; 0 = 3 bảo tàng | 28/11/2026 |
| `walking_level = high` lăng Khải Định | Báo Kiến Thức (127 bậc cấp) | Trích dữ kiện | Validator chặn với trẻ < 7 tuổi / ghi chú đi lại | 28/11/2026 |
| Tag `riverside` cầu ngói Thanh Toàn | Tuổi Trẻ 22/02/2024 (cầu bắc qua sông Như Ý) | Trích dữ kiện | Rule mùa lũ của validator | 28/11/2026 |
| 27 điểm tham quan W12 (giờ, vé, thời lượng, ngoài trời, mức đi bộ) | NQ 55/2025/NQ-HĐND, NQ 22/2022, trang các đơn vị quản lý, trang du lịch; chi tiết ở `docs/internal/P2_W12_HANDOFF.md` | Trích dữ kiện | 8 điểm thu phí, còn lại 0đ có nguồn; giờ ghi khung chung cả 2 mùa | 11/12/2026 |
| Quốc Tử Giám đang trùng tu: `opening_hours = off` | Báo Văn hóa | Trích dữ kiện | Validator coi là đóng cửa mọi ngày nên planner không xếp | 12/12/2026 |
| Cầu ngói Thanh Toàn miễn phí | Jungle Boss Tours | Trích dữ kiện | 0đ, độ tin cậy thấp hơn nguồn nhà nước | 12/12/2026 |
| Giờ Lạc Thiện `10:00-21:30`, Quán Hạnh `09:00-21:00`, Chay Thanh Liễu `07:00-20:00` | Mia.vn (2 quán), VinWonders | Trích dữ kiện | Nguồn du lịch; giá món vẫn để trống | 12/12/2026 |
| Tháng mùa lũ 9–12 | QĐ 3279/QĐ-UBND (hue.gov.vn) | Văn bản hành chính | `HUE_FLOOD_MONTHS` trong validator | 09/11/2026 |

URL đầy đủ của từng dòng: `data/sources_licenses.csv` (cột `record_id = <poi_id>#<trường>`).
Script nhập lại được: `python -m scripts.apply_verified_data_2811` (idempotent, tự cập nhật SHA-256 trong manifest).

## 4.3 Vùng hạn chế lấy từ đâu

5 polygon `landuse=military` của OpenStreetMap (ODbL), lấy qua Overpass ngày 25/10/2026
(`timestamp_osm_base = 2026-06-01`). Tool `check_restricted_area` chỉ kiểm **điểm POI**, không kiểm toàn tuyến đường,
và kết quả ghi rõ "policy loại khỏi gợi ý, không phải xác nhận pháp lý". Eval UC-06 dùng thêm 1 POI **hư cấu**
(`evals/fixtures/uc06_restricted_poi.sql`) đặt trong 1 polygon để kiểm reviewer safety; POI này chỉ nạp vào DB tạm.

## 4.4 Chưa nhập (cố ý để NULL) và lý do

| Dữ liệu | Lý do |
|---|---|
| Giờ chùa Báo Quốc, cầu ngói, làng Thủy Xuân, 2 nhà thờ Phủ Cam và Dòng Chúa Cứu Thế | Báo Quốc: nguồn chỉ ghi "cả ngày"; cầu ngói và làng hương là không gian mở; 2 nhà thờ chỉ công bố giờ lễ |
| Giá chùa Diệu Đế, Làng cổ Phước Tích | Diệu Đế: không nguồn nào ghi rõ giá/miễn phí; Phước Tích: các nguồn lệch nhau (0 / 30.000 / 50.000đ) |
| Quốc Tử Giám | **Đang hạ giải trùng tu** (Báo Văn hoá 25/04/2026, dự án > 108 tỉ, Bảo tàng Lịch sử đã dời đi đầu 2025). Đề nghị nhóm cân nhắc loại khỏi gợi ý hoặc gắn cảnh báo — cần P1 quyết (đổi schema/tag) |
| Viện Cơ Mật – Tam Toà | Trụ sở Trung tâm BTDT; tin 15/12/2025 chỉ nói *dự kiến* mở miễn phí làm không gian sáng tạo; có tổ chức triển lãm theo đợt. Chưa có giờ/giá cố định |
| Giờ, giá Trường Quốc Học | Trường đang dạy; VTC chỉ nói miễn phí, không có giờ cho khách |
| Giá ăn trung bình 30 quán | Không có menu chính thức/bài báo ghi giá còn hiệu lực; giá Google, Foody, review không dùng |
| Giá phòng 20 chỗ ở | Đổi theo ngày/mùa, cần trang chính thức + ngày xem; **schema chưa có cột giá phòng/đêm** (`ticket_price_vnd` bị nhân theo số người) → chờ P1/P2 thống nhất cột mới |
| `avg_visit_minutes` của 16 điểm tham quan | Chỉ có blog/hướng dẫn ước lượng, không đủ tin cậy |
| Ảnh của 40 POI (22 quán ăn, 17 chỗ ở, Cửa Đông Ba) | Commons không có ảnh đúng chỗ, UI hiện ô "chưa có ảnh"; muốn có thì nhóm tự chụp |
| Vé liên tuyến (Đại Nội + 2/3 lăng 420.000; 4 điểm 530.000; tuyến toàn bộ 600.000 từ 2026) | Đã có nguồn (NQ 22/2022, Báo Văn hoá 27/12/2025) nhưng **schema chưa có bảng vé liên tuyến**; planner đang cộng vé lẻ → tổng có thể cao hơn thực tế. Đề xuất ghi chú trong lịch trình |

## 4.5 Lưu ý khi trình bày cho người dùng

- Giá vé là **giá người lớn**; trẻ 7–12 tuổi giá thấp hơn, dưới 7 tuổi miễn phí (NQ 22/2022). Schema chưa tách giá
  trẻ em nên planner nhân giá người lớn cho cả đoàn (ước tính dư, an toàn cho ngân sách).
- Có ngày miễn phí cho công dân Việt Nam (Mùng 1 Tết, 26/3, 19/8, 2/9, 23/11 theo NQ 55/2025); dữ liệu không mô hình
  hoá ngày lễ.
- Giờ mở cửa ghi khung chung của Quần thể di tích; ngày lễ hội có thể thay đổi.
