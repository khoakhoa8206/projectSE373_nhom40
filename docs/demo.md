# Kịch bản chạy thử

Cài đặt và lệnh chạy: [README.md](../README.md). `python run.py --reset` tạo lại dữ liệu sạch trước buổi báo cáo.

**3 tài khoản hư cấu có sẵn dữ liệu** (tạo bằng planner giả, không tốn token): Nguyễn Thu Hà (chuyến 3 ngày đã duyệt, có nhật ký), Trần Quang
Minh (lịch đang chờ duyệt), Emma Carter (chuyến tiếng Anh). App không có nút đăng nhập cho 3 tài khoản này (chỉ dùng trong test và
eval), nên khi demo hãy đăng ký tài khoản mới ngay trên app.

## Demo trực tiếp (khoảng 5 phút)

1. *Hội thoại*: "Nhà mình 2 người lớn, một bé 6 tuổi muốn đi Huế, thích lịch sử với đồ ăn, đi thong thả". App hỏi lại ngày và ngân sách (UC-01).
2. Trả lời "Từ 26/12 đến 28/12/2026, khoảng 6 triệu. Nhất định phải có Đại Nội". Chờ 1–2 phút, các bước chạy hiện dần (UC-02).
3. Mở chuyến đi: bản đồ, nhãn "đã xác minh", tab *Review* (UC-06), *Kiểm chứng* (UC-11), *Trace*.
4. Ctrl+C ở terminal, chạy lại `python run.py`, tải lại trang, bấm *Duyệt*: chạy tiếp từ đúng chỗ dừng. Chọn sở thích để lưu (UC-07).
5. *Thuyết minh*: "Ngọ Môn được xây năm nào?", bấm vào trích dẫn (UC-03). Hỏi thêm "Tháp Eiffel cao bao nhiêu?" để thấy câu "ngoài kho".
6. *Kiểm chứng*: dán "Đại Nội mở cửa từ 5:00 đến 23:00, giá vé 50.000đ" để thấy hệ thống sửa theo nguồn (UC-11).
7. Tab *Nhật ký*: thêm chi tiêu, bấm *Tóm tắt cả chuyến* (UC-09). *Dashboard* và *Đánh giá* cho số liệu.

Dự phòng khi mạng chậm: dùng chuyến đã chạy sẵn, hoặc xem trace `traces/samples/uc-01/r-ab5375e8.jsonl`.
