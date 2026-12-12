import { useEffect, useRef, useState, type ComponentType, type FormEvent, type KeyboardEvent } from "react";
import { api, ApiError, watchRun, type ApprovalAnswer, type ApprovalCardProps, type ApprovalRequest, type Itinerary, type User } from "../api";
import ApprovalAdapter from "../components/ApprovalAdapter";
import { Icon, Plane } from "../icons";
import { t } from "../i18n";
import { Ticker } from "../ui";
import ItineraryPage from "./Itinerary";

type ChatMessage = { role: "user" | "assistant"; text: string };
type Saved = { tripId: string | null; runId: string | null };

function restore(userId: string): Saved {
  try {
    const data = JSON.parse(sessionStorage.getItem(`hue.chat.${userId}`) ?? "null");
    return { tripId: typeof data?.tripId === "string" ? data.tripId : null,
      runId: typeof data?.runId === "string" ? data.runId : null };
  } catch { return { tripId: null, runId: null }; }
}

export default function ProfilePage({ user, onExpired, ApprovalCard = ApprovalAdapter }: {
  user: User;
  onExpired: () => void;
  ApprovalCard?: ComponentType<ApprovalCardProps>;
}) {
  const [saved] = useState(() => restore(user.user_id));
  const [tripId, setTripId] = useState<string | null>(saved.tripId);
  const [activeRun, setActiveRun] = useState<{ id: string } | null>(saved.runId ? { id: saved.runId } : null);
  const [pending, setPending] = useState<ApprovalRequest | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [itinerary, setItinerary] = useState<Itinerary | null>(null);
  const [flying, setFlying] = useState(false); // icon gửi bay đi rồi quay về
  const logEnd = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  // Câu hỏi ask_user được trả lời ngay trong ô chat (server coi tin nhắn là câu trả lời), không cần form riêng.
  const asking = pending?.kind === "ask_user";
  const canSend = !busy && (!pending || asking) && (!activeRun || asking);

  useEffect(() => { logEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, busy]);
  useEffect(() => { // ô nhập tự cao theo nội dung, tối đa ~8 dòng
    const box = input.current;
    if (box) { box.style.height = "auto"; box.style.height = `${Math.min(box.scrollHeight, 200)}px`; }
  }, [text]);

  useEffect(() => {
    try { sessionStorage.setItem(`hue.chat.${user.user_id}`, JSON.stringify({ tripId, runId: activeRun?.id ?? null })); }
    catch { /* Không lưu nội dung hội thoại/key; storage bị chặn không làm hỏng trang. */ }
  }, [tripId, activeRun, user.user_id]);

  // Hội thoại lấy từ server (bảng messages): rời trang rồi quay lại vẫn thấy, agent vẫn chạy nền trong lúc đó.
  async function loadMessages(trip = tripId) {
    if (!trip) return;
    try {
      const rows = await api<{ role: ChatMessage["role"]; content: string }[]>(`/ui/trips/${encodeURIComponent(trip)}/messages`);
      setMessages(rows.map((r) => ({ role: r.role, text: r.content })));
    } catch { /* giữ nội dung đang hiện nếu chưa tải được */ }
  }
  useEffect(() => { void loadMessages(); }, []);

  async function loadItinerary() {
    if (!tripId) return;
    try { setItinerary(await api<Itinerary>(`/trips/${encodeURIComponent(tripId)}/itinerary`)); }
    catch (cause) { if ((cause as ApiError).status !== 404) setError((cause as Error).message); }
  }

  useEffect(() => {
    if (!activeRun) return;
    setBusy(true);
    return watchRun(activeRun.id, {
      onInterrupt: (request) => {
        setPending(request);
        setBusy(false);
        void loadMessages(); // câu hỏi ask_user đã được lưu thành tin nhắn của agent
        if (request.kind !== "ask_user") void loadItinerary();
      },
      onDone: (data) => {
        setBusy(false);
        setActiveRun(null);
        void loadMessages();
        void loadItinerary();
      },
      onError: (message) => { setBusy(false); setError(message); },
    });
  }, [activeRun, tripId]);

  function showError(cause: unknown) {
    const failure = cause as ApiError;
    if (failure.status === 401) onExpired();
    setError(failure.status === 404 || failure.status === 405
      ? t("Backend hiện chưa có API messages/resume của P1. Bạn có thể dùng Nhập nhanh; không có kết quả hội thoại giả.", "The backend does not have the messages/resume API yet. Use quick entry instead; no fake chat results are shown.")
      : failure.message);
  }

  async function send(event?: FormEvent, preset?: string) {
    event?.preventDefault();
    const content = (preset ?? text).trim();
    if (!content || !canSend) return;
    setBusy(true); setError(""); setFlying(true);
    setMessages((old) => [...old, { role: "user", text: content }]);
    setText("");
    try {
      const trip = tripId ?? (await api<{ trip_id: string }>("/trips", { json: {} })).trip_id;
      setTripId(trip);
      const result = await api<{ run_id: string }>(`/trips/${encodeURIComponent(trip)}/messages`, { json: { text: content } });
      setPending(null); setActiveRun({ id: result.run_id });
    } catch (cause) {
      setBusy(false); setText(content); setMessages((old) => old.slice(0, -1)); showError(cause);
    }
  }

  function onKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter gửi, Shift+Enter xuống dòng; bỏ qua khi đang gõ dấu tiếng Việt (IME chưa chốt chữ)
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) void send(event);
  }

  const suggestions = [
    t("Đi Huế mùa nào đẹp?", "When is the best time to visit Hue?"),
    t("Bún bò Huế có gì đặc biệt?", "What makes bún bò Huế special?"),
    t("Từ 27/12 đến 28/12/2026, 2 người lớn, ngân sách 3 triệu, thích lịch sử và ẩm thực",
      "27–28 Dec 2026, 2 adults, 3 million VND budget, into history and food"),
  ];

  async function resume(answer: ApprovalAnswer) {
    if (!pending || !tripId || busy) return;
    setBusy(true); setError("");
    try {
      const result = await api<{ run_id: string }>(`/trips/${encodeURIComponent(tripId)}/resume`, {
        json: { approval_id: pending.approval_id, ...answer },
      });
      if (pending.kind === "ask_user") setMessages((old) => [...old, { role: "user", text: JSON.stringify(answer.response) }]);
      setPending(null); setActiveRun({ id: result.run_id });
    } catch (cause) { setBusy(false); showError(cause); }
  }

  return <main className="chat-page">
    <section className="chat-card">
      <header className="chat-head">
        <h2>{t("Cố Đô Guide", "Co Do Guide")}</h2>
        <p className="muted tiny">{t("Hỏi gì về Huế cũng được, hoặc kể chuyến đi để mình lên lịch. Câu trả lời có trích nguồn.",
          "Ask anything about Hue, or describe your trip and I'll plan it. Answers cite their sources.")}</p>
      </header>
      <div role="log" aria-label={t("Hội thoại chuyến đi", "Trip chat")} aria-live="polite" className="chat-log">
        {messages.length === 0 && !busy && <div className="chat-empty">
          <p>{t("Xin chào! Bạn muốn biết gì về Huế?", "Hi! What would you like to know about Hue?")}</p>
          <div className="chat-suggest">
            {suggestions.map((s) => <button key={s} type="button" disabled={!canSend} onClick={() => void send(undefined, s)}>{s}</button>)}
          </div>
        </div>}
        {messages.map((message, index) => <div key={index} className={`msg ${message.role}`}>
          {message.role === "assistant" && <span className="avatar" aria-hidden="true">AI</span>}
          <p className="bubble"><span className="sr-only">{message.role === "user" ? t("Bạn: ", "You: ") : "Agent: "}</span>{message.text}</p>
        </div>)}
        {busy && <div className="msg assistant" role="status">
          <span className="avatar thinking" aria-hidden="true">AI<i className="orbit"><Plane size={14} /></i></span>
          <p className="bubble thinking-text"><span className="sr-only">{t("Agent đang trả lời…", "The agent is replying…")}</span>
            <Ticker lines={[t("Đang đọc câu hỏi…", "Reading your message…"), t("Đang tra tư liệu về Huế…", "Looking up Hue sources…"),
              t("Đang đối chiếu nguồn trích dẫn…", "Checking citations…"), t("Đang soạn câu trả lời…", "Writing the reply…")]} /></p>
        </div>}
        <div ref={logEnd} />
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {error && activeRun && <button disabled={busy} onClick={() => { setError(""); setActiveRun({ id: activeRun.id }); }}>{t("Kết nối lại run", "Reconnect to run")}</button>}
      {pending && !asking && <ApprovalCard key={pending.approval_id} request={pending} busy={busy} onAnswer={resume} />}
      <form className="composer" onSubmit={send}>
        <label className="sr-only" htmlFor="chat-input">{t("Tin nhắn", "Message")}</label>
        <textarea id="chat-input" ref={input} rows={1} maxLength={2000} value={text} disabled={!canSend}
          placeholder={asking ? t("Trả lời agent…", "Reply to the agent…") : t("Nhắn cho Cố Đô Guide…", "Message Co Do Guide…")}
          onChange={(event) => setText(event.target.value)} onKeyDown={onKey} />
        <button type="submit" className="send" disabled={!canSend || !text.trim()} aria-label={t("Gửi", "Send")}>
          <span className={flying ? "send-ico fly" : "send-ico"} onAnimationEnd={() => setFlying(false)}><Icon name="send" /></span>
        </button>
      </form>
      <p className="muted tiny chat-hint">{t("Enter để gửi · Shift+Enter xuống dòng · Chỉ hỗ trợ Huế", "Enter to send · Shift+Enter for a new line · Hue only")}</p>
    </section>
    {itinerary && <ItineraryPage itinerary={itinerary} />}
  </main>;
}
