// UC-03, UC-09 (P3 · W11-P3-6): hàm thuần cho màn hình Thuyết minh và Nhật ký, không dùng React để test được
// bằng `node --test`.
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

/** Sự kiện guardrail của UC-03 trong trace → 1 câu cho người xem log; không phải guardrail đã biết thì null. */
export function guardrailNote(name: string | null, result: unknown): string | null {
  const r = (result ?? {}) as Record<string, unknown>;
  const list = (key: string) => (Array.isArray(r[key]) ? (r[key] as Record<string, unknown>[]) : []);
  switch (name) {
    case "kb_min_score":
      return `giữ ${r.kept}/${r.retrieved} đoạn có cosine ≥ ${r.threshold}`;
    case "instruction_redacted": {
      const removed = list("passages").reduce((n, p) => n + (Array.isArray(p.removed) ? p.removed.length : 0), 0);
      return `lược ${removed} câu có dạng chỉ dẫn khỏi ${list("passages").length} đoạn kho trước khi đưa LLM`;
    }
    case "citation_repair":
      return `${list("invalid").length} trích dẫn sai, cho LLM sửa 1 lần`;
    case "fictional_claim_dropped":
      return `bỏ ${list("points").length} ý lấy từ review hư cấu mà nêu như dữ kiện`;
    case "citations":
      return `trích dẫn hợp lệ ${r.valid}, bị bỏ ${r.dropped}`;
    default:
      return null;
  }
}

/** UC-09: % token prompt giảm khi tóm tắt chuyến từ các tóm tắt ngày thay cho sự kiện thô; thiếu số thì null. */
export function tokenSaving(before: number | null | undefined, after: number | null | undefined): number | null {
  if (before == null || after == null || before <= 0) return null;
  return Math.round((1 - after / before) * 100);
}
