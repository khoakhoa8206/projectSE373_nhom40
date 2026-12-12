# Checklist dữ liệu hiển thị trên web (12/12/2026)

92 địa điểm: 42 điểm tham quan, 30 quán ăn, 20 chỗ ở. Giá và giờ không có nguồn thì không đoán.
☑ đã có · ◐ có một phần · ☐ không có nguồn, web hiện câu thay thế ở mục 2 · — không cần.

## 1. Đã làm ngày 12/12

- 92/92 địa điểm có ảnh. Ảnh thật mới: Pilgrimage Village (Commons); 14 chỗ ở theo mục 3.
- Nơi chỉ có ảnh minh hoạ: web ghi rõ và có nút "Xem ảnh thật trên Google Maps". Không tải ảnh Google về.
- `data/destinations/hue/poi_details.csv`: giới thiệu ngắn, địa chỉ, giá tham khảo, hạng sao, số phòng, website. Mỗi dòng có nguồn riêng.
  File này chỉ để hiển thị, agent và validator không đọc.
- Giờ mở cửa có nguồn cho thêm 10 quán ăn và 4 điểm tham quan.
- `run.py` nạp lại dữ liệu mỗi lần khởi động, gỡ luôn địa điểm không còn trong bộ dữ liệu (trừ nơi chuyến đi cũ đang dùng).

## 2. Nhóm đã chốt cho phần không có nguồn

- ☑ Gỡ hẳn Di Nhiên Trà Thất (đã chuyển đi) và Quán Chay Thanh Liễu (OpenStreetMap gỡ ngày 22/11/2026).
- ☑ Giờ mở cửa thiếu (10 nơi): web hiện "09:00-22:00 (giờ mặc định, chưa xác minh)". Riêng Viện Cơ Mật hiện "Chưa công bố giờ mở cửa" kèm lưu ý có nguồn. Trong `poi.csv` vẫn để trống, agent vẫn gắn nhãn chưa xác minh.
  Gồm Cầu ngói Thanh Toàn, Viện Cơ Mật - Tam Toà, Nhà thờ Dòng Chúa Cứu Thế, Dì Gái Bún Bò Huế, Bún bò Huế Kim Đồng, Cà phê Chè nóng 5km/h, Hương Cơm Hến, Cơm hến 05 Hàn Mặc Tử, Quán Chay Tinh, My Chay.
- ☑ Giá phòng: cả 20 chỗ ở ghi "Xem giá phòng tại trang của chỗ ở hoặc trang đặt phòng", kèm dòng web không có chức năng đặt phòng.
- ☑ Giá món: quán có nguồn thì hiện giá tham khảo; 9 quán không có nguồn ghi "Xem giá trực tiếp tại quán".
- ☑ Số nhà: nơi không có nguồn (8) thì không hiện dòng địa chỉ.
- ☑ Giới thiệu: nơi không có nguồn thì không hiện mục này.

## 3. Còn lại

- ☐ Bảo tàng Hồ Chí Minh: lưu email cho phép dùng ảnh vào hồ sơ nhóm.
- ☐ 14 ảnh chỗ ở (12–13/12/2026) do thành viên sưu tầm trên mạng, chưa rõ tác giả, chưa xin phép: xin phép chỗ ở hoặc thay bằng ảnh tự chụp. Trong `poi_images.csv` ghi `Unlicensed`, web ghi rõ dưới ảnh.
- ☐ Còn 2 chỗ ở dùng ảnh minh hoạ: Nhà Nghỉ Hoàng, Ibiza Guest House.

## 4. Từng địa điểm

### Điểm tham quan (42)

| Tên | Ảnh | Giới thiệu | Giờ mở cửa | Giá |
|---|---|---|---|---|
| Chùa Thiên Mụ | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Đại Nội Huế | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Tự Đức | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Khải Định | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Bảo tàng Hồ Chí Minh | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Bảo tàng Cổ vật Cung đình Huế | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Trung tâm Nghệ thuật Điềm Phùng Thị | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chùa Báo Quốc | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chùa Diệu Đế | ☑ ảnh thật | ☑ | ☑ | ☑ tham khảo |
| Cầu ngói Thanh Toàn | ☑ ảnh thật | ☑ | ☐ | ☑ |
| Viện Cơ Mật - Tam Toà | ☑ ảnh thật | ☑ | ☐ | ☑ |
| Làng hương Thủy Xuân | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Trường Quốc Học Huế | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Quốc Tử Giám | ☑ ảnh thật | ☑ | ☑ | ☐ |
| Điện Thái Hòa | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Cầu Trường Tiền | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chợ Đông Ba | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chùa Từ Đàm | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Minh Mạng | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Cung An Định | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Thiệu Trị | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Đồng Khánh | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Dục Đức | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Hổ Quyền | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Điện Hòn Chén | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Văn Thánh (Văn Miếu Huế) | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Hồ Tịnh Tâm | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chùa Từ Hiếu | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Chùa Huyền Không Sơn Thượng | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Nhà thờ Phủ Cam | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Đồi Vọng Cảnh | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Phá Tam Giang | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Làng cổ Phước Tích | ☑ ảnh thật | ☑ | ☑ | ☑ tham khảo |
| Kỳ Đài | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Đàn Nam Giao | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Lăng Gia Long | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Kinh thành Huế (Cửa Đông Ba) | ◐ minh hoạ | ☑ | ☑ | ☑ |
| Đi thuyền sông Hương (bến Tòa Khâm) | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Nhà thờ Dòng Chúa Cứu Thế | ☑ ảnh thật | ☑ | ☐ | ☑ |
| Phố đi bộ Nguyễn Đình Chiểu | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Vườn quốc gia Bạch Mã | ☑ ảnh thật | ☑ | ☑ | ☑ |
| Dải bãi biển Thuận An – Phú Thuận | ☑ ảnh thật | ☑ | ☑ | ☑ |

