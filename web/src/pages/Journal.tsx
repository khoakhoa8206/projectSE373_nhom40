import { useState, type FormEvent } from "react";
import { api, type ApiError, type TripDetail } from "../api";
import { getLang, poiName, t } from "../i18n";
import { tokenSaving } from "../narration";
import { Empty, localIso, Skeleton, vnd } from "../ui";
import "./narrate-journal.css";

// UC-09 (P3): tab “Nhật ký” của trang chuyến đi (Trip.tsx). Ghi chi tiêu / ghi chú, tóm tắt ngày hoặc cả chuyến
// (POST /api/trips/{trip_id}/journal). Tổng chi do tool sum_expenses cộng; token prompt trước → sau lấy từ usage của LLM.

type Journal = TripDetail["journal"][number];
type Building = { scope: "day" | "trip"; day: number } | null;
const LANG_NAME = { vi: ["tiếng Việt", "Vietnamese"], en: ["tiếng Anh", "English"] } as const;

/** Sau mỗi sự kiện (đã đi, bỏ qua, chi tiêu, ghi chú) tóm tắt lại nhật ký ngày đó ở nền (UC-09), gộp các lần bấm
 * liên tiếp trong 2,5 giây thành 1 lần gọi LLM. Hẹn giờ ở cấp module nên rời trang vẫn chạy. */
const journalTimers = new Map<string, ReturnType<typeof setTimeout>>();
export function refreshJournal(tripId: string, day: number, done: () => void) {
  const key = `${tripId}:${day}`;
  clearTimeout(journalTimers.get(key));
  journalTimers.set(key, setTimeout(() => {
    journalTimers.delete(key);
    api(`/trips/${tripId}/journal`, { json: { scope: "day", day_index: day, lang: getLang() } }).then(done, () => undefined);
  }, 2500));
}

const EVENT: Record<string, [string, string]> = {
  slot_done: ["Đã đi", "Visited"], slot_skipped: ["Bỏ qua", "Skipped"], expense: ["Chi tiêu", "Expense"], note: ["Ghi chú", "Note"],
  photo_meta: ["Ảnh", "Photo"], adjustment: ["Điều chỉnh", "Adjustment"],
};

