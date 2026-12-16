"""UC-01: trích hồ sơ qua harness, kiểm route bằng code; không phụ thuộc checkpointer của P1.
Hội thoại dài vượt CONTEXT_BUDGET_TOKENS thì nén các lượt cũ trước khi trích (W11-P3-3, agent/src/memory/compress.py)."""

import json
import re
import unicodedata
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, model_validator

from agent.db import repo
from agent.schemas import TripProfile
from agent.src.graph.loop import AgentLoopLimitError, agent_loop, load_skill
from agent.src.memory.compress import compress, context_budget, llm_summarizer

MAX_DAYS, MAX_PEOPLE = 5, 6


def dmy(day: date) -> str:
    return day.strftime("%d/%m/%Y")


class IntakeResult(BaseModel):
    profile: TripProfile
    destination_text: str | None
    conflicts: list[str]
    # Câu hỏi thông tin trong tin nhắn cuối ("mùa nào đẹp", "món gì ngon"): node trả lời bằng kho có trích nguồn
    question: str | None = None
    # Phần trò chuyện trong tin nhắn cuối không phải dữ kiện chuyến đi hay câu hỏi về Huế: code trả lời bằng REPLIES
    chat: Literal["greeting", "thanks", "about", "booking", "off_topic"] | None = None
    trip_update: bool = True  # tin nhắn cuối có thêm/sửa dữ kiện chuyến đi hoặc bảo lập lịch không

    @model_validator(mode="before")
    @classmethod
    def keep_business_conflicts(cls, value):
        """Không để LLM tự sửa mâu thuẫn chắc chắn thành giá trị mà người dùng chưa chọn."""
        if not isinstance(value, dict) or not isinstance(value.get("profile"), dict):
            return value
        data = dict(value)
        profile = dict(data["profile"])
        conflicts = data.get("conflicts")
        if not isinstance(conflicts, list) or any(not isinstance(item, str) for item in conflicts):
            return value  # lỗi cấu trúc phải qua vòng sửa schema
        en, found = profile.get("language") == "en", []  # found: lý do do code tìm ra, người dùng đọc được
        try:
            start = date.fromisoformat(profile["start_date"]) if profile.get("start_date") else None
            end = date.fromisoformat(profile["end_date"]) if profile.get("end_date") else None
        except (ValueError, TypeError):
            return value
        today, days = repo.today(), (end - start).days + 1 if start and end else 1
        if past := next((d for d in (start, end) if d and d < today), None):
            found.append(f"start_date/end_date: {dmy(past)} is in the past (today is {dmy(today)})" if en
                         else f"start_date/end_date: ngày {dmy(past)} đã qua rồi, hôm nay là {dmy(today)}")
        elif days < 1:
            found.append(f"start_date/end_date: the return date {dmy(end)} is before the start date {dmy(start)}" if en
                         else f"start_date/end_date: ngày về {dmy(end)} đứng trước ngày đi {dmy(start)}")
        if days > MAX_DAYS:
            found.append(f"start_date/end_date: {dmy(start)} to {dmy(end)} is {days} days, I can plan at most {MAX_DAYS}" if en
                         else f"start_date/end_date: từ {dmy(start)} đến {dmy(end)} là {days} ngày, mình chỉ lập lịch tối đa {MAX_DAYS} ngày")
        if found:
            profile.update(start_date=None, end_date=None)
        for field, name in (("adults", ("số người lớn", "the number of adults")), ("budget_total_vnd", ("ngân sách", "the budget"))):
            if type(profile.get(field)) is int and profile[field] <= 0:
                found.append(f"{field}: {name[en]} " + ("must be greater than 0" if en else "phải lớn hơn 0"))
                profile[field] = None
        children = profile.get("children", [])
        people = (profile.get("adults") or 0) + len(children) if isinstance(children, list) else 0
        if type(profile.get("adults")) is int and people > MAX_PEOPLE:
            found.append(f"adults: your group has {people} people, I can plan for at most {MAX_PEOPLE}" if en
                         else f"adults: đoàn có {people} người, mình chỉ lập lịch cho nhóm tối đa {MAX_PEOPLE} người")
            profile["adults"] = None
        if isinstance(children, list) and any(
            isinstance(child, dict) and type(child.get("age")) is int and not 0 <= child["age"] <= 17
            for child in children
        ):
            found.append("children: children's ages must be 0–17" if en else "children: tuổi trẻ em phải trong khoảng 0–17")
            profile["children"] = []
        # Code đã nêu lý do cho một trường thì bỏ câu LLM viết về cùng trường, tránh báo 2 lần một lỗi
        covered = {field for item in found for field in item.split(":")[0].split("/")}
        data.update(profile=profile, conflicts=found + [c for c in conflicts if not any(field in c for field in covered)])
        return data


