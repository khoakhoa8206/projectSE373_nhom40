import { useState, type FormEvent } from "react";
import { api, type ApiError, type Citation, type Narration } from "../api";
import type { Shell } from "../App";
import { distanceM, nearestPoi, useSessionLocation } from "../location";
import { opinionLine, splitCitations } from "../narration";
import { Empty } from "../ui";
import "./narrate-journal.css";

// UC-03 (P3): màn hình Thuyết minh, route #/narrate. Chỉ gửi poi_id và/hoặc câu hỏi lên POST /api/narrate, không gửi
// toạ độ: “Đang ở đây” tìm điểm gần nhất ngay trên trình duyệt (hook vị trí của P4, web/src/location.ts).

/** 1 ý của câu trả lời: marker [doc_id §section] thành link tới source_url (rê chuột xem quote); ý từ review hư cấu có thẻ. */
function AnswerLine({ line, citations }: { line: string; citations: Citation[] }) {
  const { opinion, text } = opinionLine(line);
  return (
    <p className="answer-line">
      {opinion && <span className="tag warn">Review hư cấu · ý kiến, không phải dữ kiện</span>}{" "}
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

export default function NarratePage({ shell, preset }: { shell: Shell; preset: string | null }) {
  const attractions = shell.pois.filter((p) => p.category === "attraction").sort((a, b) => a.name_vi.localeCompare(b.name_vi, "vi"));
  const [poiId, setPoiId] = useState(preset ?? "");
  const [question, setQuestion] = useState("");
  const [detail, setDetail] = useState(false);
  const [lang, setLang] = useState<"vi" | "en">(shell.user?.preferred_lang ?? "vi");
  const [result, setResult] = useState<Narration | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const here = useSessionLocation();
  const nearest = nearestPoi(here.coords, attractions);

  if (!shell.user) {
    return <div className="wrap page"><Empty title="Cần đăng nhập để dùng mục này"><button className="primary" onClick={shell.askLogin}>Đăng nhập</button></Empty></div>;
  }
  async function ask(q: string, poi: string) {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await api<Narration>("/narrate", { json: { question: q.trim() || null, poi_id: poi || null, lang, length: detail ? "detail" : "short" } }));
    } catch (e) {
      setError((e as ApiError).message);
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
    u.lang = lang === "vi" ? "vi-VN" : "en-US";
    speechSynthesis.speak(u);
  }
  function hereNow() {
    if (!nearest) return;
    setPoiId(nearest.poi_id); // chỉ gửi poi_id, toạ độ ở lại trình duyệt
    setQuestion("");
    ask("", nearest.poi_id);
  }

  return (
    <div className="wrap page narrow">
      <h1>Thuyết minh điểm tham quan</h1>
      <p className="muted">Trả lời theo ngôn ngữ bạn chọn, kèm trích dẫn. Kho tri thức không có thì hệ thống nói rõ.</p>
      {!shell.llm && <p className="note small">Thuyết minh cần khoá LLM. Thêm LLM_API_KEY vào file .env rồi khởi động lại.</p>}
      <form className="stack" onSubmit={submit}>
        <label htmlFor="n-poi">Địa điểm</label>
        <select id="n-poi" value={poiId} onChange={(e) => setPoiId(e.target.value)}>
          <option value="">Tìm trong toàn bộ kho</option>
          {attractions.map((p) => <option key={p.poi_id} value={p.poi_id}>{p.name_vi}</option>)}
        </select>
        <label htmlFor="n-q">Câu hỏi</label>
        <input id="n-q" required={!poiId} maxLength={500} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ngọ Môn được xây năm nào?" />
        <label htmlFor="n-lang">Ngôn ngữ trả lời</label>
        <select id="n-lang" value={lang} onChange={(e) => setLang(e.target.value as "vi" | "en")}>
          <option value="vi">Tiếng Việt</option>
          <option value="en">English</option>
        </select>
        <label className="check"><input type="checkbox" checked={detail} onChange={(e) => setDetail(e.target.checked)} /> Bản chi tiết</label>
        <button className="primary" disabled={busy}>{busy ? "Đang tìm..." : "Hỏi"}</button>
      </form>

      <section className="here">
        <h2>Đang ở đây</h2>
        <p className="small">Vị trí chỉ dùng để tìm điểm tham quan gần bạn trong phiên này. Toạ độ không được lưu và không gửi lên máy chủ.</p>
        {here.error && <p className="warn small" role="alert">{here.error}</p>}
        {!here.coords && <button onClick={here.request} disabled={here.asking}>{here.asking ? "Đang lấy vị trí..." : "Tìm điểm gần tôi"}</button>}
        {nearest && here.coords && (
          <div className="here-found">
            <p>Gần bạn nhất: <b>{nearest.name_vi}</b>, khoảng {(distanceM(here.coords, nearest) / 1000).toFixed(1)} km đường chim bay.</p>
            <button className="primary" onClick={hereNow}>Thuyết minh điểm này</button>
            <button className="ghost" onClick={here.clear}>Tắt vị trí</button>
          </div>
        )}
      </section>

      {error && <p className="error" role="alert">{error}</p>}
      {result && (
        <section className="answer" aria-live="polite">
          {result.out_of_kb ? (
            <p className="warn">{result.text}</p>
          ) : (
            <>
              {result.text.split("\n").map((line, i) => <AnswerLine key={i} line={line} citations={result.citations} />)}
              <button className="ghost" onClick={speak}>Đọc thành tiếng</button>
              <h3>Nguồn</h3>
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
        </section>
      )}
    </div>
  );
}
