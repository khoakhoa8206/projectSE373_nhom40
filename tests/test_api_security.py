"""Lớp bảo vệ web: rate limit đăng nhập / route gọi LLM, security header (không gọi LLM thật)."""

from fastapi.testclient import TestClient

from agent.src.api import server


def test_security_headers_on_every_response(db):
    response = TestClient(server.app).get("/api/auth/me")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_login_brute_force_is_limited_per_email(db):
    client = TestClient(server.app)
    body = {"email": "Ai@Example.com", "password": "sai-mat-khau"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    blocked = client.post("/api/auth/login", json={"email": " ai@example.com", "password": "khac"})
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0  # đổi hoa/thường, khoảng trắng vẫn bị chặn
    assert client.post("/api/auth/login", json={"email": "b@example.com", "password": "x"}).status_code == 401


def test_llm_routes_limited_per_user(db, monkeypatch):
    monkeypatch.setattr(server, "LLM_PER_HOUR", 2)
    client = TestClient(server.app)
    client.post("/api/auth/register", json={"display_name": "A", "email": "a@example.com", "password": "12345678",
                                             "preferred_lang": "vi"})
    codes = [client.post("/api/narrate", json={"lang": "vi"}).status_code for _ in range(3)]
    assert codes == [422, 422, 429]  # 2 lượt đầu tới route (422 vì thiếu poi_id/question), lượt 3 bị chặn trước khi gọi LLM
    assert client.get("/api/trips").status_code == 200  # route không gọi LLM không bị tính


def test_web_pages_get_their_own_csp_and_api_stays_closed(db):
    """Bản deploy phục vụ web cùng cổng: CSP 'none' của API mà áp lên trang web thì trang trắng."""
    client = TestClient(server.app)
    page = client.get("/khong-co-trang-nay").headers["Content-Security-Policy"]
    assert "default-src 'self'" in page and "https://tile.openstreetmap.org" in page and "frame-ancestors 'none'" in page
    assert "default-src 'none'" in client.get("/api/auth/me").headers["Content-Security-Policy"]


def test_daily_llm_cap_covers_all_users(db, monkeypatch):
    """Link công khai: tạo nhiều tài khoản cũng không vượt được trần LLM trong ngày của cả trang."""
    monkeypatch.setenv("LLM_PER_DAY", "2")
    client = TestClient(server.app)
    codes = [client.post("/api/narrate", json={}).status_code for _ in range(3)]
    assert 429 not in codes[:2] and codes[2] == 429
