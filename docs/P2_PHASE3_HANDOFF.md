# P2 · Phase 3 handoff (28/11/2026) — đối chiếu `P2_EnnKhang_2811.md` + `du_lieu_can_tim.md`

Bản này ghi **đã làm gì, chạy kiểm thế nào, còn thiếu gì**. Trạng thái repo lúc rà: `main` = commit `33935d3`
(chưa có nhánh/PR nào của W10-P2-*, W11-P2-*). Toàn bộ test: **632 passed** (trước khi sửa: 484), không gọi LLM thật.

## 1. Bảng ticket

| Ticket | Trạng thái | Nhánh / commit | Việc còn lại của Khang |
|---|---|---|---|
| Sửa email commit | ⏳ Khang tự làm | – | Thêm 2 email vào GitHub → Settings → Emails; `git config --global user.email 24520748@gm.uit.edu.vn` |
| W10-P2-1 eval UC-02 LLM thật | ✅ case đủ / ⏳ chạy | – | `cases.jsonl` đã đủ 6 case đề (C02 1,5tr · C03 mưa lớn · C04 thứ Hai · C05 trẻ nhỏ relaxed · C06 timeout · C07/C10). Chỉ còn **chạy thật** và ghi số vào `evals/uc02/README.md` |
| W10-P2-2 vòng/độ trễ/token/chi phí | ✅ code / ⏳ số thật | `feat/W10-P2-2` | Sau khi chạy: `python -m scripts.uc02_metrics results/run1/uc02 --days 3` → dán vào `docs/uc-02.md` |
| W10-P2-3 ≥ 10 lịch trình lỗi UC-06 | ✅ (11 file, 14 lỗi) | `feat/W10-P2-3` | **Trễ hạn 21/11** → gửi P1 ngay |
| W10-P2-4 MCP server | ✅ | `feat/W10-P2-4-5` | Chụp ảnh MCP Inspector (`docs/uc-10.md`) |
| W10-P2-5 MCP client + `TOOLS_VIA_MCP` | ✅ code / ⏳ eval thật | `feat/W10-P2-4-5` (cùng commit với W10-P2-4) | PR ghi rõ đã sửa `default_tools()` trong `app.py` (file lead), **không** sửa `graph/loop.py`; chạy `python -m evals.run --uc UC-10` |
| W11-P2-1, W11-P2-4 cải tiến theo run #1 | ❌ chưa làm được | – | Repo chưa có `results/run1/` của UC-01/02 → chạy run1 trước, lấy case fail, mỗi điểm yếu 1 PR có bảng trước/sau |
| W11-P2-2 test CI chặn thiếu nguồn | ✅ + dữ liệu mới | `feat/W11-P2-2` | Mở lại trang hueworldheritage.org.vn trên trình duyệt để xác nhận (môi trường AI không tải trực tiếp được) |
| W11-P2-3 báo cáo nguồn dữ liệu | ✅ | `feat/W11-P2-3` | Đọc lại `report/ch_data.md` |
| W11-P2-5 trace mẫu + docs | ⏳ | – | Cần 1 run thật mỗi UC: `python scripts/export_trace.py <run_id> --uc UC-01` (và UC-02), mở file kiểm không có toạ độ/key |
| W11-P2-6 PWA Hồ sơ + Lịch trình | ✅ code / ⏳ ảnh | `feat/W11-P2-6` | `npm run build` đã pass; chụp 3 trạng thái (tải / lỗi API chết hoặc LLM timeout / rỗng) cho PR |
| W12-P2-1 báo cáo UC-01/02 | 📝 bản nháp | `feat/W12-P2-1-draft` | Điền mọi ô `⟨run2⟩` từ `results/run2/` |
| W12-P2-2 video 3 phút | ⏳ | – | Gửi P4 trước T4 02/12 |

## 1b. Ảnh trùng — ĐÃ SỬA (29/11)

