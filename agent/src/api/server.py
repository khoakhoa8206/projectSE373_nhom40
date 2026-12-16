"""Backend API Phase 1. Chạy: uvicorn agent.src.api.server:app --reload  (OpenAPI: /docs, /openapi.json)
Người dùng lấy từ session cookie (đăng ký/đăng nhập qua /api/auth/*), không bao giờ từ body request."""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.sessions import SessionMiddleware

from agent.db import repo
from agent.db.init import FICTIONAL_USERS
from agent.schemas import Itinerary, TripEvent, TripProfile
from agent.src.api.stream import run_events
from agent.src.graph import app as graph
from agent.src.memory import store
from agent.src.nodes.journal import run_uc09
from agent.src.nodes.narrate import run_uc03
from agent.src.obs.dashboard import dashboard

load_dotenv()
FICTIONAL_IDS = {user_id for user_id, _, _ in FICTIONAL_USERS}
REVIEW = os.environ.get("REVIEW_AGENTS", "1") != "0"  # UC-06 trên PWA; REVIEW_AGENTS=0 khi LLM quá chậm lúc demo
SCRYPT = (2**14, 8, 1)  # n, r, p: khoảng 16 MB RAM và vài chục ms mỗi lần băm


def hash_password(password: str) -> str:
    salt, (n, r, p) = secrets.token_bytes(16), SCRYPT
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    _, n, r, p, salt, digest = stored.split("$")
    test = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
    return hmac.compare_digest(test.hex(), digest)


DUMMY_HASH = hash_password(secrets.token_hex(16))  # email chưa đăng ký vẫn băm 1 lần: không lộ email qua thời gian phản hồi

@asynccontextmanager
async def lifespan(_app):
    recover_runs()  # định nghĩa ở dưới; chạy khi server khởi động, không chạy lúc import
    store.expire_memory()  # UC-07: xoá cứng mục hết hạn ngay lúc khởi động, rồi mỗi giờ ở luồng nền
    stop = threading.Event()
    threading.Thread(target=store.expire_loop, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(title="Tour Guide Agent API", version="0.1.0", lifespan=lifespan)

# ponytail: đếm trong RAM của 1 process; chạy nhiều worker / nhiều máy thì chuyển sang Redis
HITS: dict[str, deque] = defaultdict(deque)
HITS_LOCK = threading.Lock()
# Route có gọi LLM: giới hạn theo người dùng để bot không đốt tiền key (denial of wallet, OWASP LLM10)
LLM_ROUTES = re.compile(r"^/api/(trips/[^/]+/(plan|resume|revise|messages|journal)|narrate|ui/(start-form|start-text|verify))$")
LLM_PER_HOUR = 30
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",  # same-origin làm OSM chặn tile (thiếu Referer)
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",  # API chỉ trả JSON/SSE
    "Cache-Control": "no-store",
}
# Bản deploy: API phục vụ luôn web/dist (fullstack/api.py) nên trang web cần CSP riêng; ngoài cùng origin chỉ có tile bản đồ
WEB_HEADERS = SECURITY_HEADERS | {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; font-src 'self' data:; "
                               "style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
    "Cache-Control": "no-cache",
}


def rate_limit(key: str, limit: int, window_s: int):
    """Cửa sổ trượt: quá `limit` lần trong `window_s` giây → 429 kèm Retry-After."""
    now = time.monotonic()
    with HITS_LOCK:
        hits = HITS[key]
        while hits and hits[0] <= now - window_s:
            hits.popleft()
        if len(hits) >= limit:
            wait = int(hits[0] + window_s - now) + 1
            raise HTTPException(429, f"Thao tác quá nhiều lần, thử lại sau {wait} giây",
                                headers={"Retry-After": str(wait)})
        hits.append(now)


