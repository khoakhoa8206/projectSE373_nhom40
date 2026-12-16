# Manifest dữ liệu Huế v1

Lập manifest: 09/11/2026.
Đây là kiểm kê dữ liệu đã có, không phải ngày thu thập lại hoặc khảo sát thực địa.

## Quy ước

- Đường dẫn trong các bảng tính từ `data/destinations/hue/`.
- CSV đếm bản ghi, không tính header.
- GeoJSON đếm Feature; snapshot đếm element; provenance là một object JSON.
- SHA256 tính trên byte sau khi chuyển CRLF thành LF, giữ nguyên mọi byte khác.
  Quy ước này tránh khác hash giữa checkout Windows và Linux.
- Ngày xác minh, ngày lấy nguồn và thời điểm bản đồ cập nhật là các khái niệm khác nhau.

## Danh mục

| File | Nguồn | Giấy phép/quyền sử dụng | Ngày lấy hoặc tính theo tài liệu hiện có | Số bản ghi | Script tạo |
|---|---|---|---|---|---|
| poi.csv | OSM, Wikivoyage; nguồn giá theo từng trường trong sources_licenses.csv | ODbL-1.0 và CC-BY-SA-4.0 theo từng dòng; giá là dữ kiện trích dẫn | 25/10/2026 theo data/README.md; verified_at 2026-10-25; 37 POI W12-P4-3 verified_at 2026-12-10; 27 POI W12-P2-3 verified_at 2026-12-11 | 88 POI: 42 attraction, 26 food, 20 lodging | scripts/prepare_hue_data.py, scripts/add_attractions_w12.py; giờ, giá, tag nhập tay có nguồn bằng scripts/apply_verified_data_2811.py; 12/12/2026 nhập tay thêm giờ của 10 quán ăn và 4 điểm tham quan, 13/12/2026 thêm giờ của Cơm hến 05 Hàn Mặc Tử |
| restricted_zones.geojson | Polygon OSM landuse=military | ODbL-1.0 | 25/10/2026 theo data/README.md; verified_at 2026-10-25 | 5 Feature | scripts/prepare_hue_data.py |
| osm_snapshot.json | Trích xuất tuyển chọn từ Overpass/OSM | ODbL-1.0 | 25/10/2026 theo data/README.md; 37 element W12-P4-3 tải 10/12/2026; 27 element W12-P2-3 tải 11/12/2026 | 95 element: 90 POI OSM và 5 vùng | scripts/prepare_hue_data.py, scripts/add_attractions_w12.py, từ dữ liệu Overpass tải trước |
| travel_matrix.csv | OSRM, routing trên dữ liệu OSM | ODbL-1.0, dữ liệu dẫn xuất OSM | computed_at 2026-12-12T07:35:42+00:00 | 7744 cặp có hướng, mode drive | scripts/build_travel_matrix.py |
| routing_provenance.json | Metadata lần lấy ma trận OSRM | Attribution OSM/OSRM; dữ liệu dẫn xuất OSM theo ODbL-1.0 | computed_at 2026-12-12T07:35:42+00:00 | 1 object; 88 sources, 88 destinations | scripts/build_travel_matrix.py |
| poi_images.csv | Wikimedia Commons, tác giả và link từng ảnh; 15 ảnh chỗ ở do thành viên sưu tầm trên mạng (12–13/12/2026) | CC0, Public domain, CC BY, CC BY-SA theo từng dòng; 15 ảnh chỗ ở ghi `Unlicensed`: chưa xin phép, dùng tạm cho đồ án | retrieved_at từ 2026-11-09 đến 2026-12-12 theo từng dòng | 89 dòng ảnh POI cho web/public/poi | Chọn thủ công và scripts/fetch_attraction_images_w12.py; illustrative=1 là ảnh minh hoạ, không chụp tại chính nơi đó (26 quán ăn, Nhà Nghỉ Hoàng, Kinh thành), giao diện ghi rõ; 12/12/2026 chọn tay thêm 40 ảnh và đã mở xem 19 ảnh điểm tham quan và đối chiếu tên, danh mục Commons |
| poi_details.csv | OSM, trang chính thức của quán/khách sạn, Vietnam Coracle, VinWonders, AEON Mall Huế, Vietnam Booking và các trang du lịch, Wikipedia tiếng Việt/Anh; nguồn theo từng dòng | Chỉ lấy dữ kiện, nhóm tự viết lại; dòng từ Wikipedia theo CC BY-SA 4.0, dòng từ OSM theo ODbL-1.0 | retrieved_at 2026-12-12 | 143 dòng: giới thiệu ngắn, địa chỉ, giá tham khảo, hạng sao, số phòng, website, lưu ý | Nhập tay; chỉ để hiển thị trên web, agent và validator không đọc |

