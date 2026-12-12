"""Quan sát: làm thô toạ độ, che email/SĐT trước khi ghi log + ghi trace ra traces/<run_id>.jsonl
(song song bảng trace_events)."""

import json
import os
import re
from pathlib import Path

COORD_KEYS = {"lat", "lon", "lng", "latitude", "longitude"}
COORD_LISTS = {"coordinates", "center"}  # GeoJSON: [lon, lat]
COORD_PAIR = re.compile(r"(-?\d{1,3}\.\d{3,})(\s*,\s*)(-?\d{1,3}\.\d{3,})")  # "16.4698, 107.5786" trong câu chữ


def is_precise(m):
    """Cặp số < 1 là điểm số/xác suất; cặp cùng đuôi .000 là tiền Việt ("600.000, 50.000"): không phải toạ độ."""
    return min(abs(float(m[1])), abs(float(m[3]))) >= 1 and not (m[1].endswith(".000") and m[3].endswith(".000"))


def mask_coords(obj, _in_coords=False):
    """Làm thô mọi lat/lon còn 2 chữ số thập phân (~1 km). Chỉ dùng cho log/trace, không đổi dữ liệu gửi LLM."""
    if isinstance(obj, dict):
        return {
            k: round(v, 2) if k in COORD_KEYS and isinstance(v, float) else mask_coords(v, k in COORD_LISTS)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [mask_coords(v, _in_coords) for v in obj]
    if _in_coords and isinstance(obj, float):
        return round(obj, 2)
    if isinstance(obj, str):  # LLM chép toạ độ vào lời nhận xét
        return COORD_PAIR.sub(lambda m: f"{float(m[1]):.2f}{m[2]}{float(m[3]):.2f}" if is_precise(m) else m[0], obj)
    return obj


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# ponytail: chỉ bắt số liền (di động 10 số, bàn 11 số, +84...); số viết cách quãng "090 123 4567" chưa che
PHONE = re.compile(r"(?<!\d)(?:\+84|0)\d{9,10}(?!\d)")


def redact(obj):
    """Che email, số điện thoại trong mọi chuỗi trước khi ghi trace (Buổi 11: PII không vào Log/Trace)."""
    if isinstance(obj, str):
        return PHONE.sub("[phone]", EMAIL.sub("[email]", obj))
    if isinstance(obj, dict):
        return {k: redact(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    return obj


def write_jsonl(run_id, event):
    trace_dir = Path(os.environ.get("TRACE_DIR", "traces"))
    trace_dir.mkdir(parents=True, exist_ok=True)
    with open(trace_dir / f"{run_id}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