QUESTIONS = {
    "start_date": ("Bạn khởi hành ngày nào (ngày/tháng/năm)?", "What is your start date (day/month/year)?"),
    "end_date": ("Bạn về ngày nào, hoặc đi mấy ngày (tối đa 5)?", "When do you return, or how many days (at most 5)?"),
    "adults": ("Có bao nhiêu người lớn?", "How many adults are travelling?"),
    "budget_total_vnd": ("Ngân sách tổng bằng VND là bao nhiêu?", "What is your total budget in VND?"),
    "children": ("Bạn xác nhận lại tuổi các trẻ nhé?", "Please confirm the children's ages."),
    "hard_constraints": ("Bạn làm rõ thông tin mâu thuẫn nhé?", "Please clarify the conflicting information."),
}

LABELS = {"start_date": ("ngày đi", "start date"), "end_date": ("ngày về", "end date"), "adults": ("số người lớn", "adults"),
          "budget_total_vnd": ("ngân sách", "budget"), "children": ("trẻ em", "children"),
          "hard_constraints": ("yêu cầu", "requirements")}  # fmt: skip
# Câu trả lời soạn sẵn cho phần ngoài chuyến đi: không để LLM tự trả lời câu ngoài phạm vi
REPLIES = {
    "greeting": ("Chào bạn! Mình là Cố Đô Guide, trợ lý du lịch Huế.", "Hi! I'm Co Do Guide, your Hue travel assistant."),
    "thanks": ("Không có gì, cần gì về Huế bạn cứ nhắn mình.", "You're welcome. Message me any time about Hue."),
    "about": (
        ("Mình là Cố Đô Guide, trợ lý AI về du lịch Huế. Mình trả lời câu hỏi về điểm tham quan, món ăn, thời tiết, đi lại "
         "ở Huế (có trích nguồn) và lập lịch trình 1 đến 5 ngày cho nhóm tối đa 6 người."),
        ("I'm Co Do Guide, an AI assistant for travel in Hue. I answer questions about sights, food, weather and getting "
         "around (with sources) and plan trips of 1 to 5 days for up to 6 people.")),
    "booking": (
        ("Mình không đặt phòng, đặt vé hay thanh toán thay bạn được. Mình chỉ gợi ý và lập lịch trình, bạn tự đặt với nơi "
         "cung cấp nhé."),
        ("I can't book rooms or tickets or take payments. I can suggest places and plan the itinerary; please book with "
         "the provider directly.")),
    "off_topic": (
        ("Câu này nằm ngoài phạm vi của mình nên mình không trả lời được. Mình chỉ hỗ trợ du lịch Huế: điểm tham quan, "
         "món ăn, thời tiết, đi lại và lập lịch trình."),
        ("That's outside what I can help with. I only cover travel in Hue: sights, food, weather, getting around and "
         "trip planning.")),
}  # fmt: skip
HUE = re.compile(r"(?:(?:thanh pho|tp\.?|co do|thua thien|tinh)[ -]*)*hue(?: city)?(?:,? viet ?nam)?")


def _normalized(text):
    return " ".join("".join(c for c in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
                            if unicodedata.category(c) != "Mn").split())


def merge_user_turns(messages) -> list:
    """Người dùng nhắn 2–3 tin liền nhau trước khi agent trả lời: gộp thành 1 tin để đọc như một yêu cầu."""
    merged = []
    for message in messages:
        if merged and message["role"] == merged[-1]["role"] == "user":
            merged[-1] = merged[-1] | {"content": f"{merged[-1]['content']}\n{message['content']}"}
        else:
            merged.append(message)
    return merged


def noted(profile: TripProfile) -> str:
    """Những gì agent đã hiểu, để người dùng thấy và sửa nếu sai."""
    en = profile.language == "en"
    items = [(profile.start_date, lambda v: f"from {dmy(v)}" if en else f"đi {dmy(v)}"),
             (profile.end_date, lambda v: f"to {dmy(v)}" if en else f"về {dmy(v)}"),
             (profile.adults, lambda v: f"{v} adult{'s' * (v > 1)}" if en else f"{v} người lớn"),
             (profile.children, lambda v: ("children aged " if en else "trẻ em ") + ", ".join(str(c.age) for c in v) + " tuổi" * (not en)),
             (profile.budget_total_vnd, lambda v: f"budget {v:,} VND" if en else f"ngân sách {v:,} đ".replace(",", "."))]  # fmt: skip
    return ", ".join(show(value) for value, show in items if value)


def readable(conflict: str, en: bool) -> str:
    """'end_date: ...' → câu cho người dùng: bỏ tên trường ở đầu, đổi tên trường còn sót trong câu."""
    text = re.sub(r"^[a-z_]+(?:\s*[/,]\s*[a-z_]+)*\s*:\s*", "", conflict.strip())
    for field, label in LABELS.items():
        text = text.replace(field, label[en])
    return text[:1].upper() + text[1:300]


def clock() -> str:
    """Mốc thời gian cho LLM: model không tự biết hôm nay là ngày nào; liệt kê 14 ngày tới để khỏi tính nhầm thứ."""
    names, today = ("T2", "T3", "T4", "T5", "T6", "T7", "CN"), repo.today()
    coming = ", ".join(f"{names[d.weekday()]} {d}" for d in (today + timedelta(days=i) for i in range(1, 15)))
    return f"Hôm nay là {names[today.weekday()]} {today} (giờ Việt Nam). 14 ngày tới: {coming}."


