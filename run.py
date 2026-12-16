"""Chạy toàn bộ: mock-weather :8081 + backend thật :8000 + web :5173. Ctrl+C để tắt.
    .venv/Scripts/python run.py           giữ nguyên dữ liệu cũ (tắt/bật lại vẫn chạy tiếp đúng điểm dừng)
    .venv/Scripts/python run.py --reset   xoá dữ liệu, tạo lại 3 tài khoản demo
    python run.py --prod                  bản deploy: 1 cổng $PORT (mặc định 8000), web lấy từ web/dist, dữ liệu ở $DATA_DIR"""

import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROD = "--prod" in sys.argv
PORT = int(os.environ.get("PORT", "8000")) if PROD else 8000
RUNTIME = Path(os.environ.get("DATA_DIR") or ROOT / ".runtime").resolve()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
if "--reset" in sys.argv:
    shutil.rmtree(RUNTIME, ignore_errors=True)
RUNTIME.mkdir(parents=True, exist_ok=True)
secret_file = RUNTIME / "session.secret"  # giữ cookie phiên qua lần khởi động lại, không commit
if not secret_file.exists():
    secret_file.write_text(secrets.token_hex(32))
os.environ.update(PYTHONUTF8="1", DB_PATH=str(RUNTIME / "tourguide.db"), TRACE_DIR=str(RUNTIME / "traces"),
                  FASTEMBED_CACHE_PATH=str(ROOT / ".fastembed"))  # fmt: skip
if not (PROD and os.environ.get("SESSION_SECRET")):
    os.environ["SESSION_SECRET"] = secret_file.read_text()
os.environ.setdefault("WEATHER_BASE_URL", "http://127.0.0.1:8081")


def wait_port(port):
    for _ in range(150):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.2)
    raise SystemExit(f"Cổng {port} không mở được")


if PROD:
    if not (ROOT / "web/dist/index.html").exists():
        raise SystemExit("Chưa có web/dist: chạy npm --prefix web run build trước")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # máy chủ dừng container: chạy finally để tắt các tiến trình con
procs = [subprocess.Popen([sys.executable, "-m", "uvicorn", "mocks.mock_weather.app:app", "--port", "8081", "--log-level", "warning"])]
try:
    wait_port(8081)
    first_run = not Path(os.environ["DB_PATH"]).exists()
    if first_run:
        print("[run] Tạo dữ liệu demo lần đầu...")
        from agent.db.init import init_db

        init_db()
    else:  # ponytail: DB tạo trước 18/11 chưa có bảng credentials; bỏ khi cả nhóm đã chạy run.py --reset
        from agent.db import repo

        repo.query("""CREATE TABLE IF NOT EXISTS credentials (
            user_id TEXT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)""")
        repo.query("""CREATE TABLE IF NOT EXISTS trip_memory_choice (  -- W12-P1-16: DB đang chạy trên Railway chưa có
            trip_id TEXT PRIMARY KEY REFERENCES trips(trip_id) ON DELETE CASCADE,
            memory_ids TEXT NOT NULL CHECK (json_valid(memory_ids)))""")
    # Nạp lại mỗi lần chạy: cả hai bước đều upsert, không đụng chuyến đi/tài khoản. Trước đây chỉ nạp khi DB chưa có,
    # nên máy đã từng chạy vẫn hiện bộ 30 địa điểm cũ sau khi pull dữ liệu mới.
    from scripts import load_destination

    sys.argv = ["load_destination.py", "hue", "--complete"]
    load_destination.main()
    subprocess.run([sys.executable, "-m", "agent.src.rag.ingest"], check=True)
    if first_run and not PROD:  # 3 tài khoản hư cấu không đăng nhập được từ app, bản deploy không cần
        from fullstack import seed

        seed.run()
    procs.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "fullstack.api:app", "--port", str(PORT), "--log-level", "warning",
                                   *(["--host", "0.0.0.0"] if PROD else [])]))  # fmt: skip
    wait_port(PORT)
    if not PROD:
        npm = shutil.which("npm") or "npm"
        procs.append(subprocess.Popen([npm, "--prefix", "web", "run", "dev", "--", "--host", "--port", "5173"]))
    print(f"[run] Mở http://localhost:{PORT if PROD else 5173}", flush=True)
    while all(p.poll() is None for p in procs):  # 1 tiến trình chết thì dừng hết, để máy chủ biết mà khởi động lại
        time.sleep(1)
    raise SystemExit(1)
except KeyboardInterrupt:
    pass
finally:
    for p in procs:
        p.terminate()