@app.middleware("http")  # khai báo trước SessionMiddleware → chạy bên trong nó, đọc được request.session
async def guard(request: Request, call_next):
    if request.method == "POST" and LLM_ROUTES.match(request.url.path):
        who = request.session.get("user_id") or (request.client.host if request.client else "?")
        try:
            rate_limit(f"llm:{who}", LLM_PER_HOUR, 3600)
            if per_day := int(os.environ.get("LLM_PER_DAY", "0")):  # trần cho cả trang khi link công khai; 0 = không đặt
                rate_limit("llm:all", per_day, 86400)
        except HTTPException as error:
            response = JSONResponse({"detail": error.detail}, 429, headers=error.headers)
        else:
            response = await call_next(request)
    else:
        response = await call_next(request)
    response.headers.update(SECURITY_HEADERS if request.url.path.startswith("/api/") else WEB_HEADERS)
    return response


# ponytail: thiếu SESSION_SECRET thì sinh ngẫu nhiên → restart server là phải chọn lại người dùng
# SameSite=lax chặn trình duyệt gửi cookie trong POST từ trang khác (CSRF); đưa lên HTTPS thì đặt SESSION_HTTPS_ONLY=1
app.add_middleware(SessionMiddleware, secret_key=os.environ.get("SESSION_SECRET") or secrets.token_hex(32),
                   same_site="lax", https_only=os.environ.get("SESSION_HTTPS_ONLY") == "1", max_age=7 * 24 * 3600)


def session_user(request: Request) -> str | None:
    """user_id của phiên nếu còn hợp lệ. Cookie cũ của người dùng hư cấu (trước khi có đăng nhập) bị bỏ qua."""
    user_id = request.session.get("user_id")
    if user_id in FICTIONAL_IDS and os.environ.get("ALLOW_FICTIONAL_LOGIN") != "1":
        return None
    return user_id if user_id and repo.get_user(user_id) else None


def current_user(request: Request) -> str:
    if not (user_id := session_user(request)):
        raise HTTPException(401, "Chưa đăng nhập")
    return user_id


def own_trip(trip_id, user_id):
    if not repo.query("SELECT 1 FROM trips WHERE trip_id = ? AND user_id = ?", (trip_id, user_id)):
        raise HTTPException(404, "Không tìm thấy chuyến đi")


def own_run(run_id, user_id):
    if not repo.query("SELECT 1 FROM runs WHERE run_id = ? AND user_id = ?", (run_id, user_id)):
        raise HTTPException(404, "Không tìm thấy lượt chạy")


def start(fn, *args, **kwargs):
    """Chạy graph ở thread nền; mọi kết quả/lỗi đã nằm trong runs + trace_events, PWA đọc qua stream."""
    threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True).start()


def _fail_run(run_id):
    repo.log_event(run_id, "recovery", "error", error="Backend khởi động lại giữa lượt chạy; hãy thử lại")
    repo.query("UPDATE runs SET status = 'failed', ended_at = ? WHERE run_id = ?", (repo.now(), run_id))


def _continue_or_fail(run_id, trip_id):
    if graph.continue_run(trip_id) is None:
        _fail_run(run_id)


def recover_runs():
    """Backend khởi động lại khi còn lượt chạy dở (tắt máy, sập): thread cũ đã mất nên runs kẹt ở 'running' mãi.
    UC-01/02 có checkpoint → chạy tiếp đúng node ở nền (continue_run); UC-03/09/11 không có checkpoint → đánh dấu lỗi
    để PWA thôi chờ, người dùng bấm lại."""
    try:
        stale = repo.query("SELECT run_id, uc, trip_id FROM runs WHERE status = 'running'")
    except sqlite3.OperationalError:  # chưa có DB (chạy uvicorn trước make db)
        return
    for r in stale:
        if r["uc"] in ("UC-01", "UC-02"):
            start(_continue_or_fail, r["run_id"], r["trip_id"])
        else:
            _fail_run(r["run_id"])



def _parse(s):
    return json.loads(s) if s else None


class SessionIn(BaseModel):
    user_id: str


EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=1, max_length=80)
    email: str = Field(max_length=254, pattern=EMAIL)
    password: str = Field(min_length=8, max_length=128)
    preferred_lang: Literal["vi", "en"] = "vi"


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class NarrateIn(BaseModel):
    """Body UC-03: poi_id (UI tự tìm POI gần nhất, không bao giờ gửi toạ độ) và/hoặc câu hỏi."""

    model_config = ConfigDict(extra="forbid")  # gửi kèm lat/lon → 422, không lưu vị trí chính xác
    poi_id: str | None = None
    question: str | None = Field(None, max_length=500)
    lang: Literal["vi", "en"]
    length: Literal["short", "detail"] = "short"


class JournalIn(BaseModel):
    """Body UC-09: nhật ký 1 ngày (scope = day, cần day_index) hoặc tóm tắt cả chuyến (scope = trip)."""

    model_config = ConfigDict(extra="forbid")
    scope: Literal["day", "trip"]
    day_index: int | None = Field(None, ge=0, le=5)
    lang: Literal["vi", "en"] = "vi"


def _sign_in(request: Request, user_id: str):
    request.session.clear()  # phiên mới sau mỗi lần đăng nhập, không mang dữ liệu phiên cũ
    request.session["user_id"] = user_id
    return repo.get_user(user_id)


@app.post("/api/auth/register", status_code=201)
def register(body: RegisterIn, request: Request):
    """Tạo tài khoản (mật khẩu băm scrypt, có salt riêng) rồi đăng nhập luôn."""
    rate_limit(f"register:{request.client.host if request.client else '?'}", 20, 3600)  # chặn bot tạo tài khoản hàng loạt
    name = body.display_name.strip()
    if not name:
        raise HTTPException(422, "Cần tên hiển thị")
    try:
        user_id = repo.create_account(name, body.preferred_lang, body.email.lower(), hash_password(body.password))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email này đã có tài khoản") from None
    return _sign_in(request, user_id)


@app.post("/api/auth/login")
def login(body: LoginIn, request: Request):
    email = body.email.strip().lower()
    # Dò mật khẩu: 10 lần / 15 phút cho mỗi email (sau proxy Vite mọi request cùng IP 127.0.0.1 nên không khoá theo IP)
    rate_limit(f"login:{email}", 10, 900)
    account = repo.account_by_email(email)
    ok = check_password(body.password, account["password_hash"] if account else DUMMY_HASH)
    if not (account and ok):
        raise HTTPException(401, "Email hoặc mật khẩu không đúng")  # không nói rõ sai email hay sai mật khẩu
    return _sign_in(request, account["user_id"])


@app.get("/api/auth/me")
def me(request: Request):
    """Người dùng của phiên hiện tại, chưa đăng nhập → null."""
    user_id = session_user(request)
    return repo.get_user(user_id) if user_id else None


@app.post("/api/session")
def fictional_session(body: SessionIn, request: Request):
    """Chỉ cho test/eval (ALLOW_FICTIONAL_LOGIN=1): vào thẳng bằng user_id hư cấu. PWA đăng nhập qua /api/auth/*."""
    if os.environ.get("ALLOW_FICTIONAL_LOGIN") != "1" or body.user_id not in FICTIONAL_IDS:
        raise HTTPException(404, "Not Found")
    request.session["user_id"] = body.user_id
    return {"user_id": body.user_id}


def check_upcoming(profile: TripProfile | None):
    """Không lập lịch cho ngày đã qua. Chat tự hỏi lại ở intake; đây là chặn cho form và gọi API thẳng."""
    if profile and any(day and day < repo.today() for day in (profile.start_date, profile.end_date)):
        raise HTTPException(422, f"Ngày đi đã qua (hôm nay là {repo.today():%d/%m/%Y}), hãy chọn ngày từ hôm nay trở đi")


@app.post("/api/trips")
def create_trip(profile: TripProfile, user_id: str = Depends(current_user)):
    """Nhận form hồ sơ → tạo trip + trip_profiles v1 (route = plan)."""
    check_upcoming(profile)
    trip_id = repo.create_trip(user_id)
    profile_id = repo.save_profile(trip_id, profile.model_copy(update={"route": "plan", "missing_info": []}))
    return {"trip_id": trip_id, "profile_id": profile_id}