function EventLog({ d }: { d: TripDetail }) {
  if (!d.events.length) return <p className="muted small">{t("Chưa có sự kiện. Bấm Đã đi / Bỏ qua ở tab Lịch trình hoặc ghi chi tiêu, ghi chú ở trên.", "No events yet. Mark stops as Visited / Skip in the Itinerary tab, or log an expense or note above.")}</p>;
  const slotName = (id: string | null) => { const s = d.itinerary?.slots.find((x) => x.slot_id === id); return s ? poiName(s) : ""; };
  return (
    <section className="event-log" aria-label={t("Nhật ký sự kiện", "Event log")}>
      <h3>{t("Nhật ký sự kiện", "Event log")}</h3>
      <ol className="timeline">
        {[...d.events].reverse().map((e) => {
          const label = EVENT[e.event_type];
          const place = poiName(e) || slotName(e.slot_id);
          const text = e.payload?.text ?? e.payload?.label;
          return (
            <li key={e.event_id}>
              <time>{t("Ngày", "Day")} {e.day_index} · {e.occurred_at.slice(11, 16)}</time> <b>{label ? t(...label) : e.event_type}</b>
              {place && `: ${place}`}{e.amount_vnd != null && ` · ${vnd(e.amount_vnd)}`}{text && ` · ${text}`}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/** Token prompt của tóm tắt chuyến: trước = đưa toàn bộ sự kiện thô, sau = chỉ đưa các tóm tắt ngày (nén theo tầng). */
function TokenBars({ before, after }: { before: number; after: number }) {
  const saving = tokenSaving(before, after);
  const width = (n: number) => `${Math.max(4, Math.min(100, (n / Math.max(before, after)) * 100))}%`;
  return (
    <div className="token-bars" aria-label={t(`Token prompt ${before} xuống ${after}`, `Prompt tokens ${before} down to ${after}`)}>
      <p className="small">
        <b>{t("Token prompt", "Prompt tokens")}: {before} → {after}</b>
        {saving !== null && ` (${saving >= 0 ? t("giảm", "down") : t("tăng", "up")} ${Math.abs(saving)}%)`}
      </p>
      <div className="token-bar"><span style={{ width: width(before) }} /><small>{t("Sự kiện thô", "Raw events")}: {before}</small></div>
      <div className="token-bar after"><span style={{ width: width(after) }} /><small>{t("Tóm tắt ngày", "Day summaries")}: {after}</small></div>
      <p className="muted tiny">{t("Số lấy từ usage của từng request LLM, không ước lượng. Tầng 2 chỉ đọc tóm tắt ngày, không đọc lại sự kiện thô.",
        "Numbers come from each LLM request's usage, not estimates. Layer 2 reads only the day summaries, never the raw events.")}</p>
    </div>
  );
}

export function JournalTab({ d, tripId, reload, llm }: { d: TripDetail; tripId: string; reload: () => void; llm: boolean }) {
  const days = [...new Set(d.itinerary!.slots.map((s) => s.day_index))];
  const [day, setDay] = useState(days[0]);
  const [kind, setKind] = useState<"expense" | "note">("expense");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [lang, setLang] = useState<"vi" | "en">(getLang());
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
      if (llm) refreshJournal(tripId, day, reload);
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
        <h3>{t("Ghi vào nhật ký", "Add to journal")}</h3>
        <label>{t("Ngày", "Day")}
          <select value={day} onChange={(e) => setDay(Number(e.target.value))}>{days.map((x) => <option key={x} value={x}>{t("Ngày", "Day")} {x}</option>)}</select>
        </label>
        <label>{t("Loại", "Type")}
          <select value={kind} onChange={(e) => setKind(e.target.value as typeof kind)}><option value="expense">{t("Chi tiêu", "Expense")}</option><option value="note">{t("Ghi chú", "Note")}</option></select>
        </label>
        {kind === "expense" && <label>{t("Số tiền (VND)", "Amount (VND)")}<input type="number" min={0} required value={amount} onChange={(e) => setAmount(e.target.value)} /></label>}
        <label>{t("Nội dung", "Details")}<input maxLength={500} required={kind === "note"} value={note} onChange={(e) => setNote(e.target.value)} /></label>
        <button disabled={saving}>{saving ? t("Đang lưu...", "Saving...") : t("Thêm", "Add")}</button>
        <p className="muted tiny">
          {t(`Đã ghi ${d.events.length} sự kiện. Chỉ lưu tên địa điểm, không lưu toạ độ.`, `${d.events.length} events logged. Only place names are stored, never coordinates.`)}
          {llm && t(" Nhật ký ngày tự tóm tắt lại vài giây sau mỗi sự kiện.", " The day's journal re-summarises a few seconds after each event.")}
        </p>
        <EventLog d={d} />
      </form>
      <div>
        <div className="journal-head">
          <div className="seg">
            <button className="primary" disabled={building !== null || !llm} onClick={() => build("day")}>{t(`Tóm tắt ngày ${day}`, `Summarise day ${day}`)}</button>
            <button disabled={building !== null || !llm} onClick={() => build("trip")}>{t("Tóm tắt cả chuyến", "Summarise whole trip")}</button>
          </div>
          <div className="seg" role="group" aria-label={t("Ngôn ngữ nhật ký", "Journal language")}>
            <button aria-pressed={lang === "vi"} onClick={() => setLang("vi")}>Tiếng Việt</button>
            <button aria-pressed={lang === "en"} onClick={() => setLang("en")}>English</button>
          </div>
        </div>
        {!llm && <p className="note small">{t("Tóm tắt nhật ký cần khoá LLM. Ghi sự kiện vẫn dùng được.", "Journal summaries need an LLM key. Logging events still works.")}</p>}
        {building && (
          <div className="journal-loading" aria-live="polite">
            <p className="small">
              <span className="spinner" aria-hidden />{" "}
              {building.scope === "trip"
                ? t("Đang tóm tắt từng ngày, rồi tóm tắt cả chuyến từ các tóm tắt ngày…", "Summarising each day, then the whole trip from the day summaries…")
                : t(`Đang viết nhật ký ngày ${building.day}…`, `Writing the journal for day ${building.day}…`)}
            </p>
            <Skeleton rows={2} />
          </div>
        )}
        {error && (
          <div role="alert">
            <p className="error">{error.message}</p>
            {error.runId && <p className="muted small">run_id <code>{error.runId}</code>: {t("xem các bước ở tab Trace.", "see the steps in the Trace tab.")}</p>}
          </div>
        )}
        {!building && !trip && dayJournals.length === 0 && (
          <Empty title={t(`Chưa có nhật ký ${LANG_NAME[lang][0]}`, `No ${LANG_NAME[lang][1]} journal yet`)}>
            <p className="muted">{t("Đánh dấu điểm đã đi, ghi chi tiêu rồi bấm tóm tắt.", "Mark visited stops, log expenses, then press summarise.")}</p>
            {hasOther && <button className="link" onClick={() => setLang(other)}>{t(`Đã có nhật ký ${LANG_NAME[other][0]}, xem bản đó`, `A ${LANG_NAME[other][1]} journal exists, view it`)}</button>}
          </Empty>
        )}
        {trip && <TripSummary j={trip} />}
        {dayJournals.map((j) => <DayJournal key={j.day_index} j={j} />)}
      </div>
    </div>
  );
}

const SUMMED = () => t("tổng chi do tool sum_expenses cộng", "total computed by the sum_expenses tool");

/** Mẫu nhật ký chung cho mọi ngày: dữ kiện do hệ thống ghi (đã đi, bỏ qua, chi tiêu bằng tool, ghi chú của bạn) +
 * phần AI viết (tóm tắt, tối đa 3 điểm nổi bật). Lời AI có thể khác nhau, bố cục và dữ kiện thì luôn như nhau. */
function DayJournal({ j }: { j: Journal }) {
  const c = j.content;
  const list = (xs?: string[]) => (xs?.length ? xs.join(" · ") : "—");
  return (
    <section className="journal-day">
      <h4>{t("Ngày", "Day")} {j.day_index}</h4>
      <dl className="journal-form-grid">
        <dt>{t("Đã đi", "Visited")}</dt><dd>{list(c.visited)}</dd>
        <dt>{t("Bỏ qua", "Skipped")}</dt><dd>{list(c.skipped)}</dd>
        <dt>{t("Chi tiêu", "Spending")}</dt><dd><b>{vnd(j.total_spent_vnd)}</b> <span className="muted tiny">{SUMMED()}</span></dd>
        <dt>{t("Ghi chú của bạn", "Your notes")}</dt>
        <dd>{c.notes?.length ? <ul>{c.notes.map((n, i) => <li key={i}>{n.place && <b>{n.place}: </b>}{n.text}</li>)}</ul> : "—"}</dd>
        <dt>{t("Tóm tắt", "Summary")} <span className="ai-tag">AI</span></dt><dd>{c.summary}</dd>
        <dt>{t("Điểm nổi bật", "Highlights")} <span className="ai-tag">AI</span></dt>
        <dd>{c.highlights.length ? <ul>{c.highlights.map((h) => <li key={h.text}>{h.text}</li>)}</ul> : "—"}</dd>
      </dl>
      <p className="muted tiny">
        {t(`${j.event_ids.length} sự kiện`, `${j.event_ids.length} events`)}
        {j.tokens_before != null && t(` · token prompt (sự kiện thô của ngày): ${j.tokens_before}`, ` · prompt tokens (raw events of the day): ${j.tokens_before}`)}
      </p>
    </section>
  );
}

function TripSummary({ j }: { j: Journal }) {
  const c = j.content;
  return (
    <section className="trip-summary journal-day">
      <h4>{t("Cả chuyến", "Whole trip")}</h4>
      <dl className="journal-form-grid">
        <dt>{t("Tổng chi", "Total spent")}</dt><dd><b className="big">{vnd(j.total_spent_vnd)}</b> <span className="muted tiny">{SUMMED()}</span></dd>
        {!!c.days?.length && (
          <>
            <dt>{t("Từng ngày", "By day")}</dt>
            <dd>
              <table className="dash-table">
                <thead><tr><th scope="col">{t("Ngày", "Day")}</th><th scope="col" className="num">{t("Đã đi", "Visited")}</th><th scope="col" className="num">{t("Bỏ qua", "Skipped")}</th><th scope="col" className="num">{t("Chi", "Spent")}</th></tr></thead>
                <tbody>{c.days.map((x) => <tr key={x.day_index}><th scope="row">{x.day_index}</th><td className="num">{x.visited ?? "—"}</td><td className="num">{x.skipped ?? "—"}</td><td className="num">{vnd(x.total_spent_vnd)}</td></tr>)}</tbody>
              </table>
            </dd>
          </>
        )}
        <dt>{t("Tóm tắt", "Summary")} <span className="ai-tag">AI</span></dt><dd>{c.summary}</dd>
        <dt>{t("Điểm nổi bật", "Highlights")} <span className="ai-tag">AI</span></dt>
        <dd>{c.highlights.length ? <ul>{c.highlights.map((h) => <li key={h.text}>{h.text}</li>)}</ul> : "—"}</dd>
      </dl>
      {j.tokens_before != null && j.tokens_after != null
        ? <TokenBars before={j.tokens_before} after={j.tokens_after} />
        : <p className="muted tiny">{t("Chưa có số token trước → sau cho bản tóm tắt này.", "No before → after token numbers for this summary yet.")}</p>}
    </section>
  );
}