def route_intake(result: IntakeResult) -> dict:
    """Hàm thuần: tối đa 3 câu, route do code quyết định, không lưu DB hoặc gọi LLM."""
    profile = result.profile.model_copy(deep=True)
    language = int(profile.language == "en")
    extra = {"question": (result.question or "").strip() or None, "chat": result.chat,
             "trip_update": result.trip_update or not (result.question or result.chat)}  # fmt: skip
    destination = _normalized(result.destination_text or "")  # không nhắc nơi nào = Huế, app chỉ có Huế
    if destination and not HUE.fullmatch(destination):
        profile.route, profile.missing_info = "unsupported", []
        place = result.destination_text.strip()[:60]
        return {"profile": profile, "route": profile.route, "questions": [], "conflicts": result.conflicts, **extra, "message": (
            f"Hiện chỉ hỗ trợ Huế, mình chưa có dữ liệu đã kiểm chứng cho {place}. Nếu bạn đổi sang đi Huế thì nhắn mình nhé.",
            f"I only support Hue for now and have no verified data for {place}. If you'd like to visit Hue instead, let me know.",
        )[language]}
    missing = [field for field in ("start_date", "end_date", "adults", "budget_total_vnd")
               if getattr(profile, field) is None]
    for conflict in result.conflicts:
        fields = [field for field in QUESTIONS if field in conflict]
        # Số ngày xung đột với khoảng ngày: chưa biết người dùng sẽ sửa đầu nào.
        if any(field in fields for field in ("start_date", "end_date")) and re.search(
            r"\b(?:\d+\s*(?:ngay|days?)|duration|so ngay|thoi luong)\b", _normalized(conflict)
        ):
            fields = list(dict.fromkeys(["start_date", "end_date", *fields]))
        if not fields:
            fields = ["start_date", "end_date"] if any(
                token in _normalized(conflict) for token in ("ngay", "date", "duration", "day")
            ) else ["hard_constraints"]
        for field in fields:
            if field not in missing:
                missing.append(field)
            if field in {"start_date", "end_date", "adults", "budget_total_vnd"}:
                setattr(profile, field, None)
            elif field == "children":
                profile.children = []
    profile.route = "ask_user" if missing else "plan"
    profile.missing_info = missing
    questions = [{"field": field, "text": QUESTIONS[field][language]} for field in missing[:3]]
    return {"profile": profile, "route": profile.route, "questions": questions,
            "conflicts": result.conflicts, "message": "", "noted": noted(profile),
            "reasons": [readable(c, bool(language)) for c in result.conflicts], **extra}


def extract_intake(messages, client, run_id, usage, lang=None) -> dict:
    """Một lần đầu + tối đa hai lần sửa schema; input chỉ là hội thoại, không nhận gold/eval."""
    skill = f"{load_skill('trip-intake', run_id, 'intake')}\n\n{clock()}"
    try:
        result = agent_loop(client, skill, json.dumps(messages, ensure_ascii=False), [], IntakeResult,
                            run_id, "intake", usage, max_turns=3)
    except AgentLoopLimitError as error:
        raise ValueError("UC-01: schema vẫn sai sau 3 lượt (tối đa 2 lần sửa); không lập lịch.") from error
    if lang:  # ngôn ngữ giao diện người dùng đang chọn thắng ngôn ngữ LLM đoán từ tin nhắn
        result.profile.language = lang
    return route_intake(result)


def intake(state, client, usage) -> dict:
    """Adapter node: đọc messages đúng trip/user; P1 nối questions vào interrupt và resume."""
    if not repo.query("SELECT 1 FROM trips WHERE trip_id=? AND user_id=?", (state["trip_id"], state["user_id"])):
        raise ValueError("Không tìm thấy chuyến đi của người dùng.")
    messages = repo.query(
        "SELECT role, content FROM messages WHERE trip_id=? AND user_id=? ORDER BY created_at, rowid",
        (state["trip_id"], state["user_id"]),
    )
    if len(merged := merge_user_turns(messages)) < len(messages):
        repo.log_event(state["run_id"], "intake", "guardrail", name="messages_merged",
                       result={"messages_before": len(messages), "messages_after": len(merged)})
        messages = merged
    _, current = repo.latest_profile(state["trip_id"])  # ràng buộc đã chốt: chép nguyên vào tin tóm tắt nếu phải nén
    messages = compress(messages, context_budget(), summarize=llm_summarizer(client, state["run_id"], usage),
                        profile=current.model_dump(mode="json") if current else None, run_id=state["run_id"])
    result = extract_intake(messages, client, state["run_id"], usage, state.get("lang"))
    repo.log_event(state["run_id"], "intake", "guardrail", name="intake_result",
                   result={**result, "profile": result["profile"].model_dump(mode="json")})
    if result["route"] == "plan" and result["trip_update"]:  # chỉ hỏi thêm/tán gẫu thì hồ sơ cũ giữ nguyên
        result["profile_id"] = repo.save_profile(state["trip_id"], result["profile"], state["run_id"])
    return result
