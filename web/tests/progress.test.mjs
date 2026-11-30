// Tiến trình chuyến đi: đếm, bộ lọc, đường đi còn lại, slot đang diễn ra, link ngoài. Transpile progress.ts như geo.test.mjs.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import ts from "typescript";

const source = await readFile(new URL("../src/progress.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
});
const { summary, applyFilter, remainingRoute, current, bookingLinks } = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

const slot = (id, day, start, end, progress = "planned", poi = `p-${id}`) =>
  ({ slot_id: id, day_index: day, slot_date: `2026-12-0${4 + day}`, start_time: start, end_time: end, poi_id: poi, progress });
const SLOTS = [
  slot("b", 1, "10:00", "11:00", "skipped"), slot("a", 1, "08:00", "09:30", "done"), slot("c", 1, "13:00", "15:00"),
  slot("free", 1, "12:00", "13:00", "planned", null), slot("d", 2, "08:00", "10:00"),
];

test("đếm theo trạng thái, điểm kế tiếp theo thứ tự ngày + giờ, bỏ slot tự do", () => {
  const s = summary(SLOTS);
  assert.deepEqual([s.total, s.done, s.skipped, s.planned], [4, 1, 1, 2]);
  assert.equal(s.next.slot_id, "c");
  assert.equal(s.ratio, 0.5);
  assert.equal(summary([]).next, null);
});

test("bộ lọc: tất cả, đã qua (đi + bỏ), chưa đi, theo ngày", () => {
  const ids = (f) => applyFilter(SLOTS, f).map((s) => s.slot_id).sort().join();
  assert.equal(ids("all"), "a,b,c,d,free");
  assert.equal(ids("done"), "a,b");
  assert.equal(ids("todo"), "c,d,free");
  assert.equal(ids("day:2"), "d");
});

test("đường còn lại: từ điểm đã đi gần nhất qua các điểm chưa đi; bỏ qua không nằm trên đường; đi hết thì không vẽ", () => {
  const day1 = SLOTS.filter((s) => s.day_index === 1);
  assert.deepEqual(remainingRoute(day1).map((s) => s.slot_id), ["a", "free", "c"]);
  assert.deepEqual(remainingRoute([slot("x", 1, "08:00", "09:00", "done")]), []);
  assert.deepEqual(remainingRoute([slot("y", 1, "08:00", "09:00")]).map((s) => s.slot_id), ["y"]);
});

test("slot đang diễn ra theo giờ máy", () => {
  assert.equal(current(SLOTS, "2026-12-05", "13:30").slot_id, "c");
  assert.equal(current(SLOTS, "2026-12-05", "15:00"), null); // hết giờ là xong
  assert.equal(current(SLOTS, "2026-12-07", "13:30"), null);
});

test("link ngoài chỉ chứa tên địa điểm, theo loại điểm", () => {
  const hotel = bookingLinks("La Résidence", "lodging").map((l) => l.url);
  assert.ok(hotel[0].startsWith("https://www.google.com/maps/dir/") && hotel.some((u) => u.includes("booking.com")));
  assert.ok(hotel.every((u) => u.includes(encodeURIComponent("La Résidence, Huế"))));
  assert.ok(bookingLinks("Đại Nội", "attraction").some((l) => l.url.includes("klook.com")));
  assert.equal(bookingLinks("Bún bò", "food").length, 2);
});
