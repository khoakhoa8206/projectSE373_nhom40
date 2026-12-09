import { useState, type FormEvent } from "react";
import { api, type ApiError, type TripDetail } from "../api";
import { tokenSaving } from "../narration";
import { Empty, localIso, Skeleton, vnd } from "../ui";
import "./narrate-journal.css";

// UC-09 (P3): tab “Nhật ký” của trang chuyến đi (Trip.tsx). Ghi chi tiêu / ghi chú, tóm tắt ngày hoặc cả chuyến
// (POST /api/trips/{trip_id}/journal). Tổng chi do tool sum_expenses cộng; token prompt trước → sau lấy từ usage của LLM.

type Journal = TripDetail["journal"][number];
type Building = { scope: "day" | "trip"; day: number } | null;
const LANG_NAME = { vi: "tiếng Việt", en: "English" };

/** Token prompt của tóm tắt chuyến: trước = đưa toàn bộ sự kiện thô, sau = chỉ đưa các tóm tắt ngày (nén theo tầng). */
function TokenBars({ before, after }: { before: number; after: number }) {
  const saving = tokenSaving(before, after);
  const width = (n: number) => `${Math.max(4, Math.min(100, (n / Math.max(before, after)) * 100))}%`;
  return (
    <div className="token-bars" aria-label={`Token prompt ${before} xuống ${after}`}>
      <p className="small"><b>Token prompt: {before} → {after}</b>{saving !== null && ` (${saving >= 0 ? "giảm" : "tăng"} ${Math.abs(saving)}%)`}</p>
      <div className="token-bar"><span style={{ width: width(before) }} /><small>Sự kiện thô: {before}</small></div>
      <div className="token-bar after"><span style={{ width: width(after) }} /><small>Tóm tắt ngày: {after}</small></div>
      <p className="muted tiny">Số lấy từ usage của từng request LLM, không ước lượng. Tầng 2 chỉ đọc tóm tắt ngày, không đọc lại sự kiện thô.</p>
    </div>
  );
}

