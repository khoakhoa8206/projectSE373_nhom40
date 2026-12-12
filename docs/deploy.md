# Deploy

`Dockerfile` build web và đóng gói cả backend, thời tiết giả lập, model embedding, chỉ mục kho tri thức. Container chạy
`python run.py --prod`: API phục vụ luôn trang web nên chỉ cần mở một cổng. Job `docker` trong CI build image, chạy với 1 GB RAM và
kiểm tài khoản còn nguyên sau khi khởi động lại.

## Biến môi trường

| Biến | Bắt buộc | Ý nghĩa |
|---|---|---|
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | Có | Đặt trong phần secret của nơi deploy, không ghi vào image. Thiếu key thì lịch do planner giả tạo |
| `LLM_PER_DAY` | Mặc định 200 | Trần số request gọi LLM trong 24 giờ của cả trang. Thêm vào mức 30 request/giờ mỗi người |
| `PORT` | Mặc định 8000 | Nhiều nơi tự đặt biến này |
| `SESSION_SECRET` | Không | Thiếu thì tự sinh và giữ ở `/data`. Đặt tay nếu nơi deploy không có ổ đĩa |
| `SESSION_HTTPS_ONLY` | Mặc định 1 | Cookie chỉ đi qua HTTPS. Thử bằng `http://` trên máy khác thì đặt 0 |
| `FORWARDED_ALLOW_IPS` | Không | IP của reverse proxy (biến của uvicorn), để giới hạn đăng ký tính theo IP thật của khách |

## Railway

1. New Project → Deploy from GitHub repo → chọn repo này. Railway tự nhận `Dockerfile`.
2. Variables: ba biến `LLM_*` ở trên, thêm `RAILWAY_RUN_UID=0` vì ổ đĩa của Railway thuộc root còn image chạy bằng user thường.
3. Ở màn hình các service: **+ Add** (hoặc chuột phải vào chỗ trống) → Volume → chọn service → mount path `/data`.
4. Settings → Networking → Generate Domain, cổng 8000; thêm biến `PORT=8000`.
5. Bấm **Deploy** trên thanh thay đổi. Lần khởi động đầu trang báo "Application failed to respond" khoảng một phút rồi mới lên.

## Trước khi đưa link công khai

1. Đặt hạn mức tiền ở trang quản lý khoá LLM.
2. Gắn ổ đĩa vào `/data`. Không có thì mỗi lần khởi động lại mất hết tài khoản và chuyến đi.
3. Chỉ chạy 1 bản container: SQLite và bộ đếm giới hạn nằm trong một máy.

## Giới hạn

Thời tiết giả lập chỉ có dữ liệu 01/11–31/12/2026.