3 cặp quán dùng chung ảnh đã được thay (ảnh Commons, giấy phép đọc từ metadata, thu nhỏ 800 px):
Lạc Thanh → `Nem lụi.jpg` (Charles Haynes, CC BY-SA 2.0); Sân Mây → `Saigon Vegetarian food.jpg` (Takeaway,
CC BY-SA 3.0); Chay Thanh Liễu → `Vegetarian Pho (5541416031).jpg` (Sistak, CC BY-SA 2.0).
`tests/test_poi_images_unique.py` chặn trùng về sau; `scripts/fix_duplicate_poi_images.py` dùng khi cần thay tiếp.

## 2. Dữ liệu đã bổ sung (du_lieu_can_tim.md)

Định dạng nhóm yêu cầu `poi_id · trường · giá trị · URL nguồn · ngày xem` — đã ghi thẳng vào
`data/sources_licenses.csv` (`record_id = <poi_id>#<trường>`), nhập bằng `python -m scripts.apply_verified_data_2811`.

| poi_id | trường | giá trị | nguồn (ngày xem 28/11/2026) |
|---|---|---|---|
| hue-dai-noi, hue-dien-thai-hoa, hue-lang-tu-duc, hue-lang-khai-dinh, hue-bao-tang-co-vat | opening_hours | `Mo-Su 07:00-17:00` | Trung tâm BTDT Cố đô Huế (hè 6h30–17h30, đông 7h00–17h00 → ghi khung đúng cả năm) |
| hue-bao-tang-ho-chi-minh | opening_hours | `Tu-Su 08:00-11:30, 13:00-17:00` | bthcm.hue.gov.vn (thay giá trị OSM cũ 08:00–16:45 mở cả thứ Hai) |
| hue-diem-phung-thi | opening_hours | `Tu-Su 07:30-11:30, 13:30-17:00` | OSM, **sửa lỗi cú pháp** (bản cũ làm mất ca sáng, mở cả thứ Hai) |
| hue-bao-tang-co-vat | ticket_price_vnd | 50000 | NQ 22/2022/NQ-HĐND (vbpl.vn), giữ nguyên theo NQ 55/2025 |
| hue-dien-thai-hoa | ticket_price_vnd + tag | 0 + `included_in:hue-dai-noi` → hiện "Đã gồm vé Đại Nội" | NQ 22/2022 |
| hue-diem-phung-thi | ticket_price_vnd | 30000 | hue.gov.vn mục Hue Museums (06/09/2023) |
| hue-bao-tang-ho-chi-minh | ticket_price_vnd | 0 | hue.gov.vn mục Hue Museums |
| hue-chua-thien-mu | ticket_price_vnd | 0 → UI hiện "Miễn phí" | Lonely Planet |
| hue-chua-thien-mu | opening_hours | `Mo-Su 08:00-18:00` | giao 7 nguồn du lịch (không có thông báo chính thức) |
| hue-chua-dieu-de | opening_hours | `Mo-Su 08:00-18:00` | VinWonders 8h–18h |
| hue-bia-quoc-hoc | ticket_price_vnd | 0 | VTC News 31/08/2026 |
| hue-lang-huong-thuy-xuan | ticket_price_vnd | 0 | VnExpress |
| hue-chua-bao-quoc | ticket_price_vnd | 0 | vietnamtourism.com (hướng dẫn du lịch) |
| 5 điểm ngoài trời / 3 bảo tàng | is_outdoor | 1 / 0 | UNESCO WHC 678, hue.gov.vn, Tuổi Trẻ |
| hue-lang-khai-dinh | walking_level | high (127 bậc) | Báo Kiến Thức |
| hue-cau-thanh-toan | tags | + `riverside` | Tuổi Trẻ (cầu bắc qua sông Như Ý) |

**Cố ý KHÔNG nhập** (blog mâu thuẫn / chưa có nguồn chính thức / schema chưa hỗ trợ): giờ Báo Quốc, Diệu Đế;
giá Diệu Đế, cầu ngói; giá 10 quán ăn; giá 5 khách sạn (chưa có cột giá phòng/đêm); vé liên tuyến
(có nguồn: 420k/530k/600k nhưng chưa có bảng); `avg_visit_minutes`; ảnh (P4). Chi tiết: `report/ch_data.md` mục 4.4.

