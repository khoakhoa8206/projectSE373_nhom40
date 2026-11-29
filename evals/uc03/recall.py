"""Đo Recall@5 của retriever UC-03 trên evals/uc03/narration_qa.jsonl. Cần model thật nên chạy trên máy dev:
    python -m evals.uc03.recall               # in kết quả, lưu results/uc03-recall-<thời điểm>.json
    python -m evals.uc03.recall --write-readme --label "<bước>"  # ghi số đo + 1 dòng lịch sử vào evals/uc03/README.md
    python -m evals.uc03.recall --plain-embed --write-readme      # đối chứng: embed nội dung chunk, không ghép tiêu đề
    python -m evals.uc03.recall --compare --write-readme          # đo cùng lúc các cách truy xuất (VARIANTS)
Tạo DB tạm (schema + POI Huế) → ingest kho thật (dùng lại kb/index nếu nội dung không đổi) → top-5 cho từng câu.
Recall@5 = trung bình |gold ∩ top-5| / |gold| trên các câu có gold (khớp theo (doc_id, section)); Hit@5 = tỉ lệ câu có
ít nhất 1 gold trong top-5. Câu gold = [] (ngoài kho) không tính recall, chỉ ghi điểm top-1 để chọn ngưỡng out-of-KB.
--plain-embed dựng index riêng trong thư mục tạm (kb/index không bị ghi đè) và chỉ thêm dòng lịch sử, không thay số đo
chính trong README."""

import argparse
import json
import os
import statistics
import tempfile
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from agent.db import repo
from agent.db.init import init_db
from agent.src.nodes.narrate import DEFAULT_MIN_SCORE
from agent.src.rag import ingest as ing
from agent.src.rag import retriever
from scripts.check_destination import POI_PATH, check_pois

HERE = Path(__file__).resolve().parent
QA_PATH = HERE / "narration_qa.jsonl"
README = HERE / "README.md"
START, END = "<!-- recall:start -->", "<!-- recall:end -->"
HISTORY_START, HISTORY_END = "<!-- recall-history:start -->", "<!-- recall-history:end -->"
HISTORY_GROUPS = ("same_lang", "cross_en_vi", "cross_vi_en", "poi", "comparison")
VARIANTS = {  # tên → tham số của retriever.search; "hybrid" là cấu hình node thuyết minh đang dùng
    "vector": {"mode": "vector"},
    "bm25": {"mode": "bm25"},
    "hybrid": {},
    "hybrid, pool 50": {"pool": 50},
    "hybrid, vector theo từng ngôn ngữ": {"per_lang": True},
}


def load_cases(path=QA_PATH) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def retrieve(case, k=5, **variant) -> list[dict]:
    """Như cách node narrate gọi: có poi_id thì lọc tài liệu của POI trước, không có kết quả thì tìm toàn kho."""
    rows = retriever.search(case["question"], poi_id=case["poi_id"], k=k, **variant) if case.get("poi_id") else []
    return rows or retriever.search(case["question"], k=k, **variant)


def _stats(values, pick):
    return {"n": len(values), pick: round(max(values) if pick == "max" else min(values), 4),
            "median": round(statistics.median(values), 4)} if values else {"n": 0}


