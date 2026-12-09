// UC-03 (P3 · W11-P3-6): hàm thuần cho màn hình Thuyết minh, không dùng React để test được bằng `node --test`.
import type { Citation } from "./api";

/** Trích dẫn backend ghép cuối mỗi ý (agent/src/nodes/narrate.py, compose): [doc_id §section]. */
export const MARKER = /\[([a-z0-9-]+-(?:vi|en)-\d{2}) §([^\]]+)\]/g;

/** Nhãn backend gắn trước ý lấy từ review hư cấu (narrate.py, OPINION): giao diện thay bằng thẻ riêng. */
export const OPINION = {
  vi: "Theo một review hư cấu trong kho (ý kiến, không phải dữ kiện): ",
  en: "According to a fictional review in the knowledge base (opinion, not fact): ",
};

export type Part =
  | { kind: "text"; text: string }
  | { kind: "cite"; doc_id: string; section: string; citation: Citation | null };

/** Tách 1 dòng câu trả lời thành chữ và trích dẫn. Trích dẫn khớp `citations` (doc_id, section) thì có source_url,
 * quote để gắn link; không khớp thì `citation = null` (giao diện hiện chữ thường, không bịa link). */
export function splitCitations(line: string, citations: Citation[]): Part[] {
  const parts: Part[] = [];
  let last = 0;
  for (const m of line.matchAll(MARKER)) {
    const at = m.index ?? 0;
    if (at > last) parts.push({ kind: "text", text: line.slice(last, at) });
    const citation = citations.find((c) => c.doc_id === m[1] && c.section === m[2]) ?? null;
    parts.push({ kind: "cite", doc_id: m[1], section: m[2], citation });
    last = at + m[0].length;
  }
  if (last < line.length) parts.push({ kind: "text", text: line.slice(last) });
  return parts;
}

/** Ý lấy từ review hư cấu: bỏ câu nhãn ở đầu dòng (giao diện hiện bằng thẻ “Review hư cấu”), trả cờ `opinion`. */
export function opinionLine(line: string): { opinion: boolean; text: string } {
  for (const prefix of Object.values(OPINION)) {
    if (line.startsWith(prefix)) return { opinion: true, text: line.slice(prefix.length) };
  }
  return { opinion: false, text: line };
}
