import { useState, type FormEvent } from "react";
import type { Decision, InterruptPayload, MemoryItem } from "../api";
import { t } from "../i18n";
import { interest } from "../ui";
import "./components.css";

type Submit = (decision: Decision, response: unknown) => void;

/** Thẻ duyệt dùng chung cho mọi interrupt, hiển thị theo payload.kind. Chỉ thu quyết định, màn hình tự gọi
 * resume(tripId, {approval_id, decision, response}). response theo kind:
 *   ask_user           approved + {field: câu trả lời}
 *   itinerary_approval approved + null · edited + ghi chú cần sửa · rejected + lý do (hoặc null)
 *   memory_save        approved (giữ hết) / edited (bỏ bớt) / rejected (không lưu gì) + [key các mục được chọn] */
export default function ApprovalCard({ payload, onSubmit, busy = false }: { payload: InterruptPayload; onSubmit: Submit; busy?: boolean }) {
  if (payload.kind === "ask_user") return <AskUser key={payload.approval_id} questions={payload.data.questions} conflicts={payload.data.conflicts} onSubmit={onSubmit} busy={busy} />;
  if (payload.kind === "itinerary_approval") return <ItineraryApproval key={payload.approval_id} onSubmit={onSubmit} busy={busy} />;
  return <MemorySave key={payload.approval_id} items={payload.data.items} onSubmit={onSubmit} busy={busy} />;
}

function AskUser({ questions, conflicts = [], onSubmit, busy }: {
  questions: { field: string; text: string }[];
  conflicts?: unknown[];
  onSubmit: Submit;
  busy: boolean;
}) {
  const shown = questions.slice(0, 3); // hợp đồng: tối đa 3 câu mỗi lần hỏi
  const [answers, setAnswers] = useState<Record<string, string>>({});

  function submit(e: FormEvent) {
    e.preventDefault();
    onSubmit("approved", Object.fromEntries(shown.map((q) => [q.field, (answers[q.field] ?? "").trim()])));
  }

  return (
    <form className="approval" onSubmit={submit} aria-label={t("Agent cần bạn trả lời", "The agent needs your answer")}>
      <h2>{t("Agent cần bạn trả lời", "The agent needs your answer")}</h2>
      {conflicts.length > 0 && (
        <ul className="warn small">
          {conflicts.map((c, i) => (
            <li key={i}>{typeof c === "string" ? c : JSON.stringify(c)}</li>
          ))}
        </ul>
      )}
      {shown.map((q, i) => (
        <label key={q.field}>
          {q.text}
          <input required autoFocus={i === 0} value={answers[q.field] ?? ""} onChange={(e) => setAnswers({ ...answers, [q.field]: e.target.value })} />
        </label>
      ))}
      <div className="approval-actions">
        <button type="submit" className="primary" disabled={busy}>{t("Gửi trả lời", "Send answer")}</button>
      </div>
    </form>
  );
}

function ItineraryApproval({ onSubmit, busy }: { onSubmit: Submit; busy: boolean }) {
  const [note, setNote] = useState("");
  const text = note.trim();
  return (
    <section className="approval" aria-label={t("Duyệt lịch trình", "Approve itinerary")}>
      <h2>{t("Duyệt lịch trình", "Approve itinerary")}</h2>
      <p className="small">{t("Xem lịch trình ở trên. Duyệt để chốt, hoặc ghi chú điều cần sửa để agent lập lại.", "Review the itinerary above. Approve to lock it in, or note what to change and the agent will replan.")}</p>
      <label>
        {t("Ghi chú", "Note")} <small>({t("bắt buộc khi yêu cầu sửa", "required when requesting changes")})</small>
        <textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder={t("vd bỏ Lăng Khải Định, thêm nghỉ trưa", "e.g. drop the Tomb of Khai Dinh, add a lunch break")} />
      </label>
      <div className="approval-actions">
        <button className="primary" disabled={busy} onClick={() => onSubmit("approved", null)}>{t("Duyệt", "Approve")}</button>
        <button disabled={busy || !text} onClick={() => onSubmit("edited", text)}>{t("Sửa", "Request changes")}</button>
        <button className="danger" disabled={busy} onClick={() => onSubmit("rejected", text || null)}>{t("Từ chối", "Reject")}</button>
      </div>
    </section>
  );
}

function MemorySave({ items, onSubmit, busy }: { items: MemoryItem[]; onSubmit: Submit; busy: boolean }) {
  // Mục nhạy cảm (dị ứng, sức khoẻ…) mặc định KHÔNG chọn: người dùng phải tự tick mới lưu
  const [keep, setKeep] = useState(() => new Set(items.filter((m) => m.sensitivity !== "sensitive").map((m) => m.key)));
  const toggle = (key: string) =>
    setKeep((s) => {
      const next = new Set(s);
      if (!next.delete(key)) next.add(key);
      return next;
    });
  const save = () => onSubmit(keep.size === items.length ? "approved" : "edited", [...keep]);

  return (
    <section className="approval" aria-label={t("Lưu vào bộ nhớ", "Save to memory")}>
      <h2>{t("Lưu vào bộ nhớ cho chuyến sau?", "Save to memory for your next trip?")}</h2>
      <ul className="memory">
        {items.map((m) => (
          <li key={m.key}>
            <label>
              <input type="checkbox" checked={keep.has(m.key)} onChange={() => toggle(m.key)} />
              {interest(m.value)}
              {m.sensitivity === "sensitive" && <span className="tag warn">{t("nhạy cảm, chỉ lưu khi bạn chọn", "sensitive, saved only if you tick it")}</span>}
            </label>
          </li>
        ))}
      </ul>
      <div className="approval-actions">
        <button className="primary" disabled={busy || keep.size === 0} onClick={save}>{t("Lưu mục đã chọn", "Save selected")}</button>
        <button disabled={busy} onClick={() => onSubmit("rejected", [])}>{t("Không lưu gì", "Save nothing")}</button>
      </div>
    </section>
  );
}
