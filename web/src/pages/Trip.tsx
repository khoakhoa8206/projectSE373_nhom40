import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, resume, type ApiError, type Decision, type Journal, type RunRow, type Slot, type TraceEvent, type TripDetail } from "../api";
import type { Shell } from "../App";
import AgentStream from "../components/AgentStream";
import ApprovalCard from "../components/ApprovalCard";
import { NearestPlace } from "../components/NearestPlace";
import MapView, { DAY_COLORS } from "../MapView";
import { getLang, poiName, t } from "../i18n";
import { nearestPoi, useSessionLocation } from "../location";
import { applyFilter, bookingLinks, current, ordered, summary, type Filter } from "../progress";
import { ClaimBadge, Empty, go, interest, localIso, Photo, Skeleton, vnd } from "../ui";
import { status } from "./Plan";

const TABS = [["plan", ["Lịch trình", "Itinerary"]], ["review", ["Review", "Review"]], ["claims", ["Kiểm chứng", "Fact check"]],
  ["journal", ["Nhật ký", "Journal"]], ["trace", ["Trace", "Trace"]]] as const;
type Tab = (typeof TABS)[number][0];
const REVIEWER = { local_expert: ["Chuyên gia địa phương", "Local expert"], budget: ["Kiểm ngân sách", "Budget check"], safety: ["An toàn", "Safety"] } as const;
const SEVERITY = { low: ["thấp", "low"], medium: ["trung bình", "medium"], high: ["cao", "high"] } as const;
const REFRESH_MS = 15000;