@app.post("/api/trips/{trip_id}/plan")
def plan_trip(trip_id: str, background: bool = False, user_id: str = Depends(current_user)):
    """Chạy graph UC-02 tới bước người dùng duyệt: kết quả có `interrupt` (kind = itinerary_approval) để gửi lại
    qua /resume. Mặc định đồng bộ (1–2 phút); `?background=true` trả ngay {run_id} để PWA mở
    GET /api/runs/{run_id}/stream. Lỗi → 500 kèm run_id để xem trace."""
    own_trip(trip_id, user_id)
    check_upcoming(repo.latest_profile(trip_id)[1])
    repo.query("UPDATE trips SET status = 'planning', updated_at = ? WHERE trip_id = ?", (repo.now(), trip_id))
    if background:
        run_id = repo.create_run("UC-02", trip_id, user_id)
        start(graph.run_uc02, trip_id, user_id, run_id=run_id, approval=True, review=REVIEW)
        return {"run_id": run_id, "status": "running"}
    result = graph.run_uc02(trip_id, user_id, approval=True, review=REVIEW)
    if result["error"]:
        raise HTTPException(500, result)
    return result


@app.get("/api/trips/{trip_id}/approvals")
def list_approvals(trip_id: str, user_id: str = Depends(current_user)):
    """Các câu hỏi / bước duyệt đang chờ người dùng: [{kind, approval_id, data}]. Tải lại trang vẫn thấy."""
    own_trip(trip_id, user_id)
    return graph.pending_approvals(trip_id)


class ResumeIn(BaseModel):
    approval_id: str
    decision: Literal["approved", "rejected", "edited"]
    response: Any = None  # ask_user: câu trả lời; edited: ghi chú sửa; memory_save: các mục được chọn


@app.post("/api/trips/{trip_id}/resume")
def resume_trip(trip_id: str, body: ResumeIn, background: bool = False, user_id: str = Depends(current_user)):
    """Trả lời 1 interrupt → graph chạy tiếp đúng chỗ dừng (đọc checkpoint, backend restart vẫn được).
    `?background=true`: trả ngay {run_id}, theo dõi bằng stream."""
    own_trip(trip_id, user_id)
    if background:
        run_id = graph.claim(trip_id, body.approval_id, body.decision, body.response)
        if run_id is None:
            raise HTTPException(409, "Không có yêu cầu đang chờ với approval_id này (đã trả lời hoặc sai chuyến đi)")
        start(graph.resume_claimed, run_id, trip_id, body.decision, body.response)
        return {"run_id": run_id, "status": "running"}
    result = graph.resume(trip_id, body.approval_id, body.decision, body.response)
    if result is None:
        raise HTTPException(409, "Không có yêu cầu đang chờ với approval_id này (đã trả lời hoặc sai chuyến đi)")
    if result["error"]:
        raise HTTPException(500, result)
    return result


class ReviseIn(BaseModel):
    note: str = Field(min_length=3, max_length=2000)


@app.post("/api/trips/{trip_id}/revise")
def revise_trip(trip_id: str, body: ReviseIn, user_id: str = Depends(current_user)):
    """Sửa lịch trình ĐÃ duyệt (chạy nền, trả {run_id}): lập lại theo ghi chú rồi chờ duyệt lại như lần đầu.
    Người dùng từ chối bản mới thì bản đã duyệt cũ được giữ lại."""
    own_trip(trip_id, user_id)
    it = repo.itinerary_for_trip(trip_id)
    if not it or it["status"] != "approved":
        raise HTTPException(409, "Chỉ sửa được lịch trình đã duyệt")
    if repo.query("SELECT 1 FROM runs WHERE trip_id = ? AND status = 'running'", (trip_id,)):
        raise HTTPException(409, "Agent đang chạy cho chuyến này, chờ xong rồi sửa")
    previous = Itinerary.model_validate(it | {"has_unpriced_item": bool(it["has_unpriced_item"])})
    repo.query("UPDATE trips SET status = 'planning', updated_at = ? WHERE trip_id = ?", (repo.now(), trip_id))
    run_id = repo.create_run("UC-02", trip_id, user_id)
    start(_revise, trip_id, user_id, run_id, previous, body.note.strip())
    return {"run_id": run_id, "status": "running"}


