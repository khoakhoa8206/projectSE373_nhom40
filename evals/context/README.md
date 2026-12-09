# Eval nén context hội thoại dài (W11-P3-4)

Kiểm phần nén context của W11-P3-3 (`agent/src/memory/compress.py`, gọi trong node intake của UC-01), theo nhận xét
Phase 2 của cô: trước đây chỉ có tóm tắt theo tầng ở UC-09, hội thoại dài thì danh sách tin nhắn cứ phình ra.

**Cách chạy một case:** nạp sẵn cả hội thoại (25 tin xen kẽ người dùng / trợ lý, tin cuối của người dùng) vào bảng
`messages` của 1 chuyến đi, có case lưu sẵn 1 TripProfile cũ, rồi chạy node `intake` **với ngưỡng mặc định**
`CONTEXT_BUDGET_TOKENS = 500` (không hạ ngưỡng riêng cho eval). Hội thoại vượt ngưỡng nên intake phải nén: giữ 6 tin
cuối, các tin cũ thành 1 tin tóm tắt, TripProfile đã lưu chép nguyên văn. Sau đó so TripProfile trích ra với giá trị
cuối cùng mong đợi. Mỗi case tốn 2 request (1 tóm tắt + 1 trích hồ sơ).

| Case | Tin | Token ước lượng | Thông tin chỉ nằm trong phần bị nén |
|---|---|---|---|
| `ctx-budget-change` | 25 | 712 | Ngân sách đổi 5 → **8 triệu** ở lượt 15; "chưa gồm khách sạn" ở lượt 7; thích ẩm thực ở lượt 3; đã lưu sẵn TripProfile cũ 5 triệu |
| `ctx-child-pace` | 25 | 610 | **Bé 6 tuổi** và **đi chậm** chỉ nói ở lượt 3; ngân sách 6 triệu không gồm phòng; ngày chốt ở lượt 21 |
| `ctx-people-dates-change` | 25 | 523 | 3 → **2 người** ở lượt 11; đổi ngày **11–13/12** ở lượt 19; ngân sách gồm cả khách sạn; lịch dày |

Test kiểm các cụm này có trong phần đầu và **không** có trong 6 tin cuối, nên chỉ đúng được khi tóm tắt giữ lại.

**Chấm (`scorer.py`, chỉ đọc DB):** pass khi run thành công, có ít nhất 1 lần nén thật (trace `context_compressed`,
số tin bị tóm tắt > 0, token sau < trước) và TripProfile cuối khớp mọi trường trong `expected`: route, ngày đi/về, số
người lớn, tuổi trẻ em, ngân sách, nhịp độ, ngân sách gồm / không gồm khoản nào, sở thích. Metrics ghi token trước/sau
(ước lượng, cùng thang), số tin trước/sau, tỉ lệ nén, số trường đúng. Số này dùng cho báo cáo phần K4.

```bash
python -m evals.run --uc context                                      # cần LLM_API_KEY; 6 request
python -m evals.context.summary results/context-<thời điểm> --write-readme
```

<!-- eval:start -->
Chạy lúc 2026-12-10 01:12: **3/3 case pass**.

- Ràng buộc cuối đúng: 27/27 trường; có nén: 3/3 case
- Token ước lượng sau / trước: trung bình 0.86

| Case | Kết quả | Tin trước → sau | Token trước → sau | Trường đúng | Lý do |
|---|---|---|---|---|---|
| `ctx-budget-change` | PASS | 25 → 7 | 712 → 671 | 9/9 | — |
| `ctx-child-pace` | PASS | 25 → 7 | 610 → 454 | 9/9 | — |
| `ctx-people-dates-change` | PASS | 25 → 7 | 523 → 467 | 9/9 | — |
<!-- eval:end -->