export default function TripPage({ id, run, shell }: { id: string; run: string | null; shell: Shell }) {
  const [d, setD] = useState<TripDetail | null>(null);
  const [error, setError] = useState("");
  const [tab, setTab] = useState<Tab>("plan");
  const [sending, setSending] = useState(false);
  const [stream, setStream] = useState(run);
  const [resumes, setResumes] = useState(0); // P1 trả lại run_id cũ khi resume: đổi key để mở lại stream

  const load = useCallback(() => {
    api<TripDetail>(`/ui/trips/${id}`).then((x) => {
      setD(x);
      // quay lại trang lúc agent đang chạy nền: nối lại đúng lượt đang chạy (runs[0] có thể là lượt kiểm chứng vừa xong)
      const live = x.runs.find((r) => r.status === "running");
      if (live) setStream((s) => s ?? live.run_id);
    }, (e: ApiError) => {
      if (e.status === 401) shell.askLogin();
      setError(e.message);
    });
  }, [id, shell.askLogin]);
  useEffect(load, [load, shell.user]);
  useEffect(() => setStream(run), [run]);
  // Gần thời gian thực: đánh dấu từ máy khác / tab khác, nhật ký vừa tóm tắt xong hiện ra mà không cần tải lại trang
  useEffect(() => {
    const timer = setInterval(() => { if (document.visibilityState === "visible") load(); }, REFRESH_MS);
    return () => clearInterval(timer);
  }, [load]);

  async function decide(decision: Decision, response: unknown) {
    if (!d?.pending) return;
    setSending(true);
    setError("");
    try {
      const r = await resume(id, { approval_id: d.pending.approval_id, decision, response });
      setD({ ...d, pending: null });
      setStream(r.run_id);
      setResumes((n) => n + 1);
    } catch (e) {
      setError((e as ApiError).message);
    } finally {
      setSending(false);
    }
  }

  if (error && !d) return <div className="wrap page"><Empty title={t("Không mở được chuyến đi", "Could not open this trip")}><p className="muted">{error}</p><a href="#/trips">{t("Về danh sách", "Back to list")}</a></Empty></div>;
  if (!d) return <div className="wrap page"><Skeleton rows={5} /></div>;

  const claimsOf = (slot: string) => d.claims.filter((c) => c.target_id === slot);
  const lastPlan = d.runs.find((r) => r.uc === "UC-01" || r.uc === "UC-02");
  const planFailed = lastPlan?.status === "failed" && !d.running && !d.pending;
  async function planAgain() {
    setError("");
    try {
      setStream((await api<{ run_id: string }>(`/trips/${id}/plan?background=true`, { method: "POST" })).run_id);
      setResumes((n) => n + 1);
      load();
    } catch (e) {
      setError((e as ApiError).message);
    }
  }
  return (
    <div className="wrap page">
      <p className="crumbs"><a href="#/trips">{t("Chuyến đi", "Trips")}</a> / {status(d.trip.status)}</p>
      <h1>{d.profile?.start_date ? t(`Huế, ${d.profile.start_date} đến ${d.profile.end_date}`, `Hue, ${d.profile.start_date} to ${d.profile.end_date}`) : t("Chuyến đi mới", "New trip")}</h1>
      <Profile d={d} />
      {error && <p className="error" role="alert">{error}</p>}
      {d.pending && d.pending.kind !== "itinerary_approval" && <ApprovalCard payload={d.pending} busy={sending} onSubmit={decide} />}
      {planFailed && (
        <div className="note warn-note" role="alert">
          <b>{t("Lượt lập lịch gần nhất bị lỗi.", "The last planning run failed.")}</b>{" "}
          {d.itinerary
            ? t("Lịch trình hiện tại vẫn giữ nguyên; bạn có thể gửi lại yêu cầu sửa bên dưới. Chi tiết ở tab Trace.",
              "Your current itinerary is unchanged; you can resend the change request below. Details in the Trace tab.")
            : lastPlan?.uc === "UC-02" && <button className="primary" onClick={planAgain}>{t("Lập lịch lại", "Plan again")}</button>}
        </div>
      )}
      {stream && <AgentStream key={`${stream}-${resumes}`} runId={stream} onInterrupt={load} onDone={load} onError={load} />}

      {d.itinerary ? (
        <>
          {d.pending?.kind === "itinerary_approval" && <p className="note"><b>{t("Lịch trình đang chờ bạn duyệt.", "Your itinerary is waiting for approval.")}</b> <a href="#" onClick={(e) => { e.preventDefault(); document.getElementById("approve")?.scrollIntoView({ behavior: "smooth" }); }}>{t("Đến bước duyệt", "Go to approval")}</a></p>}
          <div className="tabs" role="tablist">
            {TABS.filter(([v]) => v !== "review" || d.review.reports.length > 0).map(([v, label]) => <button key={v} role="tab" aria-selected={tab === v} onClick={() => setTab(v)}>{t(label[0], label[1])}</button>)}
          </div>
          {tab === "plan" && <PlanTab d={d} shell={shell} claimsOf={claimsOf} reload={load} tripId={id} />}
          {tab === "review" && <ReviewTab d={d} />}
          {tab === "claims" && <ClaimsTab d={d} />}
          {tab === "journal" && <JournalTab d={d} tripId={id} reload={load} llm={shell.llm} />}
          {tab === "trace" && <TraceTab runs={d.runs} />}
          {d.pending?.kind === "itinerary_approval" && <div id="approve"><ApprovalCard payload={d.pending} busy={sending} onSubmit={decide} /></div>}
        </>
      ) : !stream && !d.pending && <Empty title={t("Chưa có lịch trình", "No itinerary yet")}><p className="muted">{t("Chuyến đi này chưa tới bước lập lịch.", "This trip has not reached the planning step.")}</p></Empty>}
      {d.itinerary?.status === "approved" && !d.running && !d.pending && (
        <ReviseTrip id={id} onStarted={(runId) => { setStream(runId); setResumes((n) => n + 1); load(); }} />
      )}
      <DeleteTrip id={id} />
    </div>
  );
}

function Profile({ d }: { d: TripDetail }) {
  const p = d.profile;
  if (!p) return null;
  const items = [
    p.adults && t(`${p.adults} người lớn`, `${p.adults} adult${p.adults > 1 ? "s" : ""}`),
    p.children.length > 0 && t(`Trẻ em ${p.children.map((c) => c.age).join(", ")} tuổi`, `Children aged ${p.children.map((c) => c.age).join(", ")}`),
    p.budget_total_vnd && vnd(p.budget_total_vnd),
    p.pace && interest(p.pace),
    ...p.interests.map(interest),
    p.mobility_notes,
    ...p.hard_constraints,
  ].filter(Boolean);
  return <div className="profile">{items.map((x) => <span key={String(x)} className="tag">{x}</span>)}</div>;
}

/** Sau mỗi sự kiện (đã đi, bỏ qua, chi tiêu, ghi chú) tóm tắt lại nhật ký ngày đó ở nền (UC-09), gộp các lần bấm
 * liên tiếp trong 2,5 giây thành 1 lần gọi LLM. Hẹn giờ ở cấp module nên rời trang vẫn chạy. */