def _revise(trip_id, user_id, run_id, previous, note):
    if graph.run_uc02(trip_id, user_id, run_id=run_id, approval=True, revise=(previous, note), review=REVIEW)["error"]:
        # lượt sửa lỗi trước khi lưu bản mới: bản đã duyệt vẫn là bản hiện hành, trả chuyến về 'approved'
        repo.query("UPDATE trips SET status = 'approved', updated_at = ? WHERE trip_id = ?", (repo.now(), trip_id))


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    # UC-07: mục bộ nhớ dùng cho chuyến này; [] = không dùng, bỏ trống = giữ lựa chọn trước
    memory_ids: list[str] | None = Field(None, max_length=200)
    lang: Literal["vi", "en"] | None = None  # ngôn ngữ giao diện: lịch trình viết theo ngôn ngữ này


@app.post("/api/trips/{trip_id}/messages")
def post_message(trip_id: str, body: MessageIn, user_id: str = Depends(current_user)):
    """UC-01 hội thoại, chạy nền: trả {run_id} ngay, theo dõi bằng GET /api/runs/{run_id}/stream.
    Đang có câu hỏi ask_user thì tin nhắn là câu trả lời (resume); không thì bắt đầu lượt UC-01 mới."""
    own_trip(trip_id, user_id)
    if body.memory_ids is not None:
        store.choose_for_trip(trip_id, body.memory_ids)
    asking = [p for p in graph.pending_approvals(trip_id) if p["kind"] == "ask_user"]
    if asking:
        run_id = graph.claim(trip_id, asking[0]["approval_id"], "approved", body.text)
        if run_id is None:
            raise HTTPException(409, "Câu hỏi vừa được trả lời ở nơi khác, hãy tải lại")
        start(graph.resume_claimed, run_id, trip_id, "approved", body.text)  # node ask_user lưu tin nhắn
    else:
        if repo.query("SELECT 1 FROM runs WHERE trip_id = ? AND status = 'running'", (trip_id,)):
            raise HTTPException(409, "Agent đang trả lời tin trước, chờ xong rồi gửi tiếp")  # lượt mới sẽ xoá checkpoint đang chạy
        repo.add_message(trip_id, user_id, "user", body.text)
        run_id = repo.create_run("UC-01", trip_id, user_id)
        start(graph.run_uc01, trip_id, user_id, run_id=run_id, review=REVIEW, lang=body.lang)
    return {"run_id": run_id, "status": "running"}


@app.get("/api/trips/{trip_id}/itinerary")
def get_itinerary(trip_id: str, user_id: str = Depends(current_user)):
    """Lịch trình mới nhất: slot (kèm tên + lat/lon POI) và vi phạm còn lại."""
    own_trip(trip_id, user_id)
    itinerary = repo.itinerary_for_trip(trip_id)
    if itinerary is None:
        raise HTTPException(404, "Chuyến đi chưa có lịch trình")
    return itinerary


@app.get("/api/memory")
def list_memory(user_id: str = Depends(current_user)):
    """UC-07: bộ nhớ của người dùng trong session (không bao giờ nhận user_id từ request)."""
    return {"items": store.memory_read(user_id), "sensitive_consent": store.active_consent(user_id) is not None}


class MemoryIn(BaseModel):
    value: str = Field(min_length=1, max_length=500)  # mục bộ nhớ được đưa vào prompt planner: chặn chuỗi khổng lồ


@app.post("/api/memory/consent/revoke")
def revoke_consent(user_id: str = Depends(current_user)):
    """Thu hồi đồng ý lưu mục nhạy cảm → xoá mọi mục sensitive."""
    store.revoke_sensitive_consent(user_id)
    return list_memory(user_id)