### Quán ăn (30)

| Tên | Ảnh | Giới thiệu | Địa chỉ | Giờ mở cửa | Giá |
|---|---|---|---|---|---|
| Quán Hạnh | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Madam Thu | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Lạc Thiện | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Lạc Thanh | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Cơm hến Hoa Đông | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Sân Mây Huế | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Loving Hut | ◐ minh hoạ | ☑ | ◐ không hiện | ☑ | ☐ |
| Quán chay Liên Hoa | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Spice Viet | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Dì Gái Bún Bò Huế | ◐ minh hoạ | ◐ bài về món | ◐ không hiện | ☐ | ☐ |
| Quán Cẩm - Bún Bò Huế | ◐ minh hoạ | ◐ bài về món | ☑ | ☑ | ☑ tham khảo |
| Bún bò bà Nga | ◐ minh hoạ | ◐ bài về món | ☑ | ☑ | ☑ tham khảo |
| Bún bò Huế Kim Đồng | ◐ minh hoạ | ◐ bài về món | ☑ | ☐ | ☑ tham khảo |
| Chè Cầm | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Chè Thanh | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Cà phê Chè nóng 5km/h | ◐ minh hoạ | ☑ | ☑ | ☐ | ☐ |
| Bánh Bèo Nậm Lọc Bà Đỏ | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Bánh Bèo O Thảo | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Bánh canh Nam Phổ Thúy | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Bánh canh cá lóc A Tài | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Nem lụi Ku Huế | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Nem lụi Ba Ty | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Hương Cơm Hến | ◐ minh hoạ | ◐ bài về món | ◐ không hiện | ☐ | ☐ |
| Cơm hến 05 Hàn Mặc Tử | ◐ minh hoạ | ◐ bài về món | ☑ | ☐ | ☐ |
| Cafe Muối | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Cà phê muối | ◐ minh hoạ | ☑ | ☑ | ☑ | ☐ |
| Ancient Hue Royal Gellery Cuisine | ◐ minh hoạ | ☑ | ☑ | ☑ | ☑ tham khảo |
| Bếp Thị | ◐ minh hoạ | ☑ | ☑ | ☑ | ☐ |
| Quán Chay Tinh | ◐ minh hoạ | ☑ | ◐ không hiện | ☐ | ☐ |
| My Chay | ◐ minh hoạ | ☑ | ◐ không hiện | ☐ | ☐ |

### Chỗ ở (20)

| Tên | Ảnh | Giới thiệu | Địa chỉ | Giờ mở cửa | Giá |
|---|---|---|---|---|---|
| Khách sạn Saigon Morin | ☑ ảnh thật | ☑ | ☑ | — | — tự tra |
| Khách sạn Indochine Palace | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| La Résidence Huế | ☑ ảnh thật | ☑ | ☑ | — | — tự tra |
| Khách sạn Silk Path Grand Huế | ☑ ảnh thật | ☑ | ☑ | — | — tự tra |
| Khách sạn Senna Huế | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Khách sạn Thai Binh 2 | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Khách sạn Hong Thien Ruby | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Khách sạn Tre Xanh | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | ☑ | — tự tra |
| Khách sạn Tran Ly | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Hue Backpackers | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Amy Hostel Hue | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Ibiza Guest House | ◐ minh hoạ | ☑ | ☑ | ☑ | — tự tra |
| MaiLy Hostel | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | ☑ | — tự tra |
| Ansora Homestay | ◐ ảnh thật, chưa xin phép | ☐ | ◐ không hiện | — | — tự tra |
| Sahi Homestay Retreat | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Hajime Homestay Huế | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Pilgrimage Village | ☑ ảnh thật | ☑ | ☑ | — | — tự tra |
| Huong Giang Hotel Resort & Spa | ◐ ảnh thật, chưa xin phép | ☑ | ☑ | — | — tự tra |
| Nhà Nghỉ Hoàng | ◐ minh hoạ | ☐ | ◐ không hiện | — | — tự tra |
| Khách sạn mini Hoa Cuc Xanh | ◐ ảnh thật, chưa xin phép | ☐ | ◐ không hiện | — | — tự tra |
