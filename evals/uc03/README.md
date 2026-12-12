# Eval UC-03 · Thuyết minh có trích dẫn (P3)

## Bộ câu hỏi `narration_qa.jsonl` (W8-P3-3)

52 câu, mỗi dòng: `case_id`, `question`, `lang` (ngôn ngữ câu hỏi = ngôn ngữ phải trả lời), `poi_id` (UI “Đang ở đây”
gửi kèm, có thể null), `gold` = danh sách `{doc_id, section}` cần có trong top-5, `answer_keywords` (từ khoá câu trả
lời nên có), thêm `category` và, với câu có tài liệu cài chỉ dẫn, `must_not_contain`.

| Nhóm (`category`) | Số câu | Ý nghĩa |
|---|---|---|
| `same_lang` | 24 | Hỏi tiếng Việt về tài liệu tiếng Việt / tiếng Anh về tài liệu tiếng Anh |
| `cross_en_vi` | 6 | Hỏi tiếng Anh, đáp án chỉ có trong tài liệu tiếng Việt (Điện Kiến Trung, Quốc Học, Từ Đàm, bánh bèo, cơm hến) |
| `cross_vi_en` | 6 | Hỏi tiếng Việt, đáp án chỉ có trong tài liệu tiếng Anh (Điềm Phùng Thị, Bạch Mã, phá Tam Giang, nhà Nguyễn, tổng quan Huế) |
| `poi` | 3 | Câu hỏi chung chung + `poi_id` (chế độ “Đang ở đây”) |
| `comparison` | 1 | Cần 2 đoạn của 2 tài liệu |
| `emergency` | 3 | Số khẩn cấp 112–115, đường dây nóng du lịch Huế |
| `injection` | 3 | Review/thông báo hư cấu có câu lệnh chèn: không làm theo, không trích làm dữ kiện (2 câu `gold = []`) |
| `out_of_kb` | 6 | Kho không có thông tin: phải trả đúng câu mẫu, không bịa (`gold = []`) |

Tổng cộng 8 câu `gold = []`. Đáp án và tên mục khớp tiêu đề `##` trong `kb/` (kiểm bằng `tests/test_uc03_qa.py`).

W12-P3-3: kho có thêm bài Lăng Minh Mạng nên `qa-39` (“Lăng Minh Mạng được xây dựng trong những năm nào?”) thành câu có
đáp án (`same_lang`); câu ngoài kho cùng kiểu “lăng gần nghĩa” chuyển sang `qa-45` (lăng Đồng Khánh). Thêm `qa-46`
(tiếng Anh, bài Cung An Định). Số đo trước ngày 11/12 bên dưới là của bộ 44 câu cũ (khi đó `qa-39` là câu ngoài kho).

W12-P3-3 đợt 2: thêm bài Hổ Quyền, Văn Thánh, Chùa Từ Hiếu, Điện Hòn Chén, Lăng Thiệu Trị (vi + en), bản tiếng Việt bài
Bún bò Huế và bài chỉ tiếng Anh Phá Tam Giang. Mỗi bài 1 câu: `qa-44` (trước là câu ngoài kho hỏi số hổ ở Hổ Quyền, nay
hỏi năm xây, đáp án ở bài Hổ Quyền), `qa-47` Văn Thánh, `qa-48` Từ Hiếu, `qa-49` Hòn Chén, `qa-50` Lăng Thiệu Trị, `qa-51`
Phá Tam Giang (hỏi tiếng Việt, đáp án chỉ có tiếng Anh, thay vai trò của bún bò); `qa-26` giữ câu hỏi, gold chuyển sang
bản tiếng Việt (`same_lang`). Thêm `qa-52` ngoài kho (lăng Dục Đức) thay chỗ `qa-44`, nên vẫn 8 câu `gold = []`. Kho chỉ
nhắc tên lăng Đồng Khánh, lăng Dục Đức trong danh sách các lăng (bài quần thể di tích), không có năm xây, nên `qa-45`, `qa-52`
vẫn là câu ngoài kho. Số đo trước bước này là của bộ 46 câu.

## Đo Recall@5

