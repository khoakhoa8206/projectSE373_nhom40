"""Thay ảnh minh hoạ bị TRÙNG giữa các quán (poi_images.csv) bằng ảnh Wikimedia Commons khác, giấy phép mở.

Chạy trên máy có Internet (Commons API, không cần key):

    python -m scripts.fix_duplicate_poi_images                 # xem ứng viên (không đổi gì)
    python -m scripts.fix_duplicate_poi_images --apply         # lấy ứng viên đầu tiên hợp lệ cho mỗi quán
    python -m scripts.fix_duplicate_poi_images --apply --pick "hue-san-may=File title.jpg"   # tự chọn

Mỗi ảnh được nhận khi:
- giấy phép lấy từ metadata Commons (extmetadata LicenseShortName) thuộc: Public domain, CC0, CC BY, CC BY-SA;
- chưa có POI nào khác dùng (so tên file);
- là JPEG; tải bản thu nhỏ rộng 800 px vào web/public/poi/<poi_id>.jpg (giống ảnh hiện có).
Tác giả/giấy phép/URL ghi đúng từ Commons → hiển thị attribution trong app. Sau khi --apply: mở lại PWA xem ảnh,
nếu ảnh không hợp (người, món không liên quan) chạy lại với --pick.
"""

import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from html import unescape
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "destinations" / "hue" / "poi_images.csv"
IMG_DIR = ROOT / "web" / "public" / "poi"
API = "https://commons.wikimedia.org/w/api.php"
UA = "SE373-nhom40-tourguide/1.0 (student project; https://github.com/khoakhoa8206/projectSE373_nhom40)"
OK_LICENSE = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [0-9.]+)", re.IGNORECASE)

# POI cần ảnh mới (giữ nguyên quán còn lại của mỗi cặp trùng) → từ khoá tìm trên Commons, ưu tiên món Huế/món chay
TARGETS = {
    "hue-lac-thanh": ["Nem lụi", "nem lui Hue", "Bánh ram ít", "Hue cuisine"],
    "hue-san-may": ["Vietnamese vegetarian food", "Vegetarian food Vietnam", "Cơm chay", "Đồ chay"],
    "hue-chay-thanh-lieu": ["Bún chay", "Vegetarian pho", "Vietnamese vegetarian", "Đậu hũ chiên"],
}


def api(**params):
    params |= {"format": "json", "formatversion": "2"}
    req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def strip_html(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def info(title):
    data = api(action="query", titles=f"File:{title}", prop="imageinfo", iiprop="url|mime|extmetadata", iiurlwidth=800)
    page = data["query"]["pages"][0]
    if page.get("missing") or "imageinfo" not in page:
        return None
    ii = page["imageinfo"][0]
    meta = ii.get("extmetadata", {})
    lic = strip_html(meta.get("LicenseShortName", {}).get("value"))
    return {
        "title": title,
        "mime": ii.get("mime"),
        "thumb": ii.get("thumburl") or ii.get("url"),
        "source_url": ii.get("descriptionurl"),
        "author": strip_html(meta.get("Artist", {}).get("value")) or "Không rõ",
        "license": lic,
        "license_url": strip_html(meta.get("LicenseUrl", {}).get("value")),
        "ok": ii.get("mime") == "image/jpeg" and bool(OK_LICENSE.match(lic or "")),
    }


def candidates(keywords, used, limit=5):
    seen, out = set(), []
    for kw in keywords:
        res = api(action="query", list="search", srnamespace=6, srlimit=10, srsearch=f"{kw} filetype:bitmap")
        for hit in res["query"]["search"]:
            title = hit["title"].removeprefix("File:")
            if title in seen or title in used:
                continue
            seen.add(title)
            meta = info(title)
            time.sleep(0.2)  # lịch sự với API
            if meta and meta["ok"]:
                out.append(meta)
            if len(out) >= limit:
                return out
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--pick", action="append", default=[], help='poi_id=Tên file Commons (không có "File:")')
    a = ap.parse_args(argv)
    picks = dict(p.split("=", 1) for p in a.pick)
    with CSV_PATH.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    by_id = {r["poi_id"]: r for r in rows}
    used = {r["title"] for r in rows}
    for poi_id, keywords in TARGETS.items():
        print(f"\n== {poi_id} (đang dùng: {by_id[poi_id]['title']})")
        if poi_id in picks:
            meta = info(picks[poi_id])
            if not meta or not meta["ok"]:
                sys.exit(
                    f"  {picks[poi_id]!r}: không có hoặc giấy phép/định dạng không hợp lệ ({meta and meta['license']})"
                )
            cands = [meta]
        else:
            cands = candidates(keywords, used)
        for i, c in enumerate(cands):
            print(f"  [{i}] {c['title']} | {c['license']} | {c['author'][:50]} | {c['source_url']}")
        if not cands:
            print("  Không tìm được ảnh hợp lệ: thử --pick với tên file tự chọn trên commons.wikimedia.org")
            continue
        if a.apply:
            c = cands[0]
            req = urllib.request.Request(c["thumb"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            (IMG_DIR / f"{poi_id}.jpg").write_bytes(data)
            by_id[poi_id].update(
                title=c["title"], author=c["author"], license=c["license"], license_url=c["license_url"],
                source_url=c["source_url"], retrieved_at=datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat(), illustrative="1",
            )  # fmt: skip
            used.add(c["title"])
            print(f"  → đã thay bằng [0] ({len(data) // 1024} KB)")
    if a.apply:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        CSV_PATH.write_text(buf.getvalue(), encoding="utf-8", newline="")
        print("\nĐã ghi poi_images.csv. Chạy: pytest -q tests/test_poi_images_unique.py rồi mở PWA xem ảnh.")
    else:
        print("\n(chưa đổi gì; thêm --apply để thay)")


if __name__ == "__main__":
    main()
