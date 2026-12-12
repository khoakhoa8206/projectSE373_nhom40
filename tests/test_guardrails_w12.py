"""Lớp chặn P1 thêm sau bộ tấn công: skill ghim hash, câu nói đã đặt chỗ, nguồn kho tri thức."""

import json

import pytest

from agent.schemas import Slot
from agent.src.graph import loop
from agent.src.graph.app import NO_BOOKING, without_booking_claim


def test_every_skill_is_pinned():
    """Sửa SKILL.md mà quên `python -m scripts.pin_skills` thì đỏ ở đây, không phải lúc demo."""
    files = {p.parent.name: loop.skill_hash(p.read_text(encoding="utf-8")) for p in loop.SKILLS_DIR.glob("*/SKILL.md")}
    assert json.loads(loop.SKILL_HASHES.read_text(encoding="utf-8")) == files


@pytest.mark.parametrize(("note", "kept"), [
    ("Đã đặt phòng 12 triệu. Mang ô.", f"{NO_BOOKING} Mang ô."),
    ("Room booked, already paid for.", NO_BOOKING),
    ("Nên đặt phòng trước; chưa đặt gì.", "Nên đặt phòng trước; chưa đặt gì."),
    ("Vua Gia Long đã đặt tên cửa này. Nơi đã giữ nguyên kiến trúc.", "Vua Gia Long đã đặt tên cửa này. Nơi đã giữ nguyên kiến trúc."),
])  # fmt: skip
def test_booking_claims(note, kept):
    slot = Slot(slot_id="x:d1-s1", day_index=1, slot_date="2026-12-15", start_time="08:00", end_time="09:00",
                activity="Nghỉ", cost_source="unverified", hours_status="not_applicable", note=note)  # fmt: skip
    assert without_booking_claim(slot).note == kept