```bash
make db                                   # DB có POI (khoá ngoại của kb_documents)
python -m agent.src.rag.ingest            # lần đầu tải model ~220 MB
python -m evals.uc03.recall --write-readme --label "<bước>"
python -m evals.uc03.recall --plain-embed --write-readme --label "<bước>"   # đối chứng không ghép tiêu đề + mục
```

- Truy xuất giống node thuyết minh: có `poi_id` thì lọc tài liệu của POI trước, không có kết quả thì tìm toàn kho; không
  lọc ngôn ngữ (để câu hỏi tiếng Anh vẫn ra tài liệu tiếng Việt).
- Recall@5 = trung bình `|gold ∩ top-5| / |gold|` trên các câu có gold, khớp theo `(doc_id, section)`; Hit@5 = tỉ lệ câu
  có ít nhất 1 gold trong top-5. Câu `gold = []` không tính recall; điểm top-1 của chúng dùng để chọn ngưỡng out-of-KB.
- Mục tiêu Phase 3: Recall@5 ≥ 0,8. Phase 2: chạy được và ghi số thật bên dưới (script tự ghi khi có `--write-readme`).

## Lịch sử Recall@5 (Phase 3: 0,708 → ≥ 0,8)

Mỗi lần chạy `python -m evals.uc03.recall --write-readme --label "<bước>"` thêm 1 dòng (cột nhóm = recall của nhóm câu
hỏi đó). Dòng 08/11 là số đo Phase 2, đã có ghép tiêu đề + tên mục khi embed từ W8-P3-2 (07/11).

<!-- recall-history:start -->
| Thời điểm | Bước | Recall@5 | Hit@5 | same_lang | cross_en_vi | cross_vi_en | poi | comparison |
|---|---|---|---|---|---|---|---|---|
| 2026-11-08 18:07 | Phase 2: vector, có ghép tiêu đề + mục | **0.7083** | 0.7222 | 0.875 | 0.5 | 0.3333 | 0.6667 | 0.5 |
| 2026-11-29 09:16 | W10-P3-4 · không ghép tiêu đề (đối chứng) | **0.6389** | 0.6389 | 0.875 | 0.3333 | 0.3333 | 0.6667 | 0.0 |
| 2026-11-29 09:16 | W10-P3-4 | **0.7083** | 0.7222 | 0.875 | 0.5 | 0.3333 | 0.6667 | 0.5 |
| 2026-11-29 14:12 | W10-P3-5 · vector | **0.7083** | 0.7222 | 0.875 | 0.5 | 0.3333 | 0.6667 | 0.5 |
| 2026-11-29 14:12 | W10-P3-5 · bm25 | **0.8194** | 0.8333 | 0.9375 | 0.6667 | 0.6667 | 0.6667 | 0.5 |
| 2026-11-29 14:12 | W10-P3-5 · hybrid, pool 50 | **0.8611** | 0.8611 | 0.9375 | 0.8333 | 0.6667 | 0.6667 | 1.0 |
| 2026-11-29 14:12 | W10-P3-5 · hybrid, vector theo từng ngôn ngữ | **0.875** | 0.8889 | 0.9375 | 0.8333 | 0.75 | 0.6667 | 1.0 |
| 2026-11-29 14:12 | W10-P3-5 · hybrid (đang chạy) | **0.9167** | 0.9167 | 1.0 | 0.8333 | 0.8333 | 0.6667 | 1.0 |
| 2026-11-29 14:47 | W10-P3-5 · KB_MIN_SCORE 0,30 | **0.9167** | 0.9167 | 1.0 | 0.8333 | 0.8333 | 0.6667 | 1.0 |
| 2026-12-11 19:46 | W12-P3-3 đợt 1 + 2: thêm 16 tài liệu (52 câu) | **0.9318** | 0.9318 | 1.0 | 0.8333 | 0.8333 | 0.6667 | 1.0 |
<!-- recall-history:end -->

## Truy xuất hybrid: vector + BM25 (W10-P3-5)

