# W12-P2-3: những gì còn thiếu, cần bổ sung

Cập nhật 11/12/2026, nhánh `feat/W12-P2-3`. Hiện có 57 POI (42 điểm tham quan, 10 quán ăn, 5 chỗ ở). Ticket yêu cầu 15 → 45 điểm tham quan: đã thêm 27, còn 3 điểm chưa thêm (mục 4).

Nguyên tắc chung: không có nguồn thì để trống, không điền số ước đoán và không lấy ảnh không rõ giấy phép.

## 1. Ảnh còn thiếu

| Điểm | Lý do chưa có | Cách bổ sung | Ai làm |
|---|---|---|---|
| Kinh thành Huế (Cửa Đông Ba) | Wikimedia Commons chưa có ảnh riêng Cửa Đông Ba (chỉ có tường thành, hào nước nói chung) | Tự chụp mặt tiền Cửa Đông Ba, khai tác giả CC BY | P2 / P3 |
| Làng hương Thủy Xuân | Ảnh Commons nằm ở nhánh `feat/W12-P1-5` của leader, chưa merge | Chờ leader merge | Leader |
| Trung tâm Nghệ thuật Điềm Phùng Thị | Như trên | Chờ leader merge | Leader |
| La Résidence Huế | Ảnh Commons duy nhất chỉ 448×173; nhánh W12-P1-5 của leader đã có ảnh | Dùng ảnh của leader sau khi merge | Leader / P4 |
| Khách sạn Indochine Palace | Commons và Openverse không có ảnh giấy phép mở | Tự chụp mặt tiền, khai tác giả CC BY | P4 |
| Khách sạn Senna Huế | Như trên | Tự chụp mặt tiền, khai tác giả CC BY | P4 |

Ảnh nào lấy tự động (ứng viên đầu tiên) đang ghi `illustrative=1` (chưa xác nhận đúng địa điểm). Cần mở từng ảnh trong web, đúng địa điểm thì chạy lại `--pick` để ghi `illustrative=0`.

## 2. Giá vé / giá còn thiếu

| Điểm | Lý do | Cách bổ sung |
|---|---|---|
| Làng cổ Phước Tích | Các nguồn lệch nhau (0 / 30.000 / 50.000 đ tuỳ cách vào), chưa có văn bản của UBND hoặc ban quản lý | Tìm nguồn chính thống rồi điền; đã ghi lý do trong `sources_licenses.csv` |
| Quốc Tử Giám | Đang trùng tu, chưa mở tham quan bình thường | Chờ mở lại |
| 10 quán ăn (Quán Hạnh, Madam Thu, Lạc Thiện, Lạc Thanh, Cơm hến Hoa Đông, Quán Chay Thanh Liễu, Sân Mây Huế, Loving Hut, Quán chay Liên Hoa, Spice Viet) | Thuộc ticket W12-P4-3 của P4 | P4 điền giá có nguồn |
| 5 khách sạn (Saigon Morin, Indochine Palace, La Résidence, Silk Path Grand, Senna) | Thuộc ticket W12-P4-3 của P4 | P4 điền giá có nguồn |

`check_destination` đang báo "Chưa có giá: 17" gồm hai điểm tham quan ở trên và 15 quán ăn, chỗ ở.

## 3. Giờ mở cửa / thời lượng còn thiếu

| Điểm | Lý do |
|---|---|
| Nhà thờ Phủ Cam | Nguồn chỉ có giờ lễ, không có giờ tham quan |
| Nhà thờ Dòng Chúa Cứu Thế | Như trên |
| Trường Quốc Học (cũ) | Chưa có nguồn giờ mở cửa |
| Quốc Tử Giám | Đang trùng tu |
| Kinh thành (thời lượng tham quan) | Chưa có nguồn cho `avg_visit_minutes` |

`check_destination` đang báo "Chưa có giờ mở cửa: 4" ứng với 4 điểm đầu.

## 4. Ba điểm chưa thêm vào dữ liệu

| Điểm | Lý do | Cần để thêm |
|---|---|---|
| Chùa Thuyền Tôn (Thiền Tôn) | OSM không có element, đã thử 4 cách viết tên | Link OSM hoặc toạ độ có nguồn |
| Nhà vườn An Hiên | OSM không có | Link OSM hoặc toạ độ có nguồn (đã có giá 35.000 đ, giờ 08:00-17:00) |
| Bảo tàng Lịch sử Thừa Thiên Huế | Bảo tàng đã rời Quốc Tử Giám, chưa có nơi tham quan mới | Chờ có địa điểm mới |

## 5. Việc khác cần nhóm quyết

- `hue-bia-quoc-hoc`: element OSM là đài tưởng niệm Quốc Học, trong khi tên, ảnh và bài của P3 là Trường Quốc Học. Cần chốt dùng đối tượng nào.
- Câu chú thích ảnh "Ảnh minh hoạ món Huế, không phải ảnh của quán" (`web/src/ui.tsx`, `web/src/pages/Poi.tsx`) đang hiện cho cả điểm tham quan có `illustrative=1`. Cần sửa câu cho đúng.
- P3 cần nối bài thuyết minh cho các điểm mới (ticket W12-P3-3).
- 43/900 chặng trong ma trận cũ lệch đúng 1 phút do OSRM công cộng dùng bản đồ mới. Đã sinh lại fixture `bad_08` (và các fixture UC-06 khác).

## 6. Việc P2 cũ còn dở

- Sửa UC-02: bỏ slot "Di chuyển" do LLM tự tạo, ưu tiên điểm ngoài trời vào ngày không mưa.
- Chạy `run2`, cập nhật báo cáo và PDF.
- Xuất trace mẫu (`export_trace.py`), ảnh MCP Inspector, video 3 phút.