Thời điểm routing trên tương ứng 14:35:42 ngày 12/12/2026 tại Việt Nam (dựng lại cho 94 POI sau khi gộp, 0 cặp thiếu).
12/12/2026 gỡ Di Nhiên Trà Thất (đã chuyển đi) và Quán Chay Thanh Liễu (OSM gỡ 22/11/2026): còn 92 POI, 8464 cặp (bỏ dòng của 2 quán, không gọi lại OSRM).
13/12/2026 gỡ Dì Gái Bún Bò Huế, Hương Cơm Hến, My Chay, Loving Hut (nhóm báo đã nghỉ, không xác minh được địa chỉ): còn 88 POI, 7744 cặp (bỏ dòng của 4 quán, không gọi lại OSRM).
Snapshot OSM có `timestamp_osm_base=2026-06-01T08:52:28Z` cho 31 element cũ; 37 element W12-P4-3 lấy từ
`https://z.overpass-api.de/api/interpreter` với `timestamp_osm_base=2026-12-10T16:02:33Z` (file chỉ giữ một `osm3s`, là của lần cũ);
không coi ngày tải là ngày bản đồ được cập nhật.

## SHA256 — chuẩn xuống dòng LF

| File | SHA256 |
|---|---|
| osm_snapshot.json | 53a6d8710fa77b6ebd63b8a22a0da724df200669ed4609146748b309cca6875e |
| poi_details.csv | 300d1e1ba5b777c82f7f93d712ddc97d5ea1dd3db0d79e714588e2f7326c364d |
| poi_images.csv | dc33490142736e07f81621fad74b717bc5b7aaa3f99d417743684a496c23a0ea |
| poi.csv | 13c73a52070f37e92fb039445b6cbe166b2348ba4a05105e86fe7887932d793b |
| restricted_zones.geojson | 80f84305249443df8e5c6ff7214a210db87e6360973d1be457b1e64300be5cbe |
| routing_provenance.json | ca699f43dfa5725694a5e4c62411d1c76e81502bf0d1cd55521869d0eca4e743 |
| travel_matrix.csv | 1c563fc409fbd7b8702c07567602c19fff6b9a3bf4d5bb5ed24704bb7b632ce0 |

## Nguồn và attribution

- © OpenStreetMap contributors:
  https://www.openstreetmap.org/copyright
- ODbL 1.0:
  https://opendatacommons.org/licenses/odbl/1-0/
- Overpass dùng trong lần thu thập:
  https://overpass.kumi.systems/api/interpreter
- Wikivoyage contributors, bản Hue đã lưu:
  https://en.wikivoyage.org/w/index.php?title=Hue&oldid=5384053
- CC BY-SA 4.0:
  https://creativecommons.org/licenses/by-sa/4.0/
- OSRM endpoint:
  https://router.project-osrm.org
- Nguồn từng POI, từng vùng và từng trường giá:
  `data/sources_licenses.csv`.

Giữ giấy phép/attribution theo từng nguồn, không tự gán một giấy phép
chung cho toàn bộ nội dung tổng hợp. Trích dẫn dữ kiện giá không đồng
nghĩa có quyền tái sử dụng toàn bài báo.

## Chất lượng và giới hạn

- Checker hiện báo 88 POI hợp lệ; 23 POI chưa có giờ (3 điểm tham quan, 3 quán ăn, 17 chỗ ở; web hiện giờ mặc định 09:00-22:00 kèm nhãn chưa xác minh, dữ liệu vẫn để trống), 49 POI chưa có giá
  (3 điểm tham quan, 26 quán ăn, 20 chỗ ở).
- Các giá chưa biết giữ NULL, không coi là miễn phí.
- Mọi giờ, giá nhập tay có dòng nguồn trong sources_licenses.csv; không dùng số liệu từ Google Maps hay Foody.
- Thiếu giá khiến tổng chi phí chuyến đi có thể chưa đầy đủ.
- Vùng quân sự lấy từ OSM là policy loại khỏi gợi ý,
  không phải xác nhận hạn chế pháp lý chính thức.
- Kiểm vùng hiện xét điểm POI, không chứng minh toàn tuyến tránh vùng.
- Ma trận chỉ có drive, không phải walk/bike, không có traffic realtime
  và không xác nhận vị trí cổng vào.

## Cache và tái tạo

`get_travel_time` đọc ma trận đã nạp vào DB từ travel_matrix.csv,
không gọi OSRM trong mỗi lượt demo. Phần tra thời gian di chuyển
hoạt động offline; điều này không có nghĩa toàn bộ app/LLM hoạt động offline.

