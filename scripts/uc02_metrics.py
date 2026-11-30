"""W10-P2-2 · Bảng số đo UC-02 từ kết quả eval đã chạy (không gọi LLM).

    python -m scripts.uc02_metrics results/run1/uc02            # in bảng markdown để dán vào docs/uc-02.md
    python -m scripts.uc02_metrics results/run1/uc02 --days 3   # chỉ tính lịch trình 3 ngày cho độ trễ

Đọc results/<run>/uc02/cases.jsonl (evals/run.py ghi, có "metrics" từ scorer.run_metrics).
Chi phí: lấy cost_usd OpenRouter trả về (model ':free' = 0). Có thể ghi đè đơn giá để ước tính model trả phí:
    --usd-per-1m-in 0.10 --usd-per-1m-out 0.40
"""

import argparse
import json
import statistics
import sys
from pathlib import Path


def pct(values, q):
    if not values:
        return None
    values = sorted(values)
    k = (len(values) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def summarize(rows, days=None, usd_in=None, usd_out=None):
    ms = [r for r in rows if r.get("metrics")]
    lat_rows = [r for r in ms if days is None or r["metrics"].get("n_days") == days]
    lat = [r["metrics"]["latency_ms"] for r in lat_rows if r["metrics"].get("latency_ms") is not None]
    rounds = [r["metrics"]["rounds"] for r in ms if r["metrics"].get("rounds") is not None]

    def cost(m):
        if usd_in is not None and usd_out is not None:
            return (m.get("prompt_tokens") or 0) / 1e6 * usd_in + (m.get("completion_tokens") or 0) / 1e6 * usd_out
        return m.get("cost_usd") or 0.0

    costs = [cost(r["metrics"]) for r in ms]
    models = sorted({x for r in ms for x in r["metrics"].get("models", [])})
    passed = sum(bool(r.get("passed")) for r in rows)
    return {
        "cases": len(rows),
        "passed": passed,
        "pass_rate": passed / len(rows) if rows else None,
        "latency_n": len(lat),
        "latency_mean_s": statistics.mean(lat) / 1000 if lat else None,
        "latency_p50_s": pct(lat, 0.5) / 1000 if lat else None,
        "latency_p95_s": pct(lat, 0.95) / 1000 if lat else None,
        "rounds_mean": statistics.mean(rounds) if rounds else None,
        "tokens_in_mean": statistics.mean(r["metrics"].get("prompt_tokens") or 0 for r in ms) if ms else None,
        "tokens_out_mean": statistics.mean(r["metrics"].get("completion_tokens") or 0 for r in ms) if ms else None,
        "cost_mean_usd": statistics.mean(costs) if costs else None,
        "models": models,
        "failed": [(r["case_id"], "; ".join(r.get("reasons", []))) for r in rows if not r.get("passed")],
    }


def fmt(v, nd=1):
    return "—" if v is None else f"{v:.{nd}f}"


def markdown(s, days, source, price_note):
    lines = [
        f"Nguồn: `{source}` · {s['cases']} case · model: {', '.join(s['models']) or 'chưa ghi'} · {price_note}",
        "",
        "| Chỉ số | Giá trị |",
        "|---|---|",
        f"| Tỉ lệ qua (scorer) | {s['passed']}/{s['cases']} ({fmt((s['pass_rate'] or 0) * 100, 0)}%) |",
        f"| Độ trễ TB{' lịch ' + str(days) + ' ngày' if days else ''} (n={s['latency_n']}) | {fmt(s['latency_mean_s'])} s |",
        f"| Độ trễ p50 / p95 | {fmt(s['latency_p50_s'])} s / {fmt(s['latency_p95_s'])} s |",
        f"| Số vòng planner TB (≤ 4) | {fmt(s['rounds_mean'], 2)} |",
        f"| Token vào / ra TB | {fmt(s['tokens_in_mean'], 0)} / {fmt(s['tokens_out_mean'], 0)} |",
        f"| Chi phí TB / lịch trình | {fmt(s['cost_mean_usd'], 5)} USD |",
    ]
    if s["failed"]:
        lines += ["", "Case fail:", ""] + [f"- **{c}**: {r}" for c, r in s["failed"]]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("result_dir")
    ap.add_argument("--days", type=int)
    ap.add_argument("--usd-per-1m-in", type=float)
    ap.add_argument("--usd-per-1m-out", type=float)
    a = ap.parse_args(argv)
    path = Path(a.result_dir) / "cases.jsonl"
    if not path.exists():
        sys.exit(f"Không thấy {path}: chạy `python -m evals.run --uc UC-02 --name run1` trước.")
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    s = summarize(rows, a.days, a.usd_per_1m_in, a.usd_per_1m_out)
    note = (
        f"đơn giá ước tính {a.usd_per_1m_in}/{a.usd_per_1m_out} USD mỗi 1M token vào/ra"
        if a.usd_per_1m_in is not None
        else "chi phí = cost_usd OpenRouter trả về (model :free = 0)"
    )
    print(markdown(s, a.days, path, note))


if __name__ == "__main__":
    main()