def evaluate(cases, k=5, **variant) -> dict:
    rows, threshold = [], float(os.environ.get("KB_MIN_SCORE", DEFAULT_MIN_SCORE))
    for case in cases:
        found = retrieve(case, k, **variant)
        top = [(r["doc_id"], r["section"]) for r in found]
        gold = [(g["doc_id"], g["section"]) for g in case["gold"]]
        hits = [item for item in gold if item in top]
        rows.append({"case_id": case["case_id"], "category": case.get("category", ""), "lang": case["lang"],
                     "question": case["question"], "in_kb": bool(gold),
                     "recall": len(hits) / len(gold) if gold else None, "hit": bool(hits) if gold else None,
                     "top1_score": round(max(r["score"] for r in found), 4) if found else None,
                     "top": [f"{d} §{s}" for d, s in top], "scores": [round(r["score"], 4) for r in found],
                     "ranks": [[r.get("vector_rank"), r.get("bm25_rank")] for r in found],
                     "gold_below_threshold": sum(1 for r in found if (r["doc_id"], r["section"]) in gold
                                                 and r["score"] < threshold),
                     "missing": [f"{d} §{s}" for d, s in gold if (d, s) not in top]})  # fmt: skip
    in_kb = [r for r in rows if r["in_kb"]]
    by_category = {}
    for r in in_kb:
        by_category.setdefault(r["category"], []).append(r["recall"])
    summary = {
        "k": k, "cases": len(rows), "in_kb": len(in_kb), "out_of_kb": len(rows) - len(in_kb),
        "recall_at_k": round(statistics.fmean(r["recall"] for r in in_kb), 4) if in_kb else None,
        "hit_at_k": round(statistics.fmean(r["hit"] for r in in_kb), 4) if in_kb else None,
        "recall_by_category": {c: round(statistics.fmean(v), 4) for c, v in sorted(by_category.items())},
        "top1_in_kb": _stats([r["top1_score"] for r in in_kb if r["top1_score"] is not None], "min"),
        "top1_out_of_kb": _stats([r["top1_score"] for r in rows if not r["in_kb"] and r["top1_score"] is not None],
                                 "max"),
        "gold_below_threshold": {"threshold": threshold, "n": sum(r["gold_below_threshold"] for r in in_kb)},
    }  # fmt: skip
    return {"summary": summary, "cases": rows}


def compare_table(results) -> list[str]:
    """Bảng so sánh các cách truy xuất trong cùng 1 lần đo (cùng index, cùng bộ câu hỏi)."""
    lines = ["| Cách truy xuất | Recall@5 | Hit@5 | " + " | ".join(HISTORY_GROUPS) + " |",
             "|---|---|---|" + "---|" * len(HISTORY_GROUPS)]  # fmt: skip
    for name, result in results.items():
        s = result["summary"]
        groups = " | ".join(str(s["recall_by_category"].get(g, "—")) for g in HISTORY_GROUPS)
        lines.append(f"| {name} | **{s['recall_at_k']}** | {s['hit_at_k']} | {groups} |")
    return lines


def readme_block(result, info, measured_at, compared=None) -> str:
    s = result["summary"]
    head = (f"Đo lúc {measured_at} · model `{info['model']}` · {info['documents']} tài liệu, {info['chunks']} chunk · "
            f"{s['in_kb']} câu có gold + {s['out_of_kb']} câu ngoài kho · cấu hình đang chạy: **hybrid** "
            f"(top-{retriever.POOL} vector + top-{retriever.POOL} BM25, RRF k={retriever.RRF_K}).")
    lines = [START, head, "", *([*compare_table(compared), ""] if compared else []),
             f"- **Recall@{s['k']} = {s['recall_at_k']}**, Hit@{s['k']} = {s['hit_at_k']}",
             "- Recall theo nhóm: " + ", ".join(f"{c} {v}" for c, v in s["recall_by_category"].items()),
             (f"- Cosine cao nhất trong top-{s['k']} (điểm node thuyết minh so với `KB_MIN_SCORE`): câu có gold "
              f"{s['top1_in_kb']}; câu ngoài kho {s['top1_out_of_kb']}; gold trong top-{s['k']} nhưng cosine < "
              f"{s['gold_below_threshold']['threshold']} (bị node lọc): {s['gold_below_threshold']['n']}"), "",
             "Câu chưa lấy đủ gold trong top-5:", ""]  # fmt: skip
    misses = [r for r in result["cases"] if r["in_kb"] and r["recall"] < 1]
    lines += [f"- `{r['case_id']}` ({r['category']}) {r['question']} → thiếu {', '.join(r['missing'])}; top-1: "
              f"{r['top'][0] if r['top'] else '—'}" for r in misses] or ["- (không có)"]
    return "\n".join([*lines, END])


