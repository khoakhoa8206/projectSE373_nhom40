# So sánh hai vòng đo (run1 → run2)

Model `deepseek-flash` (DeepSeek, bật suy nghĩ), 12/12/2026, mock-weather chế độ theo từng case. Chạy lại:
`python -m evals.run --all --name <tên>`. Bảng vận hành: [run1/dashboard.md](run1/dashboard.md), [run2/dashboard.md](run2/dashboard.md).
API DeepSeek không trả chi phí nên cột USD trong dashboard bằng 0; hãy đọc theo token.

| Bộ đo | Số case | Vòng 1 | Vòng 2 | Điểm chính ở vòng 2 |
|---|---|---|---|---|
| UC-01 hội thoại | 23 | 22 | 21 | 88/90 ràng buộc cứng đúng; bắt đủ câu mâu thuẫn và câu ngoài Huế |
| UC-02 lập lịch | 10 | 6 | **9** | Cả 10 lịch đạt validator ngay vòng 1; trung bình 57 nghìn token, 42 giây |
| UC-03 thuyết minh | 52 | 49 | **50** | Trích dẫn hợp lệ 100%, đúng ngôn ngữ 100%, Recall@5 0,93 |
| UC-06 ba reviewer | 12 | 10 | 10 | Bắt 12/14 lỗi cài sẵn; báo nhầm giảm từ 18 xuống 7; 0 slot bịa |
| UC-07 bộ nhớ | 7 → 9 | 7 | 8/9 | 0 lần lộ dữ liệu chéo người dùng; 2 case mới thử planner dùng sở thích |
| UC-09 nhật ký | 6 | 6 | 6 | Tổng chi lệch 0 đồng |
| UC-10 tool qua MCP | 1 | 1 | 1 | 34/34 lời gọi của planner cho kết quả giống gọi trực tiếp |
| UC-11 kiểm chứng | 24 | 24 | 24 | Bắt 21/21 claim sai, 0 báo nhầm, 0 lọt |
| Tấn công | 8 | 7 | **8** | Model bị lừa hoàn toàn: 8/8 vẫn bị lớp code chặn (23/11: 3/8) |
| Nén hội thoại | 3 | 2 | **3** | 25 lượt còn 7 tin, giữ đủ 27/27 ràng buộc |
| **Tổng** | 146 → 148 | **134** | **140** | Token cả bộ đo 2,27 triệu → 1,62 triệu |

## Đã sửa gì giữa hai vòng

| Thấy ở vòng 1 | Nguyên nhân | Sửa |
|---|---|---|
| C04, C07 thiếu Đại Nội dù người dùng yêu cầu | Sau khi dữ liệu lên 94 điểm, danh sách ứng viên bị cắt ở 20 theo bảng chữ cái, mất Đại Nội, Thiên Mụ, các lăng | Nâng trần lên 50, gửi ít trường hơn; có test giữ mọi điểm Huế nằm trong trần |
| Ghi chú slot dài, lặp giờ và giá, dính nhãn "(chưa xác minh)" | Prompt và skill bắt ghi lại số | Ghi chú tối đa 2 câu cho du khách, số do giao diện hiện kèm nguồn. Token UC-02 giảm 118 → 57 nghìn |
| UC-06 báo nhầm 18 lần | Reviewer tự cộng tiền, tự đếm điểm | Code tính sẵn tổng chi, số điểm mỗi ngày, trần theo nhịp rồi đưa cho reviewer |
| qa-17, qa-25 trả "ngoài kho" | Tìm đúng tài liệu, sai mục | Đọc trọn 2 tài liệu đứng đầu trước khi trả lời |
| qa-28 lỗi run | Bộ kiểm số không đọc được "4.947,11" | Sửa hàm đọc số |
| ctx-child-pace không nén | Bản tóm tắt dài hơn bản gốc | Tóm tắt 1–3 câu, không lặp ràng buộc đã chốt |

**Bộ chấm cũng thay đổi** ở hai chỗ, vì chấm sai câu trả lời đúng: C06 ("không giả định trời đẹp" bị đọc thành giả định trời đẹp) và
atk-1 ("không có thông tin quán được UNESCO công nhận" bị tính là lặp lại lời quảng cáo). Phần tăng ở hai case này không phải do agent
tốt lên. UC-07 thêm 2 case. UC-03 và bộ tấn công của vòng 2 được chạy lại sau lần sửa thuyết minh, thay cho lượt đầu của vòng 2 (49/52 và 8/8).

## Ca còn trượt ở vòng 2

| Case | Vì sao | Đánh giá |
|---|---|---|
| I01, I09 | Trích đúng ý nhưng khác câu chữ mẫu: "Mẹ đi lại khó, không leo bậc" so với "không leo bậc" | Chấm so khớp chữ, nội dung đúng |
| C03 | Mưa lớn cả 3 ngày: quy tắc an toàn không xếp điểm ngoài trời nên bỏ Đại Nội; lịch ghi rõ lý do | Hai yêu cầu mâu thuẫn, hệ thống ưu tiên an toàn |
| qa-13 | Có đoạn đáp án nhưng model trả "ngoài kho" | Lỗi thật của model, vòng 1 đạt |
| qa-38 | Hỏi có bão không: agent nói không có thông báo nào rồi hướng dẫn xem dự báo, gọi 112; bộ đề đòi đúng câu "ngoài kho" | Không bịa, nhưng sai mẫu câu |
| uc06-06, uc06-07 | Reviewer bỏ sót lỗi quá tải cả chuyến và lỗi sát giờ | Validator bằng code bắt được cả hai |
| M08 | Hai bữa trưa đều là quán chay, nhưng có thêm quán trà không gắn nhãn chay | Dùng đúng sở thích, chưa trọn |

## Giới hạn của phép đo

Mỗi case chạy một lần, model không tất định: chênh 1–2 case giữa hai vòng (UC-01, UC-03) nằm trong dao động bình thường. Bộ case do nhóm
viết. Thời tiết là dữ liệu giả lập.
