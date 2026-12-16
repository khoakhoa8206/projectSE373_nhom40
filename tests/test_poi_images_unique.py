"""Không có 2 POI dùng cùng 1 ảnh (trùng tên file Commons hoặc trùng nội dung file trong web/public/poi)."""

import csv
import hashlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROWS = list(csv.DictReader((ROOT / "data/destinations/hue/poi_images.csv").open(encoding="utf-8")))


def _dups(key):
    groups = defaultdict(list)
    for r in ROWS:
        groups[key(r)].append(r["poi_id"])
    return {k: v for k, v in groups.items() if len(v) > 1}


def test_no_shared_commons_file():
    dups = _dups(lambda r: r["title"])
    assert not dups, f"Ảnh trùng (chạy python -m scripts.fix_duplicate_poi_images --apply): {dups}"


def test_no_identical_image_bytes():
    def digest(r):
        path = ROOT / "web/public" / r["file"].lstrip("/")
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else r["poi_id"]

    dups = _dups(digest)
    assert not dups, f"File ảnh giống hệt nhau: {list(dups.values())}"


def test_every_image_has_license_and_source():
    for r in ROWS:
        assert r["license"].strip() and r["author"].strip() and r["retrieved_at"].strip(), r["poi_id"]
        if r["license"].startswith("Unlicensed"):  # ảnh sưu tầm chưa xin phép: không được ghi nguồn hay giấy phép giả
            assert not r["source_url"] and not r["license_url"], r["poi_id"]
        elif r["license"].startswith("Permission"):  # ảnh do cơ quan cho phép: nguồn là trang của họ, không phải Commons
            assert r["source_url"].startswith("https://"), r["poi_id"]
        else:
            assert r["source_url"].startswith(("https://commons.wikimedia.org/", "https://www.flickr.com/photos/")), r["poi_id"]