def write_readme(block, path=README):
    """Thay đoạn giữa 2 dấu recall:start/end trong README bằng số đo mới, giữ nguyên phần còn lại."""
    text = Path(path).read_text(encoding="utf-8")
    head, start, rest = text.partition(START)
    if not start or END not in rest:
        raise ValueError(f"{path} thiếu dấu {START} … {END}")
    Path(path).write_text(head + block + rest.partition(END)[2], encoding="utf-8")


def history_row(summary, label, measured_at) -> str:
    """1 dòng bảng lịch sử: thời điểm · bước · Recall@5 · Hit@5 · recall từng nhóm câu hỏi."""
    groups = [str(summary["recall_by_category"].get(g, "—")) for g in HISTORY_GROUPS]
    return f"| {measured_at} | {label} | **{summary['recall_at_k']}** | {summary['hit_at_k']} | {' | '.join(groups)} |"


def append_history(row, path=README):
    """Thêm 1 dòng vào cuối bảng giữa 2 dấu recall-history:start/end (các lần đo trước giữ nguyên)."""
    text = Path(path).read_text(encoding="utf-8")
    head, end, tail = text.partition(HISTORY_END)
    if not end or HISTORY_START not in head:
        raise ValueError(f"{path} thiếu dấu {HISTORY_START} … {HISTORY_END}")
    Path(path).write_text(head.rstrip("\n") + "\n" + row + "\n" + end + tail, encoding="utf-8")


def plain_embed_text(doc, chunk):
    """Đối chứng cho W10-P3-4: embed nguyên nội dung chunk, không ghép tiêu đề + tên mục."""
    return chunk["text"]


def main():
    load_dotenv()
    ap = argparse.ArgumentParser(description="Đo Recall@5 của retriever UC-03 (cần model embedding thật)")
    ap.add_argument("--write-readme", action="store_true", help="ghi số đo vào evals/uc03/README.md")
    ap.add_argument("--label", default="đo lại", help="tên bước ghi vào bảng lịch sử, vd \"W10-P3-5 hybrid\"")
    ap.add_argument("--plain-embed", action="store_true", help="đối chứng: embed không ghép tiêu đề + tên mục")
    ap.add_argument("--compare", action="store_true", help="đo thêm các cách truy xuất khác (VARIANTS) để so sánh")
    ap.add_argument("-k", type=int, default=5)
    args = ap.parse_args()
    label = f"{args.label} · không ghép tiêu đề (đối chứng)" if args.plain_embed else args.label
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        os.environ["DB_PATH"] = str(Path(tmp) / "recall.db")
        os.environ.setdefault("TRACE_DIR", str(Path(tmp) / "traces"))
        if args.plain_embed:  # index riêng: không ghi đè kb/index đang dùng cho app
            os.environ["KB_INDEX_DIR"] = str(Path(tmp) / "index")
            ing.embed_text = plain_embed_text
        init_db()
        repo.save_hue_pois(check_pois(POI_PATH))
        info = ing.ingest()
        result = evaluate(load_cases(), args.k)
        compared = {name: evaluate(load_cases(), args.k, **v) for name, v in VARIANTS.items()} if args.compare else None
    measured_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    out = Path("results") / f"uc03-recall-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result | {"ingest": info, "measured_at": measured_at, "label": label,
                                        "compared": compared}, ensure_ascii=False, indent=1), encoding="utf-8")  # fmt: skip
    block = readme_block(result, info, measured_at, compared)
    print(block.replace(START, "").replace(END, "").strip(), f"\nChi tiết: {out}", sep="\n")
    if args.write_readme:
        if not args.plain_embed:  # số đo chính trong README luôn là cấu hình đang chạy thật
            write_readme(block)
        for name, res in (compared or {"": result}).items():
            if not compared or name != "hybrid":  # --compare: mỗi cách 1 dòng; "hybrid" trùng số đo chính
                append_history(history_row(res["summary"], f"{label} · {name}" if name else label, measured_at))
        if compared:
            append_history(history_row(result["summary"], f"{label} · hybrid (đang chạy)", measured_at))
        print(f"Đã ghi số đo vào {README}")


if __name__ == "__main__":
    main()
