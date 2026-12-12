import { useEffect, useState, type FormEvent } from "react";
import { api, type ApiError, type Citation, type Claim, type Narration, type Poi, type TraceEvent } from "../api";
import type { Shell } from "../App";
import { getLang, poiName, t } from "../i18n";
import { distanceM, nearestPoi, useSessionLocation } from "../location";
import { guardrailNote, opinionLine, splitCitations } from "../narration";
import { ClaimBadge, Empty, hoursText, Photo, PhotoCredit, priceText, Skeleton, vnd } from "../ui";
import "./narrate-journal.css";

// UC-03 (P3): màn hình Thuyết minh, route #/narrate. Chỉ gửi poi_id và/hoặc câu hỏi lên POST /api/narrate, không gửi
// toạ độ: “Đang ở đây” tìm điểm gần nhất ngay trên trình duyệt (hook vị trí của P4, web/src/location.ts).

type Failure = { message: string; runId: string | null };

/** 1 ý của câu trả lời: marker [doc_id §section] thành link tới source_url (rê chuột xem quote); ý từ review hư cấu có thẻ. */
function AnswerLine({ line, citations }: { line: string; citations: Citation[] }) {
  const { opinion, text } = opinionLine(line);
  return (
    <p className="answer-line">
      {opinion && <span className="tag warn">{t("Review hư cấu · ý kiến, không phải dữ kiện", "Fictional review · opinion, not fact")}</span>}{" "}
      {splitCitations(text, citations).map((p, i) =>
        p.kind === "text" ? (
          p.text
        ) : p.citation ? (
          <a key={i} className="cite" href={p.citation.source_url} target="_blank" rel="noreferrer" title={`“${p.citation.quote}”`}>
            [{p.doc_id} §{p.section}]
          </a>
        ) : (
          <span key={i} className="cite muted">[{p.doc_id} §{p.section}]</span>
        ),
      )}
    </p>
  );
}

/** Giờ, giá của điểm đang thuyết minh gắn ClaimBadge (P4). Lời thuyết minh không nêu giờ, giá (UC-03), nên phần này lấy
 * thẳng dữ liệu nguồn của POI: có giá trị → đã xác minh (source_url, verified_at của dòng POI); NULL → chưa xác minh. */
