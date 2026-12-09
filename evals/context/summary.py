"""Gộp kết quả eval nén context vào README (W11-P3-4). Chạy sau runner chung của P1:
    python -m evals.run --uc context                                   # 3 case → results/context-<thời điểm>/
    python -m evals.context.summary results/context-<thời điểm> [--write-readme]
Đọc cases.jsonl của lần chạy, in và ghi vào evals/context/README.md giữa 2 dấu eval:start/end. Case lỗi 429 ghi riêng,
không tính vào tỉ lệ. Số token là ước lượng của compress.estimate_tokens (cùng thang trước và sau)."""

import argparse
import json
from datetime import datetime
from pathlib import Path

from evals.uc09.summary import END, START, quota_error, write_readme

README = Path(__file__).resolve().parent / "README.md"


def readme_block(rows, measured_at) -> str:
    scored = [r for r in rows if not quota_error(r)]
    m = [r.get("metrics") or {} for r in scored]
    fields_ok, fields_total = sum(x.get("fields_ok", 0) for x in m), sum(x.get("fields_total", 0) for x in m)
    ratios = [x["compression_ratio"] for x in m if x.get("compression_ratio")]
    lines = [START, f"Chạy lúc {measured_at}: **{sum(r['passed'] for r in scored)}/{len(scored)} case pass**"
             + (f" ({len(rows) - len(scored)} case lỗi 429 chưa tính)" if len(scored) < len(rows) else "") + ".", "",
             (f"- Ràng buộc cuối đúng: {fields_ok}/{fields_total} trường; có nén: "
              f"{sum(bool(x.get('compressed')) for x in m)}/{len(scored)} case"),
             f"- Token ước lượng sau / trước: trung bình {round(sum(ratios) / len(ratios), 3) if ratios else '—'}", "",
             "| Case | Kết quả | Tin trước → sau | Token trước → sau | Trường đúng | Lý do |", "|---|---|---|---|---|---|"]  # fmt: skip
    for r in rows:
        x = r.get("metrics") or {}
        msgs = f"{x['messages_before']} → {x['messages_after']}" if x.get("messages_before") else "—"
        tokens = f"{x['tokens_before']} → {x['tokens_after']}" if x.get("tokens_before") else "—"
        verdict = "429" if quota_error(r) else "PASS" if r["passed"] else "FAIL"
        fields = f"{x.get('fields_ok', 0)}/{x.get('fields_total', 0)}"
        lines.append(f"| `{r['case_id']}` | {verdict} | {msgs} | {tokens} | {fields} | {'; '.join(r['reasons']) or '—'} |")
    return "\n".join([*lines, END])


def main():
    ap = argparse.ArgumentParser(description="Gộp kết quả eval nén context (results/context-…) vào README")
    ap.add_argument("folder", help="thư mục kết quả của python -m evals.run --uc context")
    ap.add_argument("--write-readme", action="store_true")
    args = ap.parse_args()
    lines = (Path(args.folder) / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    block = readme_block([json.loads(line) for line in lines if line.strip()], datetime.now().strftime("%Y-%m-%d %H:%M"))
    print(block.replace(START, "").replace(END, "").strip())
    if args.write_readme:
        write_readme(block, README)
        print(f"Đã ghi vào {README}")


if __name__ == "__main__":
    main()