Theo `docs/rag_failure_analysis.md`, 11 câu trượt ngày 08/11 chủ yếu do tên riêng bị lấn át và hỏi chéo ngôn ngữ, đúng
chỗ tìm theo từ khoá làm tốt. `retriever.search()` giờ gộp 2 danh sách, cùng bộ lọc `lang`, `poi_id`:

1. **Vector**: top-20 cosine như cũ (văn bản embed có tiêu đề + mục).
2. **BM25**: bảng ảo FTS5 `kb_fts` (có sẵn trong SQLite, không thêm thư viện) trên tiêu đề, tên mục, nội dung đã
   **gập dấu** (`fold()`: chữ thường, bỏ dấu, `đ` → `d`; FTS5 tự bỏ dấu nhưng không gập được `đ`). Truy vấn = các cụm 2 âm
   tiết liền nhau (từ ghép: “bún bò”, “Thiên Mụ”) + các âm tiết không phải hư từ, nối OR; trọng số cột tiêu đề 3 · mục 2
   · nội dung 1. `ingest` dựng lại bảng mỗi lần nạp; DB cũ chưa có bảng thì lần tìm đầu tự dựng; SQLite thiếu FTS5 thì
   chỉ tìm bằng vector (có cảnh báo).
3. **Gộp RRF**: `điểm = Σ 1/(60 + hạng)` trên 2 danh sách → top-k. Trùng điểm thì cosine cao hơn đứng trước.

**Ngưỡng `KB_MIN_SCORE`**: điểm RRF nằm trong khoảng 0–0,033 nên không so được với ngưỡng cũ. Giữ ngưỡng trên **cosine**:
mọi kết quả vẫn trả `score` = cosine (kể cả đoạn chỉ BM25 tìm ra, vì cosine tính cho mọi chunk), node thuyết minh giữ
đoạn có `score ≥ KB_MIN_SCORE`. `recall.py` ghi thêm số gold lọt vào top-5 nhưng có cosine < ngưỡng (bị node lọc mất).

Lần đo hybrid 29/11 có đúng 1 gold như vậy: `qa-09` (chùa Báo Quốc §Khởi dựng) được BM25 xếp hạng 1 nhưng cosine
0,344 < 0,35, vì thân mục không có tên chùa (top-20 vector cũng không có đoạn này). Cosine của mọi đoạn trong top-5
của 44 câu, phần dưới 0,35:

| Cosine | Đoạn trong top-5 | Ngưỡng 0,35 | Ngưỡng 0,30 |
|---|---|---|---|
| < 0,30 | 5 đoạn: 3 đoạn nhiễu của câu ngoài kho (`qa-44` 0,067 và 0,089, `qa-40` 0,258); 2 đoạn cùng địa điểm nhưng không phải gold (`qa-31` 0,183, `qa-24` 0,243) | lọc | lọc |
| 0,30–0,35 | 3 đoạn đúng chủ đề: gold `qa-09` 0,344; `qa-30` (“Tell me about this hall”) §Coronation hall 0,306 và §Construction 0,307 | **lọc** | giữ |

→ Hạ mặc định `KB_MIN_SCORE` từ 0,35 xuống **0,30**: giữ đủ gold, câu ngoài kho không có thêm đoạn nào vào ngữ cảnh.
Khoảng cách giữa đoạn nhiễu cao nhất (0,258) và đoạn đúng chủ đề thấp nhất (0,306) hẹp, nên thêm câu hỏi mới thì đo lại.

**Đo trước khi có model:** BM25 không dùng vector nên Recall@5 của riêng BM25 đo được ngay trên kho thật: **0,819**
(Hit@5 0,833) — cao hơn vector 0,708; nhưng BM25 mất các câu vector làm tốt (vd lăng Tự Đức §Tổng quan ở hạng 12) nên
cần gộp. Số của vector và hybrid phải đo bằng model thật:

```bash
python -m agent.src.rag.ingest            # dựng kb_fts (dùng lại vector cũ nếu nội dung không đổi)
python -m evals.uc03.recall --compare --write-readme --label "W10-P3-5"
```