Không chạy lại script thu thập chỉ để kiểm thử manifest.
prepare_hue_data.py hiện không tái tạo phần bổ sung thủ công:
chạy lại sẽ mất giờ, giá, nguồn theo trường và tag nhập tay.
Nếu chủ động tái tạo, phải bảo toàn các bổ sung có nguồn,
kiểm tra lại dữ liệu và cập nhật manifest/hash.

---

## Nguồn bổ sung cho W8-P2-2 · chính sách mùa lũ Huế

Đối chiếu: **09/11/2026**. Đây là nguồn chính sách lập lịch, không phải dự báo thời tiết hay lệnh cấm thực địa.

## Mùa lũ chính vụ

- Cơ quan: **UBND thành phố Huế**.
- Văn bản: **Quyết định 3279/QĐ-UBND ngày 06/10/2026**, phê duyệt Kế hoạch phòng, chống thiên tai
  thành phố Huế giai đoạn 2026–2030.
- [Quyết định ký số](https://hue.gov.vn/Portals/0/Uploads/VBPL/Nam2026/Thang10/00.00.H57-3279-QD-UBND-2026-PL2_signed.pdf).
- [Kế hoạch kèm theo](https://hue.gov.vn/Portals/0/Uploads/VBPL/Nam2026/Thang10/00.00.H57-3279-QD-UBND-2026-PL3_signed.pdf),
  trang đánh số **5**, mục hệ thống sông Hương: “lũ chính vụ tập trung từ tháng 9 đến tháng 12”.
- Tháng dùng trong code: **9, 10, 11, 12**. Đây là chính vụ, **không phải** khẳng định ngoài các tháng này không có lũ;
  văn bản cũng nêu lũ tiểu mãn tháng 5–6 và các đợt trái mùa.
- Quyền sử dụng: dẫn nguồn văn bản hành chính; không gán CC/ODbL cho văn bản, không phân phối lại toàn bộ PDF.

### Cách áp dụng trong rule `weather`

Ngày thuộc tháng chính vụ **và** dự báo hợp lệ cho ngày đó là `heavy_rain` (hoặc `precip_mm >= 50`,
giữ cách nhận diện mưa lớn có sẵn của nhóm) → báo vi phạm từng slot ở POI Huế có `is_outdoor=true`
hoặc tag `river` / `riverside` / `boat_trip`, kể cả slot ngắn hơn 120 phút.
Không suy tag từ tên điểm hoặc chuỗi `activity`. Tags lấy từ dữ liệu POI (list hoặc JSON trong DB).
Không có dự báo hoặc forecast anomalous/no_forecast → không suy ra thời tiết tốt hay mưa lớn từ tháng.

Ngoài chính vụ vẫn giữ rule cũ: mưa lớn và tổng ngoài trời/điểm tham quan chưa rõ outdoor >120 phút/ngày thì lỗi.
Ngưỡng 50 mm, 120 phút và quyết định loại slot là **policy dự án**, không phải ngưỡng do văn bản UBND quy định.
Không thay các rule overload, budget, overlap, opening_hours hay restricted_area đã có.

## Nguồn tag `riverside`

- POI: `hue-chua-thien-mu`.
- Nguồn: [Vietnam Tourism · Vietnam Highlights · ngày 7](https://vietnam.travel/plan-your-trip/recommended-trip/vietnam-highlights/).
  Mô tả Thiên Mụ là “pagoda overlooking the Perfume River”.
- Tag `riverside` là nhãn tuyển chọn thận trọng từ vị trí ven sông trong nguồn; không khẳng định POI đang ngập,
  không xác nhận mọi khu vực của chùa đều ngoài trời và không tạo hoạt động đi thuyền mới.
- Lưu nguồn theo trường tại `sources_licenses.csv`, record `hue-chua-thien-mu#tags`, verified_at `2026-11-09`.
  Chỉ trích dữ kiện vị trí, không sao chép bài/ảnh hoặc nhận định có giấy phép mở.
- Giữ nguyên source_url/license/verified_at của bản ghi gốc vì các trường khác vẫn lấy từ nguồn cũ.
  Không sửa giá, giờ, tọa độ hay ma trận tuyến.

## Ghi chú bản bàn giao tổng hợp

Bản xuất này ghép kiểm kê W8-P2-3 với nguồn policy W8-P2-2, giữ cả hai nội dung. Hash poi.csv đã cập nhật sau tag riverside; bốn file còn lại giữ nguyên byte gốc. Không merge/reset/sửa các nhánh Git nguồn và không chạy lại script chuẩn bị dữ liệu.
