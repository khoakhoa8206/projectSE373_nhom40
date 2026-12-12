# Cố Đô Guide · Trợ lý du lịch Huế

[![CI](https://github.com/khoakhoa8206/projectSE373_nhom40/actions/workflows/ci.yml/badge.svg)](https://github.com/khoakhoa8206/projectSE373_nhom40/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)
![React 19](https://img.shields.io/badge/React-19-087EA4)

**[Dùng thử](https://hue-tourguide-agent-production.up.railway.app)** · [English](README.en.md) · Đồ án SE373, đề tài 08, nhóm 40

Kể chuyến đi bằng lời, hệ thống hỏi phần còn thiếu, lập lịch theo ngày trên bản đồ, cho 3 agent soát lại rồi **dừng để bạn
duyệt**. Mọi giờ mở cửa, giá vé, thời tiết, quãng đường đều lấy từ tool có nguồn; phần chưa có nguồn được ghi "chưa xác minh",
không đoán. Trong chuyến đi có thuyết minh kèm trích dẫn và nhật ký tự tổng hợp.

| Hội thoại → lịch trình trên bản đồ | 3 agent review |
|---|---|
| ![Lịch trình](docs/screenshots/uc02-lich-trinh-ban-do.jpg) | ![Review](docs/screenshots/uc06-review.jpg) |

## Use case và người phụ trách

| UC | Nội dung | Người làm | Tài liệu |
|---|---|---|---|
| UC-01 | Hội thoại lập hồ sơ chuyến đi, hỏi lại khi thiếu hoặc mâu thuẫn | P2 Ngô Hoàng Khang | [docs/uc-01.md](docs/uc-01.md) |
| UC-02 | Lập lịch trình bằng tool, validator bằng code, tối đa 4 vòng sửa | P2 | [docs/uc-02.md](docs/uc-02.md) |
| UC-10 | 5 tool đọc dữ liệu qua MCP server (stdio, ghim hash mô tả) | P2 | [docs/uc-10.md](docs/uc-10.md) |
| UC-03 | Thuyết minh từ kho tri thức, có trích dẫn kiểm được | P3 Nguyễn Trần Đăng Khoa | [docs/uc-03.md](docs/uc-03.md) |
| UC-09 | Nhật ký, chi tiêu, tóm tắt nhiều tầng | P3 | [docs/uc-09.md](docs/uc-09.md) |
| UC-06 | 3 reviewer (chuyên gia địa phương, ngân sách, an toàn) soát lịch | P1 Nguyễn Đăng Khoa | [docs/uc-06.md](docs/uc-06.md) |
| UC-07 | Nhớ sở thích qua nhiều chuyến, có đồng ý, hết hạn, xoá | P1 | [docs/uc-07.md](docs/uc-07.md) |
| UC-11 | Kiểm chứng giờ, giá, thời tiết, quãng đường trước khi hiển thị | P4 Nguyễn Đỗ Hoàng Khang | [docs/uc-11.md](docs/uc-11.md) |

Phân công đầy đủ: [docs/team.md](docs/team.md). Kịch bản demo: [docs/demo.md](docs/demo.md). An toàn: [docs/security.md](docs/security.md),
[docs/security_analysis.md](docs/security_analysis.md). Minh bạch dùng AI: [docs/ai_usage.md](docs/ai_usage.md).

## Chạy trên máy mới

Cần Python 3.13, Node 20+, Git.

```bash
git clone https://github.com/khoakhoa8206/projectSE373_nhom40.git && cd projectSE373_nhom40
python -m venv .venv
source .venv/Scripts/activate        # PowerShell: .venv\Scripts\Activate.ps1 · macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
npm --prefix web ci
cp .env.example .env                 # điền LLM_API_KEY, KHÔNG commit .env
python run.py                        # mở http://localhost:5173
```

`run.py` bật mock-weather :8081, backend :8000, web :5173; lần đầu tự tạo DB, nạp dữ liệu Huế, dựng chỉ mục kho tri thức
(tải model embedding khoảng 220 MB). `python run.py --reset` xoá dữ liệu và tạo lại từ đầu. Không có key vẫn mở được app:
lịch trình do planner giả tạo, thuyết minh và nhật ký báo cần key.

**Model:** dùng API tương thích OpenAI bất kỳ. Số đo bên dưới dùng DeepSeek: đặt `LLM_BASE_URL=https://api.deepseek.com`,
`LLM_MODEL=deepseek-flash`, để bật chế độ suy nghĩ mặc định. `.env.example` có sẵn cấu hình OpenRouter và Google.

**Thử nhanh:** đăng ký tài khoản → *Hội thoại* → gõ "Nhà mình 2 người lớn, một bé 6 tuổi muốn đi Huế, thích lịch sử" → trả lời
ngày và ngân sách → xem lịch, tab *Review*, *Kiểm chứng*, *Trace* → *Duyệt*. Thời tiết giả lập có dữ liệu 01/11–31/12/2026.
Tắt `run.py` lúc lịch đang chờ duyệt rồi bật lại: vẫn duyệt tiếp được từ đúng chỗ dừng.

## Deploy

Một container, một cổng; cần máy từ 1 GB RAM (đo 685 MB lúc lập lịch) và một ổ đĩa gắn vào `/data`.

```bash
docker build -t codo-guide .
docker run -d --restart unless-stopped -p 8000:8000 -v codo-data:/data --env-file .env codo-guide
```

Chi tiết và biến môi trường: [docs/deploy.md](docs/deploy.md).

## Kiểm thử và đo

| Lệnh | Việc |
|---|---|
| `ruff check . && pytest -q` | Lint + 1079 test Python (không cần key, không cần mạng) |
| `cd web && npm run build && npm test` | Kiểm kiểu, build PWA, 26 test |
| `python -m evals.run --all --name thu1` | Đo mọi UC bằng model thật (cần key) → `results/thu1/`; một UC: `--uc UC-02` |
| `python scripts/scan_coords.py` | Tìm toạ độ chính xác lọt vào trace, log, kết quả (phải là 0) |
| `python scripts/dashboard.py results/run2` | Bảng vận hành: thành công, token, độ trễ, tool lỗi |

CI (`.github/workflows/ci.yml`) chạy ruff, pytest, quét toạ độ và gitleaks trên toàn bộ lịch sử Git.
Windows in tiếng Việt lỗi thì đặt `PYTHONUTF8=1`.

## Kết quả (deepseek-flash, 12/12/2026)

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

Hai vòng trên đo với bản 94 địa điểm; bản hiện tại còn 88 sau khi gỡ 6 quán đã đóng, chuyển đi hoặc không xác minh được, chưa đo lại toàn bộ. Sau vòng 2 có thêm
7 case tấn công UC-01, chạy riêng 3 lượt đạt 21/21 ([docs/uc-01.md](docs/uc-01.md) mục 12).

Số thô từng case: [results/run1](results/run1), [results/run2](results/run2); so sánh và giải thích ca hỏng:
[results/regression.md](results/regression.md). Trang *Đánh giá* trong app đọc đúng hai thư mục này.

## Kiến trúc

```mermaid
flowchart TB
    PWA["PWA<br/>React + Leaflet"] <-->|SSE| API["FastAPI"] --> intake
    subgraph LangGraph
        intake["intake<br/>UC-01"] <--> ask{{"hỏi lại người dùng"}}
        intake --> plan["plan<br/>UC-02"] --> validate["validate<br/>bằng code"]
        validate -->|"còn lỗi, tối đa 4 vòng"| plan
        validate --> review["3 reviewer<br/>UC-06"]
        review -->|"tối đa 2 vòng"| plan
        review --> verify["verify<br/>UC-11"] --> approve{{"người dùng duyệt"}}
        approve -->|"yêu cầu sửa"| plan
        approve --> remember["remember<br/>UC-07"]
    end
    plan -.-> tools["Tool đọc dữ liệu<br/>có thể qua MCP"]
    LangGraph -.-> db[("SQLite<br/>checkpoint, trace")]
```

Thuyết minh (UC-03) và nhật ký (UC-09) là hai graph riêng. Checkpoint nằm trong SQLite nên tắt máy giữa chừng vẫn chạy tiếp.
Mọi bước ghi `trace_events`, toạ độ được làm thô trước khi ghi.

| Thư mục | Nội dung |
|---|---|
| `agent/src/nodes`, `graph`, `tools`, `validation`, `rag`, `memory`, `mcp`, `obs` | Node của graph, vòng lặp agent, tool, validator, RAG, bộ nhớ, MCP, trace |
| `agent/db`, `agent/schemas` | 26 bảng SQLite, model Pydantic |
| `skills/` + `config/skills.json` | 5 skill, ghim SHA-256: sửa file mà không ghim lại thì không nạp |
| `config/permissions.yaml` | Quyền tool của từng agent |
| `data/destinations/hue` | 88 địa điểm, 5 vùng hạn chế, 7.744 cặp di chuyển; nguồn và giấy phép ở [data/README.md](data/README.md) |
| `kb/` | 99 tài liệu thuyết minh (vi/en) có nguồn, gồm 21 review hư cấu dùng để thử tấn công |
| `evals/`, `results/` | Bộ case + bộ chấm từng UC, kết quả hai vòng đo |
| `mocks/mock_weather` | Dịch vụ thời tiết giả lập, 4 chế độ lỗi |
| `traces/samples` | Trace thật của từng UC |
| `report/` | Chương báo cáo |

Sau khi sửa file trong `skills/`: `python -m scripts.pin_skills`. Sau khi đổi mô tả tool MCP: `python -m agent.src.mcp.client --pin`.
API: chạy app rồi mở http://localhost:8000/docs, hoặc xem [docs/openapi.json](docs/openapi.json).
Quy ước làm việc giữa các thành viên: [AGENTS.md](AGENTS.md).

## Giới hạn đã biết

- Giá món ăn và giá phòng phần lớn chưa có nguồn công khai, nên tổng chi chỉ cộng khoản đã biết và ghi rõ phần thiếu.
- Vé tính theo giá người lớn cho cả đoàn vì chưa có nguồn giá trẻ em.
- Thời gian di chuyển là ô tô từ ma trận OSRM dựng sẵn, chưa tính kẹt xe; vùng hạn chế lấy từ OSM, không phải dữ liệu pháp lý.
- Thời tiết mặc định là dịch vụ giả lập; bật `WEATHER_SECOND_SOURCE=open-meteo` để đối chiếu dự báo thật.

Bản đồ © OpenStreetMap contributors (ODbL). Nội dung Wikivoyage, Wikipedia: CC BY-SA 4.0. Ảnh: Wikimedia Commons và Flickr, tác giả và giấy phép ở
trang *Nguồn ảnh* trong app.
