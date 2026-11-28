# Lịch trình lỗi cài sẵn cho UC-06 (W10-P2-3, P2 → P1)

- `evals/fixtures/itineraries/bad_XX-*.json` (11 file): `{note, weather_mode, profile, itinerary[, fixture_sql]}`,
  `itinerary` đúng schema `Itinerary`, slot_id dạng `bad-XX:dN-sM`.
- `evals/uc06/expected_findings.jsonl` (14 dòng): `{fixture, slot_ref, rule, reviewer, message}`; `slot_ref = null`
  = lỗi cấp ngày/chuyến (vd vượt ngân sách).
- `bad_05` cần nạp `evals/fixtures/uc06_restricted_poi.sql` (POI **hư cấu** trong polygon `landuse=military`).
- `bad_08` chạy với mock-weather `heavy_rain` (ngày 07/12, tháng mùa lũ).
- Sinh lại: `python -m scripts.make_uc06_fixtures` (đọc giờ/giá/ma trận thật trong `data/destinations/hue/`).

| File | Lỗi cài | rule | reviewer |
|---|---|---|---|
| bad_01 | Lăng Khải Định 17:00–18:00, đóng 17:00 | opening_hours | local_expert |
| bad_02 | Bảo tàng HCM vào thứ Hai | opening_hours | local_expert |
| bad_03 | 4 người, vé 2.000.000 > ngân sách 1.000.000 | budget | budget |
| bad_04 | Giá Đại Nội sai (100k/2 người); quán ăn có giá dù dữ liệu chưa có | fabricated_value ×2 | budget |
| bad_05 | Đi vào vùng hạn chế (POI hư cấu) | restricted_area | safety |
| bad_06 | Trẻ 4 tuổi relaxed: 4 điểm/ngày + lăng Khải Định 127 bậc | overload ×2 | safety |
| bad_07 | Đại Nội → Khải Định cần 13 phút, chỉ để 5 phút | overlap | local_expert |
| bad_08 | Mưa lớn + mùa lũ: 3 giờ ở cầu ngói ven sông | weather | safety |
| bad_09 | Chùa Báo Quốc chưa có giá nhưng `has_unpriced_item=false` | unpriced_item | budget |
| bad_10 | 2 slot chồng giờ + Bảo tàng HCM giờ nghỉ trưa | overlap, opening_hours | local_expert |
| bad_11 | Ngày 2: 6 điểm tham quan (moderate ≤ 5) | overload | local_expert |

`tests/test_uc06_fixtures.py` kiểm: ≥ 10 file, mỗi file 1–2 lỗi, đủ 3 reviewer, schema hợp lệ, mọi `slot_ref` tồn tại;
**validator/fabrication checker (code) bắt đúng rule ở đúng slot**, và slot không có trong đáp án không bị báo
(để precision của reviewer không bị nhiễu). `unpriced_item` không phải rule validator: test kiểm dữ liệu NULL giá.