function PoiFacts({ poi }: { poi: Poi }) {
  const base = { target_id: poi.poi_id, source_url: poi.source_url, verified_at: poi.verified_at, corrected_text: null };
  const rows: { label: string; value: string; claim: Claim }[] = [
    { label: t("Giờ mở cửa", "Opening hours"), value: poi.opening_hours ? hoursText(poi.opening_hours) : t("chưa có dữ liệu", "no data yet"),
      claim: { ...base, claim_type: "opening_hours", claim_text: poi.opening_hours ?? "", status: poi.opening_hours ? "verified" : "unverified" } },
    { label: t("Vé", "Ticket"), value: poi.ticket_price_vnd != null ? priceText(poi) : t("chưa có dữ liệu", "no data yet"),
      claim: { ...base, claim_type: "price", claim_text: poi.ticket_price_vnd != null ? vnd(poi.ticket_price_vnd) : "",
               status: poi.ticket_price_vnd != null ? "verified" : "unverified" } },
  ];
  return (
    <div className="poi-facts">
      <p className="small"><b>{t("Giờ, giá của", "Hours and price of")} {poiName(poi)}</b> <span className="muted">· {t("dữ liệu nguồn của địa điểm, lời thuyết minh không nêu giờ, giá", "from the place's sourced data; the narration itself never states hours or prices")}</span></p>
      <ul className="verify-lines">
        {rows.map((r) => (
          <li key={r.label}>
            <span className="small">{r.label}: {r.value}</span>
            <div className="tags"><ClaimBadge c={r.claim} /></div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Các bước của agent theo run_id (GET /api/runs/{run_id}/trace): node, tool, LLM; guardrail kèm 1 câu giải thích. */
function Steps({ runId, open = false }: { runId: string; open?: boolean }) {
  const [events, setEvents] = useState<TraceEvent[] | null>(null);
  const [error, setError] = useState("");
  const load = () => { if (!events) api<TraceEvent[]>(`/runs/${runId}/trace`).then(setEvents, (e: ApiError) => setError(e.message)); };
  useEffect(() => { if (open) load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps -- mở sẵn (lỗi) thì tải ngay
  return (
    <details className="trace steps" open={open} onToggle={(e) => e.currentTarget.open && load()}>
      <summary>{t("Các bước của agent", "Agent steps")} · <code>{runId}</code></summary>
      {!events && !error && <p className="muted small">{t("Đang tải log…", "Loading log…")}</p>}
      {error && <p className="error small">{error}</p>}
      {events && (
        <ol className="timeline">
          {events.filter((e) => e.kind !== "node_end").map((e) => {
            const note = e.kind === "guardrail" ? guardrailNote(e.name, e.result) : null;
            return (
              <li key={e.seq} className={e.error ? "err" : undefined}>
                <b>{e.node}</b> · {e.kind}{e.name && ` · ${e.name}`}{note && <span className="step-note"> — {note}</span>}
                {e.error && ` · ${t("lỗi", "error")}: ${e.error}`}
              </li>
            );
          })}
        </ol>
      )}
    </details>
  );
}

export default function NarratePage({ shell, preset }: { shell: Shell; preset: string | null }) {
  const attractions = shell.pois.filter((p) => p.category === "attraction").sort((a, b) => poiName(a).localeCompare(poiName(b), getLang()));
  const [poiId, setPoiId] = useState(preset ?? "");
  const [question, setQuestion] = useState("");
  const [detail, setDetail] = useState(false);
  const [result, setResult] = useState<(Narration & { lang: "vi" | "en" }) | null>(null);
  const [asked, setAsked] = useState<{ q: string; poi: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const here = useSessionLocation();
  const nearest = nearestPoi(here.coords, attractions);

  if (!shell.user) {
    return <div className="wrap page"><Empty title={t("Cần đăng nhập để dùng mục này", "Log in to use this section")}><button className="primary" onClick={shell.askLogin}>{t("Đăng nhập", "Log in")}</button></Empty></div>;
  }
  async function ask(q: string, poi: string) {
    setBusy(true);
    setFailure(null);
    setResult(null);
    setAsked({ q, poi });
    try {
      const lang = getLang(); // trả lời theo chế độ VN/US lúc bấm, không giữ lựa chọn cũ của trang
      setResult({ ...(await api<Narration>("/narrate", { json: { question: q.trim() || null, poi_id: poi || null, lang, length: detail ? "detail" : "short" } })), lang });
    } catch (e) {
      const err = e as ApiError;
      if (err.status === 401) shell.askLogin();
      // 500 của /api/narrate trả kèm run_id để xem các bước đã chạy tới đâu
      setFailure({ message: err.message, runId: (err.detail as { run_id?: string } | undefined)?.run_id ?? null });
    } finally {
      setBusy(false);
    }
  }
  function submit(e: FormEvent) {
    e.preventDefault();
    ask(question, poiId);
  }
  function speak() {
    if (!result) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(result.text.replace(/\[[^\]]*§[^\]]*\]/g, ""));
    u.lang = result.lang === "vi" ? "vi-VN" : "en-US";
    speechSynthesis.speak(u);
  }
  function hereNow() {
    if (!nearest) return;
    setPoiId(nearest.poi_id); // chỉ gửi poi_id, toạ độ ở lại trình duyệt
    setQuestion("");
    ask("", nearest.poi_id);
  }
  const selected = attractions.find((p) => p.poi_id === poiId); // ảnh của điểm đang chọn để thuyết minh
  const askedPoi = attractions.find((p) => p.poi_id === asked?.poi);

  return (
    <div className="wrap page narrow">
      <h1>{t("Thuyết minh điểm tham quan", "Site narration")}</h1>
      <p className="muted">{t("Trả lời bằng ngôn ngữ đang chọn (VN/US), kèm trích dẫn. Kho tri thức không có thì hệ thống nói rõ.", "Answers in the selected language (VN/US), with citations. If the knowledge base has nothing, it says so.")}</p>
      {!shell.llm && <p className="note small">{t("Thuyết minh cần khoá LLM. Thêm LLM_API_KEY vào file .env rồi khởi động lại.", "Narration needs an LLM key. Add LLM_API_KEY to .env and restart.")}</p>}
      <form className="stack" onSubmit={submit} aria-busy={busy}>
        <label htmlFor="n-poi">{t("Địa điểm", "Place")}</label>
        <select id="n-poi" value={poiId} onChange={(e) => setPoiId(e.target.value)}>
          <option value="">{t("Tìm trong toàn bộ kho", "Search the whole knowledge base")}</option>
          {attractions.map((p) => <option key={p.poi_id} value={p.poi_id}>{poiName(p)}</option>)}
        </select>
        {selected && (
          <figure className="narrate-photo">
            <Photo poi={selected} />
            <figcaption><PhotoCredit poi={selected} /></figcaption>
          </figure>
        )}
        <label htmlFor="n-q">{t("Câu hỏi", "Question")}</label>
        <input id="n-q" required={!poiId} maxLength={500} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={t("Ngọ Môn được xây năm nào?", "When was the Noon Gate built?")} />
        <label className="check"><input type="checkbox" checked={detail} onChange={(e) => setDetail(e.target.checked)} /> {t("Bản chi tiết", "Detailed version")}</label>
        <button className="primary" disabled={busy}>{busy ? t("Đang tìm...", "Searching...") : t("Hỏi", "Ask")}</button>
      </form>

      <section className="here">
        <h2>{t("Đang ở đây", "I'm here")}</h2>
        <p className="small">{t("Vị trí chỉ dùng để tìm điểm tham quan gần bạn trong phiên này. Toạ độ không được lưu và không gửi lên máy chủ.", "Your location is only used to find nearby sights during this session. Coordinates are never stored or sent to the server.")}</p>
        {here.error && <p className="warn small" role="alert">{here.error}</p>}
        {!here.coords && <button onClick={here.request} disabled={here.asking}>{here.asking ? t("Đang lấy vị trí...", "Getting location...") : t("Tìm điểm gần tôi", "Find sights near me")}</button>}
        {nearest && here.coords && (
          <div className="here-found">
            <p>{t("Gần bạn nhất", "Closest to you")}: <b>{poiName(nearest)}</b>, {t("khoảng", "about")} {(distanceM(here.coords, nearest) / 1000).toFixed(1)} {t("km đường chim bay", "km as the crow flies")}.</p>
            <button className="primary" onClick={hereNow} disabled={busy}>{t("Thuyết minh điểm này", "Narrate this place")}</button>
            <button className="ghost" onClick={here.clear}>{t("Tắt vị trí", "Turn off location")}</button>
          </div>
        )}
      </section>

      {busy && (
        <section className="answer narrate-loading" aria-live="polite">
          <p className="small"><span className="spinner" aria-hidden /> {t("Agent đang tìm trong kho tri thức (vector + từ khoá) rồi viết câu trả lời có trích dẫn…", "The agent is searching the knowledge base (vector + keyword) and writing a cited answer…")}</p>
          <Skeleton rows={3} />
        </section>
      )}

      {failure && (
        <section className="answer narrate-failed" role="alert">
          <p className="error">{t("Chưa thuyết minh được", "Narration failed")}: {failure.message}</p>
          <p className="muted small">{t("Không có câu trả lời nào được hiển thị thay cho lỗi.", "No answer is shown in place of the error.")}{failure.runId && t(" Các bước đã chạy được ghi theo run_id bên dưới.", " The steps that ran are logged under the run_id below.")}</p>
          {asked && <button onClick={() => ask(asked.q, asked.poi)}>{t("Thử lại", "Try again")}</button>}
          {failure.runId && <Steps key={failure.runId} runId={failure.runId} open />}
        </section>
      )}

      {result && (
        <section className={`answer${result.out_of_kb ? " narrate-oob" : ""}`} aria-live="polite">
          {result.out_of_kb ? (
            <>
              <p><span className="tag warn">{t("Ngoài kho tri thức", "Outside the knowledge base")}</span></p>
              <p className="oob-text">{result.text}</p>
              <p className="muted small">
                {t("Kho tri thức Huế chưa có tài liệu trả lời câu này nên agent không đoán và không trích dẫn. Hãy hỏi về một địa điểm khác hoặc chọn điểm trong danh sách.",
                  "The Huế knowledge base has no document answering this, so the agent does not guess or cite. Ask about another place or pick one from the list.")}
              </p>
            </>
          ) : (
            <>
              {result.text.split("\n").map((line, i) => <AnswerLine key={i} line={line} citations={result.citations} />)}
              <button className="ghost" onClick={speak}>{t("Đọc thành tiếng", "Read aloud")}</button>
              <h3>{t("Nguồn", "Sources")}</h3>
              <ol className="sources">
                {result.citations.map((c) => (
                  <li key={c.doc_id + c.section} className="citation small">
                    <a href={c.source_url} target="_blank" rel="noreferrer">[{c.doc_id} §{c.section}]</a>
                    <blockquote className="muted">“{c.quote}”</blockquote>
                  </li>
                ))}
              </ol>
            </>
          )}
          {askedPoi && <PoiFacts poi={askedPoi} />}
          <Steps key={result.run_id} runId={result.run_id} />
        </section>
      )}
    </div>
  );
}