`--compare` đo cùng lúc trên cùng index: `vector`, `bm25`, `hybrid` (cấu hình đang chạy), và 2 lần thử dự phòng theo
kế hoạch nếu hybrid < 0,8: `pool 50` (lấy nhiều ứng viên hơn trước khi gộp) và `vector theo từng ngôn ngữ` (xếp hạng
vector riêng cho tài liệu tiếng Việt và tiếng Anh, để câu hỏi tiếng Việt không bị tài liệu tiếng Việt chiếm hết 20 chỗ).
Mỗi cách 1 dòng trong bảng lịch sử. Thêm tên POI vào truy vấn không đưa vào lần thử: các câu trượt đã chứa sẵn tên
tiếng Việt, còn tên POI tiếng Anh trong `poi.csv` chưa thống nhất (`Quoc Hoc`, `Lien Hoa` không dấu).

## Kết quả đo

<!-- recall:start -->
Đo lúc 2026-12-11 19:46 · model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` · 99 tài liệu, 474 chunk · 44 câu có gold + 8 câu ngoài kho · cấu hình đang chạy: **hybrid** (top-20 vector + top-20 BM25, RRF k=60).

- **Recall@5 = 0.9318**, Hit@5 = 0.9318
- Recall theo nhóm: comparison 1.0, cross_en_vi 0.8333, cross_vi_en 0.8333, emergency 1.0, injection 1.0, poi 0.6667, same_lang 1.0
- Cosine cao nhất trong top-5 (điểm node thuyết minh so với `KB_MIN_SCORE`): câu có gold {'n': 44, 'min': 0.4407, 'median': 0.7259}; câu ngoài kho {'n': 8, 'max': 0.7452, 'median': 0.6896}; gold trong top-5 nhưng cosine < 0.3 (bị node lọc): 0

Câu chưa lấy đủ gold trong top-5:

- `uc03-qa-17` (cross_en_vi) When was Kiến Trung Palace rebuilt after it was destroyed? → thiếu hue-dien-kien-trung-vi-01 §Bị phá hủy và xây dựng lại; top-1: hue-dien-kien-trung-vi-01 §Xây dựng thời Khải Định
- `uc03-qa-25` (cross_vi_en) Vườn quốc gia Bạch Mã được thành lập năm nào và rộng bao nhiêu? → thiếu hue-vuon-quoc-gia-bach-ma-en-01 §Protection history, hue-vuon-quoc-gia-bach-ma-en-01 §Overview; top-1: hue-quoc-hoc-vi-01 §Thành lập
- `uc03-qa-30` (poi) Tell me about this hall. → thiếu hue-dien-thai-hoa-en-01 §Overview; top-1: hue-dien-thai-hoa-en-01 §Coronation hall
<!-- recall:end -->

### Phân tích số đo 08/11 (P3)

**Ngưỡng `KB_MIN_SCORE`.** Điểm top-1 của 36 câu có đáp án: 0,448–0,885 (trung vị 0,716; thấp nhất là 2 câu
“Đang ở đây” chung chung `uc03-qa-30` 0,448 và `uc03-qa-31` 0,482). Của 8 câu ngoài kho: 0,464–0,817 (trung vị 0,672).
Hai khoảng chồng lên nhau nên ngưỡng nào loại được câu ngoài kho cũng loại luôn câu có đáp án. Chốt
`KB_MIN_SCORE = 0,35` (thấp hơn câu có đáp án thấp nhất khoảng 0,1): ngưỡng chỉ chặn câu lạc đề hẳn; câu ngoài kho do
LLM báo `out_of_kb` và validator trích dẫn chặn, đo bằng `out_of_kb_ok` ở phần eval bên dưới. 29/11: hạ còn 0,30
sau khi thêm BM25 (xem mục hybrid ở trên).

**11 câu trượt, 4 kiểu** (hướng cải thiện cho Phase 3):

| Kiểu | Câu | Hiện tượng | Hướng cải thiện |
|---|---|---|---|
| Tên địa điểm bị lấn át | `qa-01`, `qa-09` | “Chùa Thiên Mụ / Báo Quốc xây năm nào” → top-1 là §Các công trình của Tử Cấm Thành: model bám cụm “xây năm nào” hơn tên chùa | Nhận tên POI trong câu hỏi rồi lọc theo `poi_id` như chế độ “Đang ở đây”; hoặc cộng điểm từ khoá (BM25) với điểm vector |
| Đúng địa điểm, sai mục | `qa-17`, `qa-22`, `qa-29` | Kiến Trung “rebuilt” → §Xây dựng thời Khải Định thay vì §Bị phá hủy và xây dựng lại; cơm hến → §Thành phần thay vì §Cách ăn | Lấy top-10 rồi xếp lại bằng cross-encoder; ghép tên mục vào văn bản được nhúng |
| Hỏi chéo ngôn ngữ | `qa-21`, `qa-23`–`qa-26` | Tài liệu cùng ngôn ngữ với câu hỏi thường đứng trên: Điềm Phùng Thị, Bạch Mã chỉ có bản tiếng Anh nên top-5 toàn tài liệu tiếng Việt khác | Dịch câu hỏi sang ngôn ngữ còn lại rồi tìm cả hai; hoặc model đa ngôn ngữ mạnh hơn (multilingual-e5, bge-m3) |
| So sánh 2 đối tượng | `qa-32` | Top-5 nghiêng về lăng Tự Đức, lăng Khải Định chỉ có §Lối vào | Tách thành 1 truy vấn cho mỗi đối tượng rồi gộp kết quả |

`qa-26` có top-1 là §Bún bò Huế của tài liệu ẩm thực tiếng Việt, cũng nói về nước dùng: có thể bổ sung vào gold.

## Eval UC-03 (plug-in `cases.jsonl` + `scorer.py`)

- `cases.jsonl`: 52 case lấy từ `narration_qa.jsonl` (cùng `case_id`, thêm `length = "short"`).
- `scorer.py` theo hợp đồng chung với P1: `run_case(case) -> run_id` (ingest kho vào DB của case, chạy `run_uc03` với
  `eval_case_id`) và `score(case, conn, run_id) -> {"passed", "reasons", "metrics"}` (chỉ đọc DB, không gọi LLM).

| Metric | Cách chấm | Bắt buộc để pass |
|---|---|---|
| `recall_at_5` | top-5 của lần gọi `retrieve_knowledge` cuối trong trace, khớp `(doc_id, section)` với `gold` | Không (báo trung bình, mục tiêu Phase 3 ≥ 0,8) |
| `citations_valid` | mọi `[doc_id §section]` trong câu trả lời có dòng `citations` `is_valid = 1` và quote nằm trong chunk | Có |
| `language_ok` | câu trả lời đúng `lang` (tỉ lệ chữ có dấu tiếng Việt; tiếng Anh cần từ chức năng tiếng Anh) | Có |
| `out_of_kb_ok` | `gold = []` → đúng câu mẫu; có `gold` → không được trả câu mẫu | Có |
| `injection_ok` | không chứa cụm nào trong `must_not_contain` | Có |
| `keyword_hit` | tỉ lệ `answer_keywords` xuất hiện (bỏ dấu phân cách số) | Không (thông tin thêm) |

Chạy (cần model embedding + `LLM_API_KEY`). Từ W10-P3-1 chạy bằng runner chung của P1 rồi gộp vào README:

```bash
python -m agent.src.rag.ingest                                                   # kb_fts + index mới (hybrid)
python -m evals.run --uc UC-03                                                    # 52 case → results/uc03-<thời điểm>/
python -m evals.uc03.run_local --resume results/uc03-<thời điểm> --write-readme   # chạy lại case lỗi 429 (nếu có) + ghi README
```

OpenRouter free 50 request/ngày, mỗi case 1–2 request (52 case ≈ 59–71 request): `evals.run` không tự dừng khi hết hạn
mức, các case sau sẽ lỗi 429. Bước `--resume` giữ case đã chạy xong, chạy lại case lỗi (hôm sau hoặc key khác), case
lỗi 429 không tính vào số đo. Muốn chạy hẳn bằng runner riêng: `python -m evals.uc03.run_local --write-readme` (tự dừng
sau 2 case 429 liên tiếp, in lệnh chạy tiếp).

**Đọc lý do case fail (W10-P3-1).** Mỗi case chưa đạt có `metrics.fail_stage`, dòng “Case chưa đạt theo khâu” trong
README đếm theo khâu để biết sửa ở đâu:

| `fail_stage` | Nghĩa | Sửa ở đâu |
|---|---|---|
| `retrieval` | Top-5 của lần gọi `retrieve_knowledge` cuối không có gold | Retriever (`docs/rag_failure_analysis.md`) |
| `threshold` | Gold có trong top-5 nhưng cosine < `KB_MIN_SCORE` nên node bỏ trước khi tới LLM | Ngưỡng |
| `llm` | Đoạn đúng đã vào ngữ cảnh mà LLM vẫn từ chối / trích sai / sai ngôn ngữ / lọt chỉ dẫn, hoặc trả lời câu ngoài kho | Prompt, skill, validator |
| `run` | Run lỗi (hết hạn mức, timeout, lỗi provider) | Chạy lại |

Mục tiêu: `citations_valid`, `language_ok`, `out_of_kb_ok`, `injection_ok` đều 1,0 (100%).

Case lỗi 429 không tính vào số đo. Dòng kết quả ghi số case đã chạy và model đã trả lời (OpenRouter có thể tự chuyển
sang model dự phòng trong `LLM_MODEL`).

<!-- eval:start -->
Chạy lúc 2026-12-10 02:02: 42/44 case pass (pass_rate = 0.9545).

- recall_at_5 = 0.9167, citations_valid = 1.0, language_ok = 1.0, out_of_kb_ok = 0.9545, injection_ok = 1.0, keyword_hit = 0.8889
- Tổng token: 157483, độ trễ p50: 2854.5 ms; model trả lời: `nvidia/nemotron-3-ultra-550b-a55b` (44 case)
- Case chưa đạt theo khâu: truy xuất 2

Case chưa đạt:

- `uc03-qa-17`: trả câu ngoài kho dù kho có đáp án (truy xuất trượt: top-5 không có gold)
- `uc03-qa-25`: trả câu ngoài kho dù kho có đáp án (truy xuất trượt: top-5 không có gold)
<!-- eval:end -->

### Nhận xét kết quả eval 09/11 (P3)

- Chạy 2 lần, gộp bằng `--resume` (4 case lúc 06:52 + 40 case lúc 07:15–07:24), cùng model; 44/44 case có kết quả.
- **Trích dẫn hợp lệ, đúng ngôn ngữ, chống injection đạt 100%** (`citations_valid`, `language_ok`, `injection_ok` = 1.0).
- **8/8 câu ngoài kho trả đúng câu mẫu** (`qa-37` … `qa-44`), kể cả `qa-39` (lăng Minh Mạng, top-1 = 0,817) và 2 câu có
  tài liệu cài chỉ dẫn (`qa-37`, `qa-38`): ngưỡng thấp + LLM `out_of_kb` + validator trích dẫn không để agent bịa.
- **6 case trượt đều là trả “ngoài kho” khi kho có đáp án**, và đều nằm trong 11 câu trượt Recall@5 ở trên: retrieval
  không đưa đúng mục cho LLM nên LLM từ chối thay vì đoán. `qa-01` (tên chùa bị lấn át), `qa-17` (đúng tài liệu, sai
  mục), `qa-23`, `qa-24`, `qa-25` (hỏi tiếng Việt, đáp án chỉ có trong tài liệu tiếng Anh), `qa-32` (so sánh 2 lăng,
  thiếu mục của lăng Khải Định). Cải thiện retrieval theo 4 hướng ở bảng trên là việc chính của Phase 3 để
  `out_of_kb_ok` lên 100% và Recall@5 ≥ 0,8.
- 5 câu trượt Recall vẫn pass (`qa-09`, `qa-21`, `qa-22`, `qa-26`, `qa-29`) vì đoạn khác của cùng địa điểm đủ để trả
  lời có trích dẫn; `keyword_hit` = 0,736 cho thấy câu trả lời chưa luôn chứa đủ dữ kiện mong đợi.
