// W11-P4-3: dashboard eval run1 so với run2 (đọc GET /api/evals của P1, không thêm thư viện biểu đồ).
import { useEffect, useState } from "react";
import { api, type ApiError } from "../api";
import { COLUMNS, MAIN_LABEL, evalRows, formatValue, ucName, type Delta, type EvalRuns } from "../evals";
import { getLang, t } from "../i18n";
import { Empty, Skeleton } from "../ui";

const TREND = {
  better: ["▲", "tốt hơn", "better"],
  worse: ["▼", "kém hơn", "worse"],
  same: ["＝", "không đổi", "unchanged"],
  na: ["", "", ""],
} as const;

function Change({ d, format }: { d: Delta; format: (typeof COLUMNS)[number]["format"] }) {
  if (d.trend === "na") return <span className="muted">—</span>;
  const [icon, vi, en] = TREND[d.trend];
  return (
    <span className={`eval-delta ${d.trend}`}>
      <span aria-hidden="true">{icon} </span>
      {formatValue(d.diff, format, true, getLang())} <span className="tiny">({t(vi, en)})</span>
    </span>
  );
}

export default function EvalPage() {
  const [data, setData] = useState<EvalRuns | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<EvalRuns>("/evals").then(setData).catch((e: ApiError) => setError(e.message));
  }, []);

  const lang = getLang();
  const rows = data ? evalRows(data) : [];
  return (
    <div className="wrap page">
      <h1>{t("Kết quả eval: run #1 so với run #2", "Eval results: run #1 vs run #2")}</h1>
      <p className="muted">
        {t("Số lấy từ results/run1 và results/run2 (python -m evals.run --name run1 / run2). Cột chênh lệch = run #2 − run #1; mũi tên và chữ cho biết tốt hơn hay kém hơn theo từng chỉ số (chi phí, độ trễ giảm là tốt).",
          "Numbers come from results/run1 and results/run2 (python -m evals.run --name run1 / run2). Change = run #2 − run #1; the arrow and label say whether each metric got better or worse (lower cost and latency are better).")}
      </p>
      {error && <p className="error" role="alert">{t("Không tải được kết quả eval: ", "Could not load eval results: ")}{error}</p>}
      {!data && !error && <Skeleton rows={4} />}
      {data && rows.length === 0 && (
        <Empty title={t("Chưa có kết quả eval nào được commit", "No committed eval results yet")}>
          <p className="muted">{t("Chạy `python -m evals.run --all --name run1` rồi commit thư mục results/run1.", "Run `python -m evals.run --all --name run1` and commit results/run1.")}</p>
        </Empty>
      )}
      {rows.length > 0 && (
        <div className="eval-scroll" tabIndex={0} aria-label={t("Bảng kết quả eval, cuộn ngang được", "Eval results table, scrolls horizontally")}>
          <table className="eval-table">
            <caption className="sr-only">{t("Kết quả eval theo UC, run #1 và run #2", "Eval results per use case, run #1 and run #2")}</caption>
            <thead>
              <tr>
                <th scope="col" rowSpan={2}>UC</th>
                {COLUMNS.map((c) => <th key={c.key} scope="colgroup" colSpan={3}>{t(c.vi, c.en)}</th>)}
              </tr>
              <tr>
                {COLUMNS.flatMap((c) => [
                  <th key={`${c.key}-a`} scope="col">#1</th>,
                  <th key={`${c.key}-b`} scope="col">#2</th>,
                  <th key={`${c.key}-d`} scope="col">{t("Chênh", "Change")}</th>,
                ])}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.uc}>
                  <th scope="row">
                    {ucName(r.uc, lang)}
                    <div className="tiny muted">
                      {r.casesA ?? "—"} / {r.casesB ?? "—"} case{MAIN_LABEL[r.uc] && <> · {t(...MAIN_LABEL[r.uc])}</>}
                    </div>
                  </th>
                  {r.cells.flatMap((cell, i) => {
                    const fmt = COLUMNS[i].format;
                    return [
                      <td key={`${cell.key}-a`}>{r.casesA == null ? <span className="muted">{t("chưa chạy", "not run")}</span> : formatValue(cell.a, fmt, false, lang)}</td>,
                      <td key={`${cell.key}-b`}>{r.casesB == null ? <span className="muted">{t("chưa chạy", "not run")}</span> : formatValue(cell.b, fmt, false, lang)}</td>,
                      <td key={`${cell.key}-d`}><Change d={cell.delta} format={fmt} /></td>,
                    ];
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