const journalTimers = new Map<string, ReturnType<typeof setTimeout>>();
function refreshJournal(tripId: string, day: number, done: () => void) {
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

function PlanTab({ d, shell, claimsOf, reload, tripId }: { d: TripDetail; shell: Shell; claimsOf: (s: string) => TripDetail["claims"]; reload: () => void; tripId: string }) {
  const it = d.itinerary!;
  const allDays = [...new Set(it.slots.map((s) => s.day_index))].sort((a, b) => a - b);
  const canLog = d.trip.status === "approved";
  const [filter, setFilter] = useState<Filter>("all");
  const [error, setError] = useState("");
  const clock = useClock();
  async function post(json: object, day: number) {
    setError("");
    try {
      await api(`/trips/${tripId}/events`, { json: { occurred_at: localIso(), day_index: day, ...json } });
      reload();
      if (shell.llm) refreshJournal(tripId, day, reload);
      return true;
    } catch (e) {
      setError((e as ApiError).message);
      return false;
    }
  }
  const mark = (s: Slot, type: "slot_done" | "slot_skipped") =>
    post({ event_type: type, slot_id: s.slot_id, poi_id: s.poi_id, payload: {} }, s.day_index);
  // Vị trí chỉ để vẽ chấm "bạn ở đây" và tìm điểm gần nhất ngay trên trình duyệt; không gửi lên máy chủ.
  const here = useSessionLocation();
  const stops = it.slots.flatMap((s) => (s.lat != null && s.lon != null ? [{ ...s, lat: s.lat, lon: s.lon }] : []));
  const nearest = nearestPoi(here.coords, stops);
  const nearestPlace = nearest && shell.pois.find((p) => p.poi_id === nearest.poi_id); // ảnh, giờ, giá có nguồn của điểm đó
  const now = current(it.slots, clock.date, clock.time);
  const visible = ordered(applyFilter(it.slots, filter));
  const days = allDays.filter((day) => visible.some((s) => s.day_index === day));
  const filters: [Filter, string][] = [["all", t("Tất cả", "All")], ["done", t("Đã đi", "Visited")], ["todo", t("Chưa đi", "Not yet")],
    ...allDays.map((x): [Filter, string] => [`day:${x}`, t(`Ngày ${x}`, `Day ${x}`)])];
  return (
    <div className="plan-grid">
      <div>
        <p className={it.status === "failed_validation" ? "warn" : "ok"}>
          {it.status === "failed_validation"
            ? t(`Còn vi phạm sau ${it.planner_rounds} vòng lập lịch`, `Violations remain after ${it.planner_rounds} planning rounds`)
            : t(`Đã qua validator sau ${it.planner_rounds} vòng`, `Passed the validator after ${it.planner_rounds} rounds`)}
        </p>
        <p>{t("Chi phí đã có giá", "Priced costs")}: <b>{it.total_cost_vnd == null ? t("chưa có", "none yet") : vnd(it.total_cost_vnd)}</b>{it.has_unpriced_item ? t(", còn các mục chưa có giá", ", some items have no price yet") : ""}</p>
        {it.violations.map((v) => <p key={v.violation_id} className="warn small">[{v.rule}] {v.message}</p>)}
        <TripProgress slots={it.slots} now={now} />
        <div className="seg filter" role="group" aria-label={t("Lọc điểm trên danh sách và bản đồ", "Filter stops on the list and map")}>
          {filters.map(([v, label]) => <button key={v} aria-pressed={filter === v} onClick={() => setFilter(v)}>{label}</button>)}
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        {days.length === 0 && <p className="muted small">{filter === "done" ? t("Chưa đi điểm nào.", "No stops visited yet.") : t("Đã đi hết các điểm.", "All stops are done.")}</p>}
        {days.map((day) => {
          const slots = visible.filter((s) => s.day_index === day);
          return (
            <section key={day} className="day">
              <h3><span className="day-mark" style={{ background: DAY_COLORS[(day - 1) % DAY_COLORS.length] }}>{day}</span>{slots[0].slot_date}</h3>
              {slots.map((s) => {
                const poi = shell.pois.find((p) => p.poi_id === s.poi_id);
                const claims = claimsOf(s.slot_id);
                const priceWrong = claims.some((c) => c.claim_type === "price" && c.status === "contradicted");
                const notes = d.events.filter((e) => e.event_type === "note" && e.slot_id === s.slot_id);
                const isNow = now?.slot_id === s.slot_id;
                return (
                  <div key={s.slot_id} id={`slot-${s.slot_id}`} className={`slot ${s.progress ?? ""}${isNow ? " now" : ""}`}>
                    <div className="slot-photo">{poi && <Photo poi={poi} />}</div>
                    <div>
                      <p className="slot-time">{s.start_time} - {s.end_time}{isNow && <span className="tag now-tag">{t("Đang diễn ra", "Happening now")}</span>}</p>
                      <p className="slot-name">{s.poi_id ? <a href={`#/poi/${s.poi_id}`}>{poiName(s)}</a> : t("Tự do", "Free time")}</p>
                      <p className="small">{s.activity}</p>
                      <div className="tags">
                        {s.travel_minutes_from_prev != null && <span className="tag">{s.travel_minutes_from_prev} {t("phút di chuyển", "min travel")}</span>}
                        {s.cost_vnd != null && !priceWrong && <span className="tag">{vnd(s.cost_vnd)}</span>}
                        {s.cost_source === "unverified" && <span className="tag warn">{t("chưa có giá", "no price yet")}</span>}
                        {s.hours_status === "unverified" && <span className="tag warn">{t("giờ chưa xác minh", "hours not verified")}</span>}
                        {claims.filter((c) => c.status !== "unverified").map((c, i) => <ClaimBadge key={i} c={c} />)}
                      </div>
                      {s.note && <p className="muted tiny">{s.note}</p>}
                      {s.poi_id && (
                        <p className="ext-links">
                          {bookingLinks(poiName(s), poi?.category).map((l) => <a key={l.url} href={l.url} target="_blank" rel="noopener noreferrer">{t(...l.label)} ↗</a>)}
                        </p>
                      )}
                      {notes.map((n) => <p key={n.event_id} className="slot-note small">✎ {n.payload?.text}</p>)}
                      {canLog && s.poi_id && ((s.progress ?? "planned") === "planned" ? (
                        <div className="slot-actions">
                          <button onClick={() => mark(s, "slot_done")}>{t("Đã đi", "Visited")}</button>
                          <button onClick={() => mark(s, "slot_skipped")}>{t("Bỏ qua", "Skip")}</button>
                        </div>
                      ) : (
                        <>
                          <p className="small"><b>{s.progress === "done" ? t("✓ Đã đi", "✓ Visited") : t("✕ Đã bỏ qua", "✕ Skipped")}</b></p>
                          <SlotNote onSave={(text) => post({ event_type: "note", slot_id: s.slot_id, poi_id: s.poi_id, payload: { text } }, s.day_index)} />
                        </>
                      ))}
                    </div>
                  </div>
                );
              })}
            </section>
          );
        })}
      </div>
      <div className="map-stick">
        <div className="here-bar">
          {!(here.coords && nearest) && (
            <button onClick={here.request} disabled={here.asking}>{here.asking ? t("Đang lấy vị trí...", "Getting location...") : t("Lấy vị trí hiện tại", "Use my current location")}</button>
          )}
          {here.error && <p className="warn small" role="alert">{here.error}</p>}
        </div>
        {here.coords && nearest && nearestPlace && (
          <NearestPlace poi={nearestPlace} here={here.coords} title={t("Điểm gần bạn nhất trong lịch", "Closest stop in your itinerary")} onClear={here.clear}
            extra={<p className="small">{t(`Ngày ${nearest.day_index}`, `Day ${nearest.day_index}`)} · {nearest.start_time} - {nearest.end_time}</p>} />
        )}
        <MapView slots={it.slots} pois={[]} here={here.coords} filter={filter} nearest={nearest && { lat: nearest.lat, lon: nearest.lon, name: poiName(nearest) }} />
        <p className="muted tiny">{t("Đường liền là đường đi thực tế bằng ô tô (định tuyến OSRM trên dữ liệu OSM), chỉ vẽ đoạn còn phải đi; điểm đã đi (✓) và bỏ qua (✕) chuyển xám. Nét đứt: chưa lấy được tuyến, chỉ nối thẳng theo thứ tự tham quan.", "Solid lines are real driving routes (OSRM routing on OSM data), drawn only for the part still ahead; visited (✓) and skipped (✕) stops turn grey. Dashed: route unavailable, straight line in visiting order.")} {t("Vị trí của bạn chỉ hiện trên máy này, không gửi lên máy chủ.", "Your location stays on this device and is never sent to the server.")}</p>
      </div>
    </div>
  );
}

/** Giờ máy (ngày + HH:MM), cập nhật mỗi 30 s để biết điểm nào đang diễn ra. */
function useClock() {
  const read = () => { const iso = localIso(); return { date: iso.slice(0, 10), time: iso.slice(11, 16) }; };
  const [now, setNow] = useState(read);
  useEffect(() => {
    const timer = setInterval(() => setNow(read()), 30000);
    return () => clearInterval(timer);
  }, []);
  return now;
}

/** Thanh tiến trình: đếm, phần đã qua, dải điểm theo thứ tự (bấm để cuộn tới điểm đó). */
function TripProgress({ slots, now }: { slots: Slot[]; now: Slot | null }) {
  const s = summary(slots);
  if (!s.total) return null;
  const stops = ordered(slots).filter((x) => x.poi_id);
  const next = s.next as Slot | null;
  const jump = (id: string) => document.getElementById(`slot-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  return (
    <section className="trip-progress" aria-label={t("Tiến trình chuyến đi", "Trip progress")}>
      <p>
        <b>{t(`Đã đi ${s.done}/${s.total} điểm`, `Visited ${s.done}/${s.total} stops`)}</b>
        {s.skipped > 0 && t(` · bỏ qua ${s.skipped}`, ` · skipped ${s.skipped}`)}
        {next
          ? <> · {t("Tiếp theo", "Next")}: <a href={`#slot-${next.slot_id}`} onClick={(e) => { e.preventDefault(); jump(next.slot_id); }}>{poiName(next)}</a> ({t("ngày", "day")} {next.day_index}, {next.start_time})</>
          : t(" · Đã xong hết các điểm", " · All stops done")}
        {now && <> · <span className="now-tag tag">{t("Đang diễn ra", "Now")}: {poiName(now) || t("Tự do", "Free time")}</span></>}
      </p>
      <div className="meter" role="progressbar" aria-label={t("Phần chuyến đi đã qua", "Share of the trip done")} aria-valuemin={0} aria-valuemax={s.total} aria-valuenow={s.done + s.skipped}>
        <i style={{ width: `${Math.round(s.ratio * 100)}%` }} />
      </div>
      <ol className="stops-rail">
        {stops.map((x, i) => {
          const state = x.progress ?? "planned";
          const dayStart = i === 0 || stops[i - 1].day_index !== x.day_index;
          return (
            <li key={x.slot_id} className={`${state}${next?.slot_id === x.slot_id ? " next" : ""}${dayStart ? " day-start" : ""}`}>
              <button aria-label={`${t("Ngày", "Day")} ${x.day_index} · ${x.start_time} · ${poiName(x)}`} title={`${t("Ngày", "Day")} ${x.day_index} · ${x.start_time} · ${poiName(x)}`}
                onClick={() => jump(x.slot_id)} style={state === "planned" ? { borderColor: DAY_COLORS[(x.day_index - 1) % DAY_COLORS.length] } : undefined}>
                {state === "done" ? "✓" : state === "skipped" ? "✕" : i + 1}
              </button>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/** Ghi thêm vào nhật ký cho điểm đã đi (sự kiện note gắn slot; có LLM thì nhật ký ngày tự tóm tắt lại). */
function SlotNote({ onSave }: { onSave: (text: string) => Promise<boolean> }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  async function save(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    if (await onSave(text.trim())) setText("");
    setBusy(false);
  }
  return (
    <form className="slot-note-form" onSubmit={save}>
      <input aria-label={t("Ghi thêm vào nhật ký", "Add to journal")} placeholder={t("Ghi thêm vào nhật ký: cảm nhận, món đã ăn...", "Add to journal: impressions, what you ate...")}
        maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
      <button disabled={busy || !text.trim()}>{t("Lưu", "Save")}</button>
    </form>
  );
}

function ReviewTab({ d }: { d: TripDetail }) {
  const { reports, coordination } = d.review;
  if (!reports.length) return <Empty title={t("Chưa có kết quả review", "No review results yet")} />;
  const name = (ref: string | null) => { const s = d.itinerary?.slots.find((x) => x.slot_id === ref); return s && poiName(s); };
  return (
    <div className="review">
      {reports.map((r) => (
        <section key={r.report_id} className="reviewer">
          <h3>{t(REVIEWER[r.reviewer][0], REVIEWER[r.reviewer][1])} <small className="muted">{t("vòng", "round")} {r.round}</small></h3>
          <p className={r.verdict === "approve" ? "ok" : "warn"}>{r.verdict === "approve" ? t("Chấp thuận", "Approved") : t("Yêu cầu sửa", "Changes requested")}</p>
          {r.findings.length === 0 && <p className="muted small">{t("Không có phát hiện nào.", "No findings.")}</p>}
          {r.findings.map((f, i) => (
            <div key={i} className="finding">
              <p><b>{t("Mức", "Severity")} {t(SEVERITY[f.severity][0], SEVERITY[f.severity][1])}</b>{name(f.slot_ref) && `, ${name(f.slot_ref)}`}</p>
              <p className="small">{f.message}</p>
              {f.suggestion && <p className="muted small">{t("Gợi ý", "Suggestion")}: {f.suggestion}</p>}
            </div>
          ))}
        </section>
      ))}
      <details className="coordination">
        <summary>{t("Trao đổi giữa các agent", "Agent coordination")} ({coordination.length} {t("thông điệp", "messages")})</summary>
        <ol className="timeline">{coordination.map((c, i) => <li key={i}><time>{c.ts.slice(11, 19)}</time> <b>{c.from}</b> {t("tới", "to")} <b>{c.to}</b>: {c.message}</li>)}</ol>
      </details>
    </div>
  );
}

function ClaimsTab({ d }: { d: TripDetail }) {
  const count = (s: string) => d.claims.filter((c) => c.status === s).length;
  if (!d.claims.length) return <Empty title={t("Chưa có dữ kiện được kiểm", "No facts checked yet")} />;
  // Mỗi điểm 1 mục có tên + nhãn riêng; điểm có dữ kiện đã sửa theo nguồn đứng đầu để thấy ngay
  const rank = (cs: TripDetail["claims"]) => (cs.some((c) => c.status === "contradicted") ? 0 : cs.some((c) => c.status === "unverified") ? 1 : 2);
  const groups = ordered(d.itinerary?.slots ?? []).map((s) => ({ s, cs: d.claims.filter((c) => c.target_id === s.slot_id) }))
    .filter((g) => g.cs.length).sort((x, y) => rank(x.cs) - rank(y.cs));
  const known = new Set(groups.map((g) => g.s.slot_id));
  const other = d.claims.filter((c) => !known.has(c.target_id ?? ""));
  return (
    <div>
      <p><b>{count("verified")}</b> {t("đã xác minh", "verified")}, <b>{count("unverified")}</b> {t("chưa xác minh", "not verified")}, <b>{count("contradicted")}</b> {t("đã sửa theo nguồn", "corrected from source")} · {t(`${groups.length} điểm`, `${groups.length} stops`)}.</p>
      <p className="muted small">{t("Dữ liệu chưa có nguồn được gắn nhãn chưa xác minh, hệ thống không điền giá trị ước đoán. Bấm nhãn để xem nguồn.", "Data without a source is labelled not verified; the system never fills in guessed values. Tap a label to see its source.")}</p>
      <div className="claim-groups">
        {groups.map(({ s, cs }) => {
          const n = (st: string) => cs.filter((c) => c.status === st).length;
          return (
            <section key={s.slot_id} className="claim-group">
              <h3>
                <span className="day-mark" style={{ background: DAY_COLORS[(s.day_index - 1) % DAY_COLORS.length] }}>{s.day_index}</span>
                <span>{s.poi_id ? poiName(s) : t("Tự do", "Free time")}</span>
                <small className="muted">{s.slot_date} · {s.start_time} - {s.end_time}</small>
              </h3>
              <p className="small muted">
                {n("verified") > 0 && <span className="ok">✓ {n("verified")} </span>}
                {n("unverified") > 0 && <span className="warn">? {n("unverified")} </span>}
                {n("contradicted") > 0 && <span className="fixed-text">✎ {n("contradicted")}</span>}
              </p>
              <div className="tags">{cs.map((c, i) => <ClaimBadge key={i} c={c} />)}</div>
            </section>
          );
        })}
        {other.length > 0 && (
          <section className="claim-group">
            <h3>{t("Dữ kiện khác", "Other facts")}</h3>
            <div className="tags">{other.map((c, i) => <ClaimBadge key={i} c={c} />)}</div>
          </section>
        )}
      </div>
    </div>
  );
}

function JournalTab({ d, tripId, reload, llm }: { d: TripDetail; tripId: string; reload: () => void; llm: boolean }) {
  const days = [...new Set(d.itinerary!.slots.map((s) => s.day_index))];
  const [day, setDay] = useState(days[0]);
  const [kind, setKind] = useState<"expense" | "note">("expense");
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [lang, setLang] = useState<"vi" | "en">(getLang());
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function add(e: FormEvent) {
    e.preventDefault();
    setError("");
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
      setError((err as ApiError).message);
    }
  }
  async function build(json: object) {
    setBusy(true);
    setError("");
    try {
      await api(`/trips/${tripId}/journal`, { json: { ...json, lang } });
      reload();
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  }
  const trip = d.journal.find((j) => j.scope === "trip" && j.lang === lang);
  const dayJournals = d.journal.filter((j) => j.scope === "day" && j.lang === lang);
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
        <button>{t("Thêm", "Add")}</button>
        <p className="muted tiny">{t(`Đã ghi ${d.events.length} sự kiện.`, `${d.events.length} events logged.`)}{llm && t(" Nhật ký ngày tự tóm tắt lại vài giây sau mỗi sự kiện.", " The day's journal re-summarises a few seconds after each event.")}</p>
        <EventLog d={d} />
      </form>
      <div>
        <div className="journal-head">
          <div className="seg">
            <button className="primary" disabled={busy} onClick={() => build({ scope: "day", day_index: day })}>{t(`Tóm tắt ngày ${day}`, `Summarise day ${day}`)}</button>
            <button disabled={busy} onClick={() => build({ scope: "trip" })}>{t("Tóm tắt cả chuyến", "Summarise whole trip")}</button>
          </div>
          <div className="seg" role="group" aria-label={t("Ngôn ngữ nhật ký", "Journal language")}>
            <button aria-pressed={lang === "vi"} onClick={() => setLang("vi")}>Tiếng Việt</button>
            <button aria-pressed={lang === "en"} onClick={() => setLang("en")}>English</button>
          </div>
        </div>
        {!llm && <p className="note small">{t("Tóm tắt nhật ký cần khoá LLM. Ghi sự kiện vẫn dùng được.", "Journal summaries need an LLM key. Logging events still works.")}</p>}
        {busy && <p className="muted small">{t("Đang tóm tắt...", "Summarising...")}</p>}
        {error && <p className="error" role="alert">{error}</p>}
        {!trip && dayJournals.length === 0 && <Empty title={t("Chưa có nhật ký", "No journal yet")}><p className="muted">{t("Đánh dấu điểm đã đi, ghi chi tiêu rồi bấm tóm tắt.", "Mark visited stops, log expenses, then press summarise.")}</p></Empty>}
        {trip && <TripJournal j={trip} />}
        {dayJournals.map((j) => <DayJournal key={j.day_index} j={j} />)}
      </div>
    </div>
  );
}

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
        <dt>{t("Chi tiêu", "Spending")}</dt><dd><b>{vnd(j.total_spent_vnd)}</b>{c.expense_count != null && <span className="muted small"> · {t(`${c.expense_count} khoản, hệ thống cộng`, `${c.expense_count} items, summed by the system`)}</span>}</dd>
        <dt>{t("Ghi chú của bạn", "Your notes")}</dt>
        <dd>{c.notes?.length ? <ul>{c.notes.map((n, i) => <li key={i}>{n.place && <b>{n.place}: </b>}{n.text}</li>)}</ul> : "—"}</dd>
        <dt>{t("Tóm tắt", "Summary")} <span className="ai-tag">AI</span></dt><dd>{c.summary}</dd>
        <dt>{t("Điểm nổi bật", "Highlights")} <span className="ai-tag">AI</span></dt>
        <dd>{c.highlights.length ? <ul>{c.highlights.map((h) => <li key={h.text}>{h.text}</li>)}</ul> : "—"}</dd>
      </dl>
    </section>
  );
}

function TripJournal({ j }: { j: Journal }) {
  const c = j.content;
  return (
    <section className="trip-summary journal-day">
      <h4>{t("Cả chuyến", "Whole trip")}</h4>
      <dl className="journal-form-grid">
        <dt>{t("Tổng chi", "Total spent")}</dt><dd><b className="big">{vnd(j.total_spent_vnd)}</b></dd>
        <dt>{t("Từng ngày", "By day")}</dt>
        <dd>
          <table className="dash-table">
            <thead><tr><th scope="col">{t("Ngày", "Day")}</th><th scope="col" className="num">{t("Đã đi", "Visited")}</th><th scope="col" className="num">{t("Bỏ qua", "Skipped")}</th><th scope="col" className="num">{t("Chi", "Spent")}</th></tr></thead>
            <tbody>{(c.days ?? []).map((d) => <tr key={d.day_index}><th scope="row">{d.day_index}</th><td className="num">{d.visited ?? "—"}</td><td className="num">{d.skipped ?? "—"}</td><td className="num">{vnd(d.total_spent_vnd)}</td></tr>)}</tbody>
          </table>
        </dd>
        <dt>{t("Tóm tắt", "Summary")} <span className="ai-tag">AI</span></dt><dd>{c.summary}</dd>
        <dt>{t("Điểm nổi bật", "Highlights")} <span className="ai-tag">AI</span></dt>
        <dd>{c.highlights.length ? <ul>{c.highlights.map((h) => <li key={h.text}>{h.text}</li>)}</ul> : "—"}</dd>
      </dl>
      {j.tokens_before != null && <p className="muted tiny">{t(`Token khi tóm tắt theo tầng: ${j.tokens_before} xuống ${j.tokens_after}.`, `Tokens with layered summary: ${j.tokens_before} down to ${j.tokens_after}.`)}</p>}
    </section>
  );
}

/** Nhật ký sự kiện: cập nhật ngay khi bấm Đã đi / Bỏ qua hoặc ghi chi tiêu, ghi chú (không cần LLM). */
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

function TraceTab({ runs }: { runs: RunRow[] }) {
  const [events, setEvents] = useState<Record<string, TraceEvent[]>>({});
  const open = (id: string) => { if (!events[id]) api<TraceEvent[]>(`/runs/${id}/trace`).then((e) => setEvents((x) => ({ ...x, [id]: e }))); };
  return (
    <div className="trace-list">
      {runs.map((r) => (
        <details key={r.run_id} onToggle={(e) => e.currentTarget.open && open(r.run_id)}>
          <summary><b>{r.uc}</b> {r.status}, <code>{r.run_id}</code>{r.tokens_in + r.tokens_out > 0 && `, ${r.tokens_in + r.tokens_out} token`}{r.latency_ms != null && `, ${r.latency_ms} ms`}</summary>
          <ol className="timeline">
            {events[r.run_id]?.map((e) => <li key={e.seq}><b>{e.node}</b> {e.kind}{e.name && `: ${e.name}`}{e.duration_ms != null && `, ${e.duration_ms} ms`}{e.error && `, ${e.error}`}</li>)}
          </ol>
        </details>
      ))}
    </div>
  );
}

/** Sửa lịch đã duyệt: agent lập lại theo ghi chú (chạy nền), người dùng duyệt lại; từ chối bản mới thì giữ bản cũ. */
function ReviseTrip({ id, onStarted }: { id: string; onStarted: (runId: string) => void }) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function send(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onStarted((await api<{ run_id: string }>(`/trips/${id}/revise`, { json: { note: note.trim() } })).run_id);
      setNote("");
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="approval revise" onSubmit={send}>
      <h2>{t("Muốn đổi lịch trình đã duyệt?", "Want to change your approved itinerary?")}</h2>
      <p className="small muted">{t(
        "Agent lập lại theo ghi chú và chạy ngầm, bạn có thể sang trang khác. Xong bạn duyệt lại; từ chối bản mới thì giữ bản hiện tại. Đánh dấu đã đi không chuyển sang bản mới.",
        "The agent replans from your note in the background, so you can leave this page. Approve the new version when it is ready; rejecting it keeps the current one. Visited marks do not carry over.")}</p>
      <label>{t("Điều muốn sửa", "What to change")}
        <textarea rows={3} required minLength={3} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)}
          placeholder={t("vd bỏ Lăng Khải Định, thêm nghỉ trưa ngày 2", "e.g. drop the Tomb of Khai Dinh, add a lunch break on day 2")} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="approval-actions">
        <button className="primary" disabled={busy || note.trim().length < 3}>{busy ? t("Đang gửi...", "Sending...") : t("Gửi yêu cầu sửa", "Request changes")}</button>
      </div>
    </form>
  );
}

function DeleteTrip({ id }: { id: string }) {
  const [sure, setSure] = useState(false);
  async function remove() {
    await api(`/ui/trips/${id}`, { method: "DELETE" });
    go("/trips");
  }
  return (
    <div className="danger-zone">
      {sure ? (
        <>
          <span>{t("Xoá hẳn lịch trình, nhật ký và trace của chuyến này?", "Permanently delete this trip's itinerary, journal and traces?")}</span>
          <button className="danger" onClick={remove}>{t("Xoá", "Delete")}</button>
          <button className="ghost" onClick={() => setSure(false)}>{t("Giữ lại", "Keep")}</button>
        </>
      ) : <button className="ghost" onClick={() => setSure(true)}>{t("Xoá dữ liệu chuyến đi", "Delete trip data")}</button>}
    </div>
  );
}
