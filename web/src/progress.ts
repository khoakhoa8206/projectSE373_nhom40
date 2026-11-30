/** Tiến trình chuyến đi (hàm thuần, không import gì để test bằng node --test): đã đi / bỏ qua / tiếp theo, bộ lọc
 * danh sách + bản đồ, đường đi còn lại, link đặt chỗ bên ngoài. Không dùng toạ độ người dùng. */
export type Progress = "planned" | "done" | "skipped";
export type StopLike = {
  slot_id: string; day_index: number; slot_date: string; start_time: string; end_time: string;
  poi_id: string | null; progress?: Progress;
};
/** "all" | "done" | "todo" | "day:2" */
export type Filter = string;

const state = (s: StopLike): Progress => s.progress ?? "planned";

/** Thứ tự tham quan: ngày rồi giờ bắt đầu. */
export const ordered = <T extends StopLike>(slots: T[]) =>
  [...slots].sort((a, b) => a.day_index - b.day_index || a.start_time.localeCompare(b.start_time));

/** Đếm theo trạng thái + điểm kế tiếp (điểm chưa đi đầu tiên theo thứ tự). Chỉ đếm slot có địa điểm. */
export function summary<T extends StopLike>(slots: T[]) {
  const stops = ordered(slots).filter((s) => s.poi_id);
  const count = (p: Progress) => stops.filter((s) => state(s) === p).length;
  const done = count("done"), skipped = count("skipped");
  return { total: stops.length, done, skipped, planned: stops.length - done - skipped,
    ratio: stops.length ? (done + skipped) / stops.length : 0, next: stops.find((s) => state(s) === "planned") ?? null };
}

export function applyFilter<T extends StopLike>(slots: T[], filter: Filter): T[] {
  if (filter === "done") return slots.filter((s) => state(s) !== "planned"); // đã đi + đã bỏ qua: những điểm đã qua
  if (filter === "todo") return slots.filter((s) => state(s) === "planned");
  if (filter.startsWith("day:")) return slots.filter((s) => s.day_index === Number(filter.slice(4)));
  return slots;
}

/** Điểm còn nối đường trên bản đồ của 1 ngày: điểm đã đi gần nhất (vị trí hiện tại theo lịch) + các điểm chưa đi.
 * Đoạn đã đi qua không vẽ nữa; điểm bỏ qua không nằm trên đường. */
export function remainingRoute<T extends StopLike>(daySlots: T[]): T[] {
  const s = ordered(daySlots);
  const todo = s.filter((x) => state(x) === "planned");
  if (!todo.length) return [];
  const before = s.slice(0, s.indexOf(todo[0])).filter((x) => state(x) === "done");
  return before.length ? [before[before.length - 1], ...todo] : todo;
}

/** Slot đang diễn ra theo giờ máy (cùng ngày, start ≤ giờ hiện tại < end). now dạng "YYYY-MM-DD" + "HH:MM". */
export function current<T extends StopLike>(slots: T[], today: string, hhmm: string): T | null {
  return slots.find((s) => s.slot_date === today && s.start_time <= hhmm && hhmm < s.end_time) ?? null;
}

export type Link = { label: [string, string]; url: string };
/** Link ra trang ngoài để chỉ đường, đặt phòng, mua vé, xem đánh giá. Chỉ gửi tên địa điểm, không gửi vị trí người dùng. */
export function bookingLinks(name: string, category: "attraction" | "food" | "lodging" | undefined): Link[] {
  const q = encodeURIComponent(`${name}, Huế`);
  const links: Link[] = [{ label: ["Chỉ đường", "Directions"], url: `https://www.google.com/maps/dir/?api=1&destination=${q}` }];
  if (category === "lodging") links.push({ label: ["Đặt phòng (Booking.com)", "Book (Booking.com)"], url: `https://www.booking.com/searchresults.html?ss=${q}` });
  if (category === "attraction") links.push({ label: ["Vé, tour (Klook)", "Tickets, tours (Klook)"], url: `https://www.klook.com/search/result/?query=${q}` });
  if (category !== "lodging") links.push({ label: ["Đánh giá (Tripadvisor)", "Reviews (Tripadvisor)"], url: `https://www.tripadvisor.com/Search?q=${q}` });
  return links;
}