@app.patch("/api/memory/{memory_id}")
def edit_memory(memory_id: str, body: MemoryIn, user_id: str = Depends(current_user)):
    try:
        found = store.memory_update(user_id, memory_id, body.value)
    except store.MemoryRuleError as e:
        raise HTTPException(422, str(e)) from None
    if not found:
        raise HTTPException(404, "Không tìm thấy mục bộ nhớ")
    return list_memory(user_id)


@app.delete("/api/memory/{memory_id}")
def delete_memory(memory_id: str, user_id: str = Depends(current_user)):
    if not store.memory_delete(user_id, memory_id):
        raise HTTPException(404, "Không tìm thấy mục bộ nhớ")
    return list_memory(user_id)


@app.get("/api/runs/{run_id}/stream")
def stream_run(run_id: str, request: Request, after: int = 0, user_id: str = Depends(current_user)):
    """SSE các bước của 1 lượt chạy (event = kind trong trace, rồi interrupt / done). Xem agent/src/api/stream.py."""
    own_run(run_id, user_id)
    return StreamingResponse(run_events(run_id, after, request.is_disconnected), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})  # fmt: skip


@app.get("/api/runs")
def list_runs(trip_id: str | None = None, run_id: str | None = None, user_id: str = Depends(current_user)):
    """Lượt chạy của người dùng (mới nhất trước, tối đa 100) cho trace viewer; lọc theo trip_id hoặc run_id."""
    return repo.query(
        """SELECT run_id, trip_id, uc, status, started_at, ended_at, tokens_in, tokens_out, cost_usd, latency_ms
           FROM runs WHERE user_id = ? AND (? IS NULL OR trip_id = ?) AND (? IS NULL OR run_id = ?)
           ORDER BY started_at DESC, rowid DESC LIMIT 100""",
        (user_id, trip_id, trip_id, run_id, run_id),
    )


@app.get("/api/runs/{run_id}/trace")
def get_trace(run_id: str, user_id: str = Depends(current_user)):
    """Các bước của 1 lượt chạy (node, tool, skill, LLM) cho panel log."""
    own_run(run_id, user_id)
    rows = repo.query("SELECT * FROM trace_events WHERE run_id = ? ORDER BY seq", (run_id,))
    return [r | {"args": _parse(r["args"]), "result": _parse(r["result"])} for r in rows]


@app.get("/api/pois")
def list_pois(destination_id: str = "hue", category: str | None = None):
    """POI để vẽ bản đồ (dữ liệu công khai, không cần chọn người dùng)."""
    rows = repo.query(
        "SELECT * FROM pois WHERE destination_id = ? AND (? IS NULL OR category = ?) ORDER BY poi_id",
        (destination_id, category, category),
    )
    return [r | {"tags": _parse(r["tags"])} for r in rows]


RESULTS = Path(__file__).resolve().parents[3] / "results"


def summarize_cases(rows):
    """Tổng hợp cases.jsonl của 1 UC: pass rate, token/độ trễ trung bình, tổng chi phí, trung bình từng metric số."""

    def avg(vals):  # bỏ None / chuỗi; bool tính 0/1
        vals = [v for v in vals if isinstance(v, int | float)]
        return sum(vals) / len(vals) if vals else None

    metrics = [r.get("metrics", {}) for r in rows]
    keys = sorted({k for m in metrics for k, v in m.items() if isinstance(v, int | float)})
    return {
        "cases": len(rows),
        "passed": sum(r["passed"] for r in rows),
        "pass_rate": avg([r["passed"] for r in rows]),
        "tokens": avg([r.get("tokens") for r in rows]),
        "cost_usd": sum(r.get("cost") or 0 for r in rows),
        "latency_ms": avg([r.get("latency_ms") for r in rows]),
        "metrics": {k: avg([m.get(k) for m in metrics]) for k in keys},
    }