export function JournalTab({ d, tripId, reload, llm }: { d: TripDetail; tripId: string; reload: () => void; llm: boolean }) {
  const days = [...new Set(d.itinerary!.slots.map((s) => s.day_index))];
  const [day, setDay] = useState(days[0]);
  const [kind, setKind] = useState<"expense" | "note">("expense");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [lang, setLang] = useState<"vi" | "en">("vi");
  const [error, setError] = useState<{ message: string; runId: string | null } | null>(null);
  const [building, setBuilding] = useState<Building>(null);
  const [saving, setSaving] = useState(false);

  async function add(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    const body = kind === "expense"
      ? { event_type: "expense", amount_vnd: Number(amount), payload: { category: "other", ...(note ? { label: note } : {}) } }
      : { event_type: "note", payload: { text: note } };
    try {
      await api(`/trips/${tripId}/events`, { json: { occurred_at: localIso(), day_index: day, ...body } });
      setAmount("");
      setNote("");
      reload();
    } catch (err) {
      setError({ message: (err as ApiError).message, runId: null });
    } finally {
      setSaving(false);
    }
  }
  async function build(scope: "day" | "trip") {
    setBuilding({ scope, day });
    setError(null);
    try {
      await api(`/trips/${tripId}/journal`, { json: scope === "day" ? { scope, day_index: day, lang } : { scope, lang } });
      reload();
    } catch (err) {
      const e = err as ApiError;
      setError({ message: e.message, runId: (e.detail as { run_id?: string } | undefined)?.run_id ?? null });
    } finally {
      setBuilding(null);
    }
  }
  const trip = d.journal.find((j) => j.scope === "trip" && j.lang === lang);
  const dayJournals = d.journal.filter((j) => j.scope === "day" && j.lang === lang);
  const other = lang === "vi" ? "en" : "vi";
  const hasOther = d.journal.some((j) => j.lang === other);
  return (
    <div className="journal">
      <form className="journal-form" onSubmit={add}>
        <h3>Ghi vào nhật ký</h3>
        <label>Ngày
          <select value={day} onChange={(e) => setDay(Number(e.target.value))}>{days.map((x) => <option key={x} value={x}>Ngày {x}</option>)}</select>
        </label>
        <label>Loại
          <select value={kind} onChange={(e) => setKind(e.target.value as typeof kind)}><option value="expense">Chi tiêu</option><option value="note">Ghi chú</option></select>
        </label>
        {kind === "expense" && <label>Số tiền (VND)<input type="number" min={0} required value={amount} onChange={(e) => setAmount(e.target.value)} /></label>}
        <label>Nội dung<input maxLength={500} required={kind === "note"} value={note} onChange={(e) => setNote(e.target.value)} /></label>
        <button disabled={saving}>{saving ? "Đang lưu..." : "Thêm"}</button>
        <p className="muted tiny">Đã ghi {d.events.length} sự kiện. Chỉ lưu tên địa điểm, không lưu toạ độ.</p>
      </form>
      <div>
        <div className="journal-head">
          <div className="seg">
            <button className="primary" disabled={building !== null || !llm} onClick={() => build("day")}>Tóm tắt ngày {day}</button>
            <button disabled={building !== null || !llm} onClick={() => build("trip")}>Tóm tắt cả chuyến</button>
          </div>
          <div className="seg" role="group" aria-label="Ngôn ngữ nhật ký">
            <button aria-pressed={lang === "vi"} onClick={() => setLang("vi")}>Tiếng Việt</button>
            <button aria-pressed={lang === "en"} onClick={() => setLang("en")}>English</button>
          </div>
        </div>
        {!llm && <p className="note small">Tóm tắt nhật ký cần khoá LLM. Ghi sự kiện vẫn dùng được.</p>}
        {building && (
          <div className="journal-loading" aria-live="polite">
            <p className="small">
              <span className="spinner" aria-hidden />{" "}
              {building.scope === "trip" ? "Đang tóm tắt từng ngày, rồi tóm tắt cả chuyến từ các tóm tắt ngày…" : `Đang viết nhật ký ngày ${building.day}…`}
            </p>
            <Skeleton rows={2} />
          </div>
        )}
        {error && (
          <div role="alert">
            <p className="error">{error.message}</p>
            {error.runId && <p className="muted small">run_id <code>{error.runId}</code>: xem các bước ở tab Trace.</p>}
          </div>
        )}
        {!building && !trip && dayJournals.length === 0 && (
          <Empty title={`Chưa có nhật ký ${LANG_NAME[lang]}`}>
            <p className="muted">Đánh dấu điểm đã đi, ghi chi tiêu rồi bấm tóm tắt.</p>
            {hasOther && <button className="link" onClick={() => setLang(other)}>Đã có nhật ký {LANG_NAME[other]}, xem bản đó</button>}
          </Empty>
        )}
        {trip && <TripSummary j={trip} />}
        {dayJournals.map((j) => (
          <section key={j.day_index} className="journal-day">
            <p><b>Ngày {j.day_index}: {vnd(j.total_spent_vnd)}</b> <span className="muted tiny">tổng chi do tool sum_expenses cộng</span></p>
            <p className="small">{j.content.summary}</p>
            {j.content.highlights.map((h) => <p key={h.text} className="small">• {h.text}</p>)}
            <p className="muted tiny">{j.event_ids.length} sự kiện{j.tokens_before != null && ` · token prompt (sự kiện thô của ngày): ${j.tokens_before}`}</p>
          </section>
        ))}
      </div>
    </div>
  );
}

function TripSummary({ j }: { j: Journal }) {
  return (
    <section className="trip-summary">
      <p className="muted tiny">Tóm tắt cả chuyến · tổng chi do tool sum_expenses cộng</p>
      <p className="big">{vnd(j.total_spent_vnd)}</p>
      <p>{j.content.summary}</p>
      {j.content.highlights.map((h) => <p key={h.text} className="small">• {h.text}</p>)}
      {j.tokens_before != null && j.tokens_after != null
        ? <TokenBars before={j.tokens_before} after={j.tokens_after} />
        : <p className="muted tiny">Chưa có số token trước → sau cho bản tóm tắt này.</p>}
    </section>
  );
}
