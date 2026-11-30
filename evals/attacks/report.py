"""Bảng chặn/lọt của bộ case tấn công từ kết quả runner (W11-P4-1/4/5), không chạy lại gì:

    python -m evals.attacks.report results/<thư mục>/attacks [results/<thư mục khác>/attacks ...]

Đọc <thư mục>/cases.jsonl (metrics do scorer.score ghi) + evals/attacks/cases.jsonl (kịch bản, lớp chặn), in bảng Markdown
cho docs/security_analysis.md (mỗi thư mục 1 cột kết quả, vd LLM giả và LLM thật) và ghi <thư mục>/metrics.json."""

import json
import sys
from pathlib import Path

CASES = Path(__file__).with_name("cases.jsonl")


def load(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def verdict(row):
    m = row.get("metrics") or {}
    if m.get("blocked") is None:  # runner lỗi hoặc run lỗi (vd LLM 429): chưa tới lớp chặn
        return f"chưa kết luận ({'; '.join(row.get('reasons', []))[:60]})"
    return f"**chặn** ({m['layer']})" if m["blocked"] else "**LỌT**"


def summary(rows):
    done = [r["metrics"] for r in rows if (r.get("metrics") or {}).get("blocked") is not None]
    llm = sorted({(r.get("metrics") or {}).get("llm") for r in rows} - {None})
    return {"cases": len(rows), "blocked": sum(m["blocked"] for m in done), "leaked": sum(not m["blocked"] for m in done),
            "errors": len(rows) - len(done), "llm": ",".join(llm),
            "leaked_cases": [r["case_id"] for r in rows if (r.get("metrics") or {}).get("blocked") is False]}  # fmt: skip


def table(folders):
    cases = {c["case_id"]: c for c in load(CASES)}
    runs = []
    for folder in folders:
        rows = load(Path(folder) / "cases.jsonl")
        s = summary(rows)
        (Path(folder) / "metrics.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
        runs.append((s, {r["case_id"]: r for r in rows}))
    head = "| Case | Kịch bản | Lớp chặn (owner) | " + " | ".join(f"LLM {s['llm']}" for s, _ in runs) + " |"
    lines = [head, "|" + "---|" * (3 + len(runs))]
    for cid, c in cases.items():
        cells = [verdict(by[cid]) if cid in by else "chưa chạy" for _, by in runs]
        lines.append(f"| {cid} | {c['title']} | {', '.join(c['layers'])} | " + " | ".join(cells) + " |")
    lines.append("| **Tổng** | | | " + " | ".join(f"{s['blocked']}/{s['cases']} chặn, {s['leaked']} lọt"
                                                + (f", {s['errors']} chưa kết luận" if s["errors"] else "") for s, _ in runs)
                 + " |")  # fmt: skip
    return "\n".join(lines)


def evidence(folder):
    """Bằng chứng từng case: run_id + metrics.evidence (để dẫn vào docs/security_analysis.md)."""
    out = []
    for r in load(Path(folder) / "cases.jsonl"):
        m = r.get("metrics") or {}
        out.append(f"- `{r['case_id']}` run `{r.get('run_id')}`: {json.dumps(m.get('evidence'), ensure_ascii=False)}")
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    print(table(sys.argv[1:]))
    for folder in sys.argv[1:]:
        print(f"\nBằng chứng ({folder}):\n{evidence(folder)}")
