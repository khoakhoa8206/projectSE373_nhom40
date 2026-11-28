# Phân tích câu truy xuất sai · UC-03 (W10-P3-2)

Số liệu: lần đo **08/11/2026 18:07** (`python -m evals.uc03.recall`, file `results/uc03-recall-20261108-180753.json`),
model `paraphrase-multilingual-MiniLM-L12-v2`, 83 tài liệu · 387 chunk. Văn bản đem embed đã ghép
`"{tiêu đề} — {mục}\n{nội dung}"` từ W8-P3-2 (07/11), tức **0,708 là số sau khi đã ghép tiêu đề**.

**Recall@5 = 0,708**, Hit@5 = 0,722 trên 36 câu có gold; **11 câu** thiếu gold trong top-5 (bảng dưới). Lần đo 08/11
chỉ lưu điểm cosine của kết quả top-1; từ W10-P3-4 `recall.py` lưu điểm của cả 5 kết quả.

## 1. Mười một câu trượt

Ký hiệu: `vi→en` = hỏi tiếng Việt, đáp án chỉ có trong tài liệu tiếng Anh. Tên tài liệu bỏ tiền tố `hue-`.

| Câu | Nhóm | Câu hỏi | Gold thiếu | Top-5 thực tế (điểm top-1) |
|---|---|---|---|---|
| `qa-01` | vi→vi | Chùa Thiên Mụ được xây dựng năm nào và do ai cho xây? | chua-thien-mu-vi-01 §Khởi dựng và truyền thuyết | tu-cam-thanh-vi §Các công trình (0,686) · dien-kien-trung-vi §Xây dựng thời Khải Định · cuu-dinh-vi §Hiển Lâm Các · cuu-dinh-vi §Cửu Đỉnh · lang-khai-dinh-vi §Xây dựng |
| `qa-09` | vi→vi | Chùa Báo Quốc do ai dựng và vào năm nào? | chua-bao-quoc-vi-01 §Khởi dựng | tu-cam-thanh-vi §Các công trình (0,527) · kinh-thanh-vi §Xây dựng · chua-bao-quoc-vi §Thời các vua Nguyễn · dien-kien-trung-vi §Xây dựng thời Khải Định · cuu-dinh-vi §Cửu Đỉnh |
| `qa-17` | en→vi | When was Kiến Trung Palace rebuilt after it was destroyed? | dien-kien-trung-vi-01 §Bị phá hủy và xây dựng lại | dien-kien-trung-vi §Xây dựng thời Khải Định (0,749) · tu-cam-thanh-vi §Tàn phá và trùng tu · quoc-tu-giam-vi §Dời vào thành và đóng cửa · tu-cam-thanh-vi §Các công trình · quoc-tu-giam-en §Relocation and closure |
| `qa-21` | en→vi | What toppings are put on Huế bánh bèo? | banh-beo-vi-01 §Nhân phủ và nước chấm | bun-bo-hue-en §How it is served (0,728) · am-thuc-vi §Món nên thử · com-hen-vi §Thành phần · banh-beo-vi §Khác biệt vùng miền · com-hen-vi §Tổng quan |
| `qa-22` | en→vi | What is cơm hến usually served with? | com-hen-vi-01 §Cách ăn | com-hen-vi §Thành phần (0,577) · review-bodhi-leaf-kitchen-88-en §Cons · banh-beo-vi §Khác biệt vùng miền · bun-bo-hue-en §How it is served · review-song-huong-xanh-vi §Đánh giá của khách |
| `qa-23` | vi→en | Nhà điêu khắc Điềm Phùng Thị sinh năm nào và mất năm nào? | diem-phung-thi-en-01 §Overview | dien-kien-trung-vi §Xây dựng thời Khải Định (0,640) · cuu-dinh-vi §Cửu Đỉnh · lang-khai-dinh-vi §Xây dựng · chua-thien-mu-vi §Hiện vật đáng chú ý · chua-bao-quoc-vi §Thời các vua Nguyễn |
| `qa-24` | vi→en | “Bảy mô-đun” trong điêu khắc của Điềm Phùng Thị là gì? | diem-phung-thi-en-01 §The seven modules | lang-khai-dinh-vi §Cung Thiên Định (0,702) · cuu-dinh-vi §Cửu Đỉnh · chua-thien-mu-vi §Hiện vật đáng chú ý · ngo-mon-vi §Lầu Ngũ Phụng · review-thai-hoa-trai-nghiem-vi §Điểm cộng |
| `qa-25` | vi→en | Vườn quốc gia Bạch Mã được thành lập năm nào và rộng bao nhiêu? | vuon-quoc-gia-bach-ma-en-01 §Protection history, §Overview | ky-dai-vi §Phần đài (0,601) · tu-cam-thanh-vi §Các công trình · quoc-tu-giam-vi §Thời Minh Mạng và Tự Đức · dai-noi-vi §Xây dựng · kinh-thanh-vi §Xây dựng |
| `qa-26` | vi→en | Nước dùng bún bò Huế được nấu từ những gì? | bun-bo-hue-en-01 §Broth | am-thuc-vi §Bún bò Huế (0,817) · com-hen-vi §Cách ăn · com-hen-vi §Tổng quan · banh-beo-vi §Nhân phủ và nước chấm · am-thuc-vi §Món nên thử |
| `qa-29` | poi (Báo Quốc) | Giới thiệu ngắn về ngôi chùa này. | chua-bao-quoc-vi-01 §Tổng quan | chua-bao-quoc-en §Architecture (0,705) · chua-bao-quoc-vi §Kiến trúc · review-bao-quoc-morning-en §Pros · chua-bao-quoc-vi §Thời các vua Nguyễn · review-bao-quoc-morning-en §Cons |
| `qa-32` | so sánh | Lăng Tự Đức và lăng Khải Định, lăng nào được khởi công trước? | lang-khai-dinh-vi-01 §Xây dựng (lấy được 1/2 gold) | lang-tu-duc-vi §Bố cục (0,586) · lang-khai-dinh-vi §Lối vào · quan-the-di-tich-vi §Thành phần · lang-tu-duc-vi §Tổng quan ✓ · quoc-tu-giam-vi §Thời Minh Mạng và Tự Đức |

6/11 câu này cũng là 6 case fail của eval UC-03 với LLM thật ngày 09/11 (`qa-01`, `17`, `23`, `24`, `25`, `32`): đoạn
đúng không vào ngữ cảnh nên LLM trả câu “ngoài kho” thay vì bịa. Lỗi an toàn (không ảo giác) nhưng vẫn là câu trả lời
sai, `out_of_kb_ok` chỉ đạt 0,864.