@app.get("/api/evals")
def eval_results():
    """Kết quả eval đã commit cho trang Eval: {run1: {uc02: {...}, uc11: {...}}, run2: {...}} (từ evals.run --name)."""
    out = {}
    for f in sorted(RESULTS.glob("run*/*/cases.jsonl")):
        rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
        out.setdefault(f.parent.parent.name, {})[f.parent.name] = summarize_cases(rows)
    return out


@app.get("/api/dashboard")
def ops_dashboard(user_id: str = Depends(current_user)):
    """Dashboard vận hành (5 chỉ số Buổi 11) trên các lượt chạy của người dùng: xem agent/src/obs/dashboard.py."""
    with closing(repo.get_conn()) as conn:
        return dashboard([conn], user_id)


@app.post("/api/narrate")
def narrate(body: NarrateIn, user_id: str = Depends(current_user)):
    """UC-03 (P3): thuyết minh có trích dẫn [doc_id §section] theo ngôn ngữ người dùng. Kho không có thông tin →
    out_of_kb = true và câu mẫu. Lỗi → 500 kèm run_id để xem trace."""
    question = (body.question or "").strip() or None
    if not question and not body.poi_id:
        raise HTTPException(422, "Cần poi_id hoặc question")
    if body.poi_id and not repo.query("SELECT 1 FROM pois WHERE poi_id = ?", (body.poi_id,)):
        raise HTTPException(404, "Không tìm thấy POI")
    result = run_uc03(user_id, question, body.poi_id, body.lang, body.length)
    if result["error"]:
        raise HTTPException(500, result)
    return {k: result[k] for k in ("text", "citations", "out_of_kb", "run_id")}


@app.get("/api/trips")
def list_trips(user_id: str = Depends(current_user)):
    """Chuyến đi của người dùng (mới nhất trước) kèm ngày đi/về của hồ sơ mới nhất, cho màn hình Nhật ký."""
    return repo.query(
        """SELECT t.trip_id, t.status, t.created_at, p.start_date, p.end_date FROM trips t
           LEFT JOIN trip_profiles p
             ON p.profile_id = (SELECT MAX(profile_id) FROM trip_profiles WHERE trip_id = t.trip_id)
           WHERE t.user_id = ? ORDER BY t.created_at DESC, t.rowid DESC""",
        (user_id,),
    )


@app.post("/api/trips/{trip_id}/events")
def add_trip_event(trip_id: str, event: TripEvent, user_id: str = Depends(current_user)):
    """UC-09 (P3): ghi 1 sự kiện chuyến đi. trip_id lấy từ URL; vị trí chỉ là poi_id (gửi toạ độ → 422)."""
    own_trip(trip_id, user_id)
    try:
        return {"event_id": repo.add_trip_event(event.model_copy(update={"trip_id": trip_id}))}
    except (ValueError, sqlite3.IntegrityError) as e:  # poi_id/slot_id không tồn tại, event_id của chuyến khác
        raise HTTPException(400, f"Không ghi được sự kiện: {e}") from e


@app.get("/api/trips/{trip_id}/events")
def list_trip_events(trip_id: str, day_index: int | None = None, user_id: str = Depends(current_user)):
    own_trip(trip_id, user_id)
    return repo.trip_events(trip_id, day_index)


@app.post("/api/trips/{trip_id}/journal")
def make_journal(trip_id: str, body: JournalIn, user_id: str = Depends(current_user)):
    """UC-09 (P3): nhật ký ngày / tóm tắt chuyến (nén theo tầng). Trả nội dung, event_ids, total_spent_vnd (tool
    sum_expenses), tokens_before → tokens_after, run_id. Lỗi → 500 kèm run_id."""
    own_trip(trip_id, user_id)
    if (body.scope == "day") != (body.day_index is not None):
        raise HTTPException(422, "scope = day cần day_index; scope = trip không gửi day_index")
    result = run_uc09(trip_id, user_id, body.scope, body.day_index, body.lang)
    if result["error"]:
        raise HTTPException(500, result)
    return result["journal"] | {"run_id": result["run_id"]}
