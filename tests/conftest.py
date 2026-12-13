import os
import sys

import pytest

from agent.db import repo
from agent.db.init import init_db

os.environ.setdefault("ALLOW_FICTIONAL_LOGIN", "1")  # test vào thẳng người dùng hư cấu qua POST /api/session
os.environ.setdefault("REVIEW_AGENTS", "0")  # test API cũ dùng LLM giả của planner; UC-06 có test riêng (test_uc06_review)
os.environ.setdefault("APP_TODAY", "2026-11-09")  # hồ sơ mẫu dùng ngày cố định 11–12/2026, không để test đỏ dần theo lịch thật


@pytest.fixture
def db(tmp_path, monkeypatch):
    """DB tạm có schema, 3 người dùng hư cấu và 2 POI (dữ liệu test, không phải dữ liệu thật)."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("TRACE_DIR", str(tmp_path / "traces"))
    init_db()
    repo.query("INSERT INTO destinations (destination_id, name_vi, name_en) VALUES ('hue', 'Huế', 'Hue')")
    repo.query(
        """INSERT INTO pois (poi_id, destination_id, name_vi, category, lat, lon, source_url, license, verified_at)
           VALUES ('hue-dai-noi', 'hue', 'Đại Nội', 'attraction', 16.4698, 107.5786, 'https://example.org', 'test', '2026-10-23'),
                  ('hue-cho-dong-ba', 'hue', 'Chợ Đông Ba', 'food', 16.4727, 107.5880, 'https://example.org', 'test', '2026-10-23')"""
    )
    return tmp_path


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """Bộ đếm rate limit nằm trong RAM của server: xoá trước mỗi test để các test không ăn chung hạn mức."""
    server = sys.modules.get("agent.src.api.server")
    if server:
        server.HITS.clear()
