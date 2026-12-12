// W11-P4-3: bảng eval run1 so với run2. Không gọi mạng; transpile evals.ts như claims.test.mjs.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const source = await readFile(new URL("../src/evals.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
});
const { delta, evalRows, formatValue, mainMetric } = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

// Dạng GET /api/evals (summarize_cases của P1): metrics = trung bình theo case
const uc11 = (passRate, caught, cost, latency) => ({ cases: 24, passed: Math.round(24 * passRate), pass_rate: passRate, tokens: 3600,
  cost_usd: cost, latency_ms: latency, metrics: { wrong: 0.5, wrong_caught: caught, false_alarm: 0, leaked: 0 } });
const DATA = {
  run1: { uc11: uc11(0.9, 0.45, 0.02, 12000), uc02: { cases: 10, passed: 7, pass_rate: 0.7, tokens: null, cost_usd: 0, latency_ms: 900, metrics: {} } },
  run2: { uc11: uc11(1, 0.5, 0.01, 12000), attacks: { cases: 8, passed: 3, pass_rate: 0.375, tokens: 0, cost_usd: 0, latency_ms: 50, metrics: { blocked: 0.375 } } },
};

test("chênh lệch có hướng theo cột: pass rate tăng là tốt, chi phí tăng là xấu", () => {
  const up = delta(0.7, 0.9, "up");
  assert.equal(up.trend, "better");
  assert.ok(Math.abs(up.diff - 0.2) < 1e-9);
  assert.equal(delta(0.01, 0.02, "down").trend, "worse");
  assert.equal(delta(5, 5, "down").trend, "same");
  assert.deepEqual(delta(null, 3, "up"), { diff: null, trend: "na" });
});

test("bảng theo UC: hợp của 2 run, UC chỉ có 1 bên vẫn hiện; chỉ số chính đúng theo UC", () => {
  const rows = evalRows(DATA);
  assert.deepEqual(rows.map((r) => r.uc), ["attacks", "uc02", "uc11"]);
  const u11 = Object.fromEntries(rows[2].cells.map((c) => [c.key, c]));
  assert.equal(u11.main.a, 0.9); // recall = trung bình bắt được / trung bình claim sai
  assert.equal(u11.main.b, 1);
  assert.equal(u11.pass.delta.trend, "better");
  assert.equal(u11.cost.delta.trend, "better"); // chi phí giảm
  assert.equal(u11.latency.delta.trend, "same");
  assert.deepEqual([rows[0].casesA, rows[0].casesB], [null, 8]); // attacks chưa có ở run1
  assert.equal(rows[0].cells.find((c) => c.key === "main").b, 0.375);
  assert.equal(mainMetric("uc02", DATA.run1.uc02), null);
});

test("định dạng: %, điểm %, ms/s, null = gạch ngang", () => {
  assert.equal(formatValue(0.375, "pct"), "37.5 %");
  assert.equal(formatValue(0.2, "pct", true), "+20 điểm %");
  assert.equal(formatValue(-0.05, "pct", true, "en"), "−5 pp");
  assert.equal(formatValue(12000, "ms"), "12.0 s");
  assert.equal(formatValue(850, "ms"), "850 ms");
  assert.equal(formatValue(null, "usd"), "—");
});
