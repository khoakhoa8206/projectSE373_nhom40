"""Gộp kết quả eval UC-09 vào README (W10-P3-3). Chạy sau runner chung của P1:
    python -m evals.run --uc UC-09                                   # 6 case → results/uc09-<thời điểm>/
    python -m evals.uc09.summary results/uc09-<thời điểm> [--write-readme]
Đọc cases.jsonl của lần chạy (mỗi dòng có passed, reasons, metrics của scorer.py), in và ghi vào README giữa 2 dấu
eval:start/end. Case lỗi 429 (hết hạn mức request) ghi riêng, không tính vào tỉ lệ."""

import argparse
import json
from datetime import datetime
from pathlib import Path

from evals.uc09.scorer import CHECKS

HERE = Path(__file__).resolve().parent
README = HERE / "README.md"
START, END = "<!-- eval:start -->", "<!-- eval:end -->"


def quota_error(row) -> bool:
    text = f"{row.get('error') or ''} {' '.join(row.get('reasons', []))}"
    return "429" in text or "RateLimit" in text


def readme_block(rows, measured_at) -> str:
    scored = [r for r in rows if not quota_error(r)]
    passed = sum(r["passed"] for r in scored)
    rate = {c: sum(bool(r.get("metrics", {}).get(c)) for r in scored) for c in CHECKS}
    diffs = [abs(r["metrics"]["total_diff_vnd"]) for r in scored if r.get("metrics", {}).get("total_diff_vnd") is not None]
    lines = [START, f"Chạy lúc {measured_at}: **{passed}/{len(scored)} case pass**"
             + (f" ({len(rows) - len(scored)} case lỗi 429 chưa tính)" if len(scored) < len(rows) else "") + ".", "",
             "- " + ", ".join(f"{c} {rate[c]}/{len(scored)}" for c in CHECKS),
             f"- Lệch tổng chi lớn nhất: {max(diffs) if diffs else '—'} đồng (mục tiêu 0)", "",
             "| Case | Kết quả | Tổng chi | Token trước → sau | Lý do |", "|---|---|---|---|---|"]  # fmt: skip
    for r in rows:
        m = r.get("metrics") or {}
        tokens = f"{m.get('tokens_before')} → {m.get('tokens_after')}" if m.get("tokens_before") else "—"
        total = f"{m['total_spent_vnd']:,}" if m.get("total_spent_vnd") is not None else "—"
        verdict = "429" if quota_error(r) else "PASS" if r["passed"] else "FAIL"
        lines.append(f"| `{r['case_id']}` | {verdict} | {total} | {tokens} | {'; '.join(r['reasons']) or '—'} |")
    return "\n".join([*lines, END])


def write_readme(block, path=README):
    text = Path(path).read_text(encoding="utf-8")
    head, start, rest = text.partition(START)
    if not start or END not in rest:
        raise ValueError(f"{path} thiếu dấu {START} … {END}")
    Path(path).write_text(head + block + rest.partition(END)[2], encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Gộp kết quả eval UC-09 (results/uc09-…) vào README")
    ap.add_argument("folder", help="thư mục kết quả của python -m evals.run --uc UC-09")
    ap.add_argument("--write-readme", action="store_true")
    args = ap.parse_args()
    lines = (Path(args.folder) / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    block = readme_block([json.loads(line) for line in lines if line.strip()], datetime.now().strftime("%Y-%m-%d %H:%M"))
    print(block.replace(START, "").replace(END, "").strip())
    if args.write_readme:
        write_readme(block)
        print(f"Đã ghi vào {README}")


if __name__ == "__main__":
    main()