⚠ **Cần báo nhóm**: Quốc Tử Giám đang **hạ giải trùng tu** (Báo Văn hoá 25/04/2026) — agent đang có thể gợi ý điểm này.
Đề xuất P1 thêm cảnh báo/loại khỏi gợi ý.

Kiểm dấu tiếng Việt: 30/30 `name_vi` có dấu đúng. Lưu ý nhỏ: "Tam Toà" (dấu kiểu cũ) và "Thái Hòa" (kiểu mới) cùng
tồn tại — không sai, nếu muốn thống nhất thì báo P1 (đổi tên hiển thị chỉ qua `NAMES` của `prepare_hue_data.py`).

## 3. File test/gold của người khác bị đổi do dữ liệu mới (ghi trong PR)

Dữ liệu mới làm đổi đáp án đúng, không phải sửa để test "xanh":
- `evals/uc11/cases.jsonl` (P4): uc11-003/006 dùng giờ Bảo tàng HCM mới; uc11-013/014/015 (nhóm "giá không có trong dữ
  liệu") chuyển sang POI vẫn NULL giá (cầu ngói Thanh Toàn, Quốc Tử Giám, Diệu Đế) vì Thiên Mụ/Bảo tàng Cổ vật nay đã có giá.
- `evals/fixtures/itineraries/01-hop-le.json`, `03-chua-co-nguon.json` (P4): 1 claim mỗi file `unverified → verified`.
- `tests/test_p2_bundle_integration.py` (P2): 27 → 21 POI chưa có giá; Thiên Mụ 0đ nên `has_unpriced_item = 0`.

## 4. Lệnh chạy lại trên máy (Windows PowerShell, trong thư mục repo)

```powershell
.venv\Scripts\activate
pip install -r requirements.txt            # thêm mcp==1.30.0
ruff check . ; pytest -q                   # kỳ vọng 632 passed
python -m scripts.apply_verified_data_2811  # idempotent, hash manifest tự cập nhật
python -m scripts.make_uc06_fixtures        # sinh lại 11 lịch trình lỗi UC-06
python -m agent.src.mcp.client --list       # 5 tool OK
cd web; npm ci; npm run build; cd ..

# ---- cần key thật trong .env (KHÔNG commit .env)
python -m evals.run --uc UC-02 --name run1
python -m scripts.uc02_metrics results/run1/uc02 --days 3
python -m evals.run --uc UC-10
python scripts/export_trace.py <run_id> --uc UC-02
```

## 5. Nhận xét

- Phần đáng lo nhất là **thời gian**: W10-P2-3 (P1 chờ) và MCP đã trễ hạn; nên push W10-P2-3 trước tiên.
- Hạn freeze CN 29/11: các ticket W11 cần **số thật** (run1/run2) — ưu tiên chạy `evals.run --name run1` tối nay.
- Dữ liệu giờ theo mùa: parser chưa hỗ trợ mùa nên ghi khung 07:00–17:00 (an toàn, không xếp sai giờ). Muốn đúng hơn
  (6h30–17h30 mùa hè) cần mở rộng `opening_hours.py` + scorer cùng lúc — việc riêng, hỏi P1.
- Vé trẻ em và vé liên tuyến chưa có trong schema → tổng chi phí là ước tính dư; đã ghi trong báo cáo.

## 6. Trước khi push: tránh conflict

```powershell
python -m scripts.precheck_push     # fetch, so với main, merge thử với main + nhánh đồng đội, ruff/pytest/build
```

Kết quả kiểm 29/11 23:50: `main` trên GitHub **chưa đổi** từ `33935d3` (gốc của các nhánh P2) → merge vào main **sạch**.
Xung đột chỉ có với nhánh **P4 chưa merge** `feat/W10-P4-6` (ảnh La Résidence + Thủy Xuân): `poi_images.csv`,
`data/manifest.md`, và `docs/ai_usage.md` (ai cũng thêm dòng cuối bảng). Cách giải khi merge sau P4:

1. `poi_images.csv`: giữ dòng của P2 (3 ảnh quán mới) **và** thêm 2 dòng mới của P4; bỏ dòng `hue-chay-thanh-lieu`
   cũ của P4 (ảnh Gỏi cuốn, đang trùng Loving Hut).
2. `docs/ai_usage.md`: giữ cả hai dòng.
3. `data/manifest.md`: giữ mô tả dòng `poi_images.csv` của P4, thêm "3 ảnh quán thay 2026-11-29 do trùng", rồi
   tính lại hash: `python -m scripts.apply_verified_data_2811` (hash poi.csv) và hash `poi_images.csv`
   (`python -c "import hashlib;print(hashlib.sha256(open('data/destinations/hue/poi_images.csv','rb').read().replace(b'\\r\\n',b'\\n')).hexdigest())"`).
4. `pytest -q` phải xanh (đã thử giải đúng cách trên: 632 passed).

**Push đề xuất: 1 nhánh `feat/P2-phase3` (chứa đủ 15 commit, mỗi commit ghi mã ticket) → 1 PR vào `main`.**
Các nhánh `feat/W1x-P2-*` riêng lẻ trỏ vào commit giữa chuỗi, KHÔNG có các sửa sau (giờ Thiên Mụ/Diệu Đế, ảnh trùng,
tách `price.ts` tránh xung đột với P4) → đừng push riêng nếu không rebase lại.

```powershell
git switch feat/P2-phase3
python -m scripts.precheck_push          # phải ra "push được"
git push -u origin feat/P2-phase3        # rồi mở PR trên GitHub, mô tả liệt kê ticket + mục 3 (file người khác bị sửa)
```

## 7. Cập nhật 30/11/2026 (rà thiếu sau khi chạy UI)
- Quốc Tử Giám: đang hạ giải để trùng tu (dự kiến xong cuối 2029, Báo Văn hóa) → thêm tag `closed_restoration` (có nguồn). **Agent chưa lọc theo tag này**: cần báo P1/P3 để không xếp POI vào lịch trình.
- Viện Cơ Mật (Tam Tòa): hiện là trụ sở làm việc của Trung tâm Bảo tồn, chỉ mở miễn phí cho không gian triển lãm/sự kiện; không có giờ/giá chính thức → giữ "chưa xác minh".
- Cầu ngói Thanh Toàn: chỉ 1 blog du lịch (Jungle Boss) ghi miễn phí, không có nguồn chính thức → KHÔNG nhập (case uc11-013 của người khác cũng đang dùng giá trống này).
- Giờ mở cửa Báo Quốc, cầu ngói, làng hương, Trường Quốc Học; giá và giờ quán/khách sạn: không có nguồn chính thức, giữ "chưa xác minh".

## 8. Quán ăn: giá ước tính + giờ (30/11/2026, Khang xem Google Maps tham khảo)

> **Đã rút lại ngày 12/12/2026 khi gộp.** Mọi giá trị ở mục 8 và giá khách sạn, giờ xem từ Google Maps ở mục 9 đã xoá khỏi dữ liệu
> và giao diện, vì điều khoản Google không cho trích và số chỉ là ước lượng. Giờ có nguồn khác: xem `report/ch_data.md` mục 4.2.

- Giá lưu bằng tag `price_est:<thấp>-<cao>` (VND/người) — **ước tính bậc giá, KHÔNG phải giá niêm yết**, không ghi vào `ticket_price_vnd` nên validator ngân sách/`cost_vnd` không bị ảnh hưởng. UI hiện "Ước tính … mỗi người" (web/src/price.ts `priceEstimate`, ui.tsx `priceText`). Không thêm cột/schema nên không đụng P1; nếu P1 muốn cột riêng thì đổi tag → cột.
- Nguồn trong sources_licenses.csv: `https://www.google.com/maps`, license "estimate (nhóm tự xem tham khảo, không sao chép dữ liệu Google)".
- Giờ mới (Mo-Su): Chay Thanh Liễu 07:00-20:00, Lạc Thanh 07:00-22:00, Lạc Thiện 09:00-21:00, Quán Hạnh 10:00-21:00, Spice Viet 11:00-22:00; Sân Mây chia ca (T5 07:00-21:00).
- Hoa Đông và Liên Hoa: giờ Maps trùng OSM, giữ nguyên.
- **Lệch cần nhóm quyết:** Madam Thu OSM 08:00-22:00 vs Maps 10:00-22:30. Giữ OSM vì case uc11-009 (người khác) dựa vào; nếu đổi theo Maps phải sửa case đó.
- Loving Hut: Maps không tìm thấy quán → giữ dữ liệu cũ (OSM), nên kiểm tra quán còn hoạt động không.
- Loving Hut (hue-loving-hut): thật ra là "Loving Hut - Món Chay", 128 An Dương Vương, P. An Cựu, TP Huế (còn gọi Nhà Hàng Chay Thiên Ý). Giờ nguồn không thống nhất (07:30-20:30 / 08:00-21:30) → ghi phần giao 08:00-20:30; giá ước tính dưới 100.000/người. Schema chưa có cột địa chỉ; tên hiển thị giữ "Loving Hut", P1 quyết có đổi tên/thêm cột địa chỉ không. Cần xác nhận lại với quán.

## 9. Đợt 30/11 (Khang cung cấp, chỉ tham khảo)
- Quốc Tử Giám: giữ ảnh, UI hiện "Tạm đóng cửa để trùng tu (dự kiến hoàn thành 2029)" (tag `closed_restoration`, hàm `hoursOf`). Agent vẫn chưa lọc POI này khỏi lịch trình → báo P1/P3.
- Miễn phí (1 nguồn tổng hợp, chưa có nguồn chính thức): chùa Diệu Đế, cầu ngói Thanh Toàn. Viện Cơ Mật miễn phí theo Báo Văn hóa (Trung tâm BTDT).
- Giờ mới: Báo Quốc 07:30-17:00 (dải 7:00-7:30 → 17:00-17:30, lấy phần giao), làng hương 07:00-18:00, cầu ngói 24/7, Viện Cơ Mật T2-T6 07:30-11:30, 13:30-17:00 (Khang trích Wikipedia, mình chưa mở được trang để kiểm; di tích là trụ sở Trung tâm BTDT nên nên xác nhận).
- Khách sạn: giờ 24/7 + giá đêm ước tính làm tròn (tag `price_est_night:`): Indochine 1,4–2,3 tr; La Résidence 4,1–6,9 tr; Saigon Morin 0,9–1,6 tr; Senna 1,1–1,8 tr; Silk Path 1,6–2,4 tr. Không phải giá niêm yết.
- **Sửa file người khác:** evals/uc11/cases.jsonl uc11-013 (cầu ngói → Quốc Tử Giám) và uc11-015 (Diệu Đế → Quán Hạnh) vì hai POI cũ đã có giá; scripts/make_uc06_fixtures.py bad_09 đổi Diệu Đế → Lạc Thanh (fixture sinh lại). Test đếm POI chưa giá = 16.

## 10. Ảnh Bảo tàng Hồ Chí Minh (30/11/2026)
- Thêm ảnh `hue-bao-tang-ho-chi-minh.jpg` (ảnh "Toàn cảnh Bảo tàng…" trên trang bthcm.hue.gov.vn). Khang báo đã xin phép bảo tàng (email bthcmtthue@gmail.com); **cần lưu lại phản hồi của bảo tàng làm bằng chứng** (chưa có trong repo). Cột `license` ghi "Permission …", `author` = tên bảo tàng.
- Test ảnh nới: ảnh `Permission` được dùng nguồn không phải Commons; ảnh khác vẫn bắt buộc nguồn Commons. Dòng ghi công trên trang chi tiết (Poi.tsx) chỉ ghi "Wikimedia Commons" khi nguồn thật là Commons.
- Chưa thêm: làng hương, Indochine, La Résidence, Senna (chưa có phép/giấy phép).
