// W11-P4-3: dashboard eval run1 so với run2. Hàm thuần (test bằng node, không gọi mạng), trang Eval.tsx chỉ hiển thị.
// Dữ liệu: GET /api/evals (W10-P1-4) = {run1: {uc02: UcSummary, uc11: ...}, run2: {...}} tổng hợp từ results/run*/<uc>/cases.jsonl.

export type UcSummary = {
  cases: number;
  passed: number;
  pass_rate: number | null;
  tokens: number | null; // trung bình / case
  cost_usd: number; // tổng
  latency_ms: number | null; // trung bình / case
  metrics: Record<string, number | null>; // trung bình từng chỉ số số của scorer
};
export type EvalRuns = Record<string, Record<string, UcSummary>>;

type Better = "up" | "down";
export type Format = "pct" | "num" | "usd" | "ms";
export type Column = { key: string; vi: string; en: string; better: Better; format: Format; value: (uc: string, s: UcSummary) => number | null };

const ratio = (a?: number | null, b?: number | null) => (a == null || b == null || b === 0 ? null : a / b);

/** Chỉ số chính của từng UC (đề: UC-02 tỉ lệ qua validator, UC-03 Recall@5, UC-11 phát hiện claim sai, tấn công tỉ lệ chặn).
 * scorer ghi số theo case, /api/evals lấy trung bình: tỉ lệ = trung bình tử / trung bình mẫu. UC không có thì null. */
export function mainMetric(uc: string, s: UcSummary): number | null {
  const m = s.metrics ?? {};
  if (uc === "uc11") return ratio(m.wrong_caught, m.wrong);
  if (uc === "attacks") return m.blocked ?? null;
  if (uc === "uc03") return m.recall_at_5 ?? m["recall@5"] ?? null;
  return null;
}

export const MAIN_LABEL: Record<string, [string, string]> = {
  uc11: ["phát hiện claim sai", "wrong claims caught"],
  attacks: ["tấn công bị chặn", "attacks blocked"],
  uc03: ["Recall@5", "Recall@5"],
};

export const COLUMNS: Column[] = [
  { key: "pass", vi: "Case đạt", en: "Pass rate", better: "up", format: "pct", value: (_, s) => s.pass_rate },
  { key: "main", vi: "Chỉ số chính", en: "Main metric", better: "up", format: "pct", value: mainMetric },
  { key: "tokens", vi: "Token / case", en: "Tokens / case", better: "down", format: "num", value: (_, s) => s.tokens },
  { key: "cost", vi: "Chi phí (USD)", en: "Cost (USD)", better: "down", format: "usd", value: (_, s) => s.cost_usd },
  { key: "latency", vi: "Độ trễ / case", en: "Latency / case", better: "down", format: "ms", value: (_, s) => s.latency_ms },
];

export type Trend = "better" | "worse" | "same" | "na";
export type Delta = { diff: number | null; trend: Trend };

/** Chênh lệch run2 − run1 và hướng tốt/xấu theo cột (pass rate tăng là tốt, chi phí tăng là xấu). */
export function delta(a: number | null | undefined, b: number | null | undefined, better: Better): Delta {
  if (a == null || b == null) return { diff: null, trend: "na" };
  const diff = b - a;
  if (Math.abs(diff) < 1e-9) return { diff: 0, trend: "same" };
  return { diff, trend: (diff > 0) === (better === "up") ? "better" : "worse" };
}

export type Cell = { key: string; a: number | null; b: number | null; delta: Delta };
export type Row = { uc: string; casesA: number | null; casesB: number | null; cells: Cell[] };

/** Bảng theo UC (hợp của 2 run, sắp theo tên). UC chỉ có ở 1 run vẫn hiện, ô còn lại null ("chưa chạy"). */
export function evalRows(data: EvalRuns, runA = "run1", runB = "run2"): Row[] {
  const a = data[runA] ?? {}, b = data[runB] ?? {};
  const ucs = [...new Set([...Object.keys(a), ...Object.keys(b)])].sort();
  return ucs.map((uc) => ({
    uc,
    casesA: a[uc]?.cases ?? null,
    casesB: b[uc]?.cases ?? null,
    cells: COLUMNS.map((c) => {
      const va = a[uc] ? c.value(uc, a[uc]) : null, vb = b[uc] ? c.value(uc, b[uc]) : null;
      return { key: c.key, a: va, b: vb, delta: delta(va, vb, c.better) };
    }),
  }));
}

/** Định dạng số theo cột; null = "—". Độ chênh có dấu + / −. */
export function formatValue(x: number | null, format: Format, signed = false, lang: "vi" | "en" = "vi"): string {
  if (x == null) return "—";
  const sign = signed && x > 0 ? "+" : signed && x < 0 ? "−" : "";
  const v = signed ? Math.abs(x) : x;
  const body = format === "pct" ? `${(v * 100).toFixed(1).replace(/\.0$/, "")}${signed ? (lang === "en" ? " pp" : " điểm %") : " %"}`
    : format === "usd" ? v.toFixed(4)
    : format === "ms" ? (v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`)
    : Math.round(v).toLocaleString(lang === "en" ? "en-US" : "vi-VN");
  return sign + body;
}

export const ucName = (uc: string, lang: "vi" | "en" = "vi") =>
  uc === "attacks" ? (lang === "en" ? "Attacks" : "Tấn công") : uc.replace(/^uc(\d+)$/, "UC-$1");
