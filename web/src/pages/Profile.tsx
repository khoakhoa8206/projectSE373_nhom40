import { useEffect, useRef, useState, type ComponentType, type FormEvent, type KeyboardEvent } from "react";
import { api, ApiError, watchRun, type ApprovalAnswer, type ApprovalCardProps, type ApprovalRequest, type Claim, type Itinerary, type MemoryRow, type User } from "../api";
import ApprovalAdapter from "../components/ApprovalAdapter";
import { Icon, Plane } from "../icons";
import { getLang, t } from "../i18n";
import { MERGE_WAIT_MS, mergeQueue } from "../outbox";
import { interest, memoryKind, Skeleton, Ticker } from "../ui";
import ItineraryPage from "./Itinerary";

type ChatMessage = { role: "user" | "assistant"; text: string };
type Chat = { trip_id: string; last_at: string; title: string; has_itinerary: number; run_id: string | null };
type Saved = { tripId: string | null; runId: string | null; memoryOff: string[] };
/** Loại lỗi để hiện hướng xử lý đúng: API chết (mất kết nối/5xx), LLM quá thời gian, hay lỗi khác. */
type Failure = { kind: "api_down" | "llm_timeout" | "other"; message: string };

export function classify(cause: unknown): Failure {
  const status = (cause as ApiError)?.status;
  const message = (cause as Error)?.message ?? String(cause);
  if (/timeout|timed out|quá thời gian|hết thời gian|ReadTimeout|504/i.test(message) || status === 504) {
    return { kind: "llm_timeout", message };
  }
  if (status === 0 || (typeof status === "number" && status >= 500)) return { kind: "api_down", message };
  return { kind: "other", message };
}

function restore(userId: string): Saved {
  try {
    const data = JSON.parse(sessionStorage.getItem(`hue.chat.${userId}`) ?? "null");
    return { tripId: typeof data?.tripId === "string" ? data.tripId : null,
      runId: typeof data?.runId === "string" ? data.runId : null,
      memoryOff: Array.isArray(data?.memoryOff) ? data.memoryOff : [] };
  } catch { return { tripId: null, runId: null, memoryOff: [] }; }
}

type Props = { user: User; onExpired: () => void; ApprovalCard?: ComponentType<ApprovalCardProps> };

/** Đổi hội thoại = dựng lại ChatRoom bằng key mới: tin nhắn, câu hỏi đang chờ, stream của hội thoại cũ không lẫn sang. */
export default function ProfilePage(props: Props) {
  const [room, setRoom] = useState(() => ({ key: 0, saved: restore(props.user.user_id) }));
  return <ChatRoom key={room.key} {...props} saved={room.saved} onSwitch={(saved) => setRoom((old) => ({ key: old.key + 1, saved }))} />;
}

function ChatRoom({ user, onExpired, ApprovalCard = ApprovalAdapter, saved, onSwitch }: Props & {
  saved: Saved;
  onSwitch: (next: Saved) => void;
}) {
  const [tripId, setTripId] = useState<string | null>(saved.tripId);
  const [activeRun, setActiveRun] = useState<{ id: string } | null>(saved.runId ? { id: saved.runId } : null);
  const [chats, setChats] = useState<Chat[]>([]);
  const [pending, setPending] = useState<ApprovalRequest | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [queue, setQueue] = useState<string[]>([]); // ponytail: tin chờ gộp nằm trong RAM, đóng trang trong lúc chờ là mất
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const error = failure?.message ?? "";
  const setError = (message: string) => setFailure(message ? classify(new Error(message)) : null);
  const [itinerary, setItinerary] = useState<Itinerary | null>(null);
  const [flying, setFlying] = useState(false); // icon gửi bay đi rồi quay về
  const [memories, setMemories] = useState<MemoryRow[] | null>(null); // null = chưa tải được: không gửi lựa chọn nào
  const [memoryOff, setMemoryOff] = useState(saved.memoryOff); // lưu mục BỎ chọn, nên mục mới lưu sau này tự được dùng
  const memoryUsed = memories?.filter((m) => !memoryOff.includes(m.memory_id)) ?? [];
  const logEnd = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  // Câu hỏi ask_user được trả lời ngay trong ô chat (server coi tin nhắn là câu trả lời), không cần form riêng.
  const asking = pending?.kind === "ask_user";
  const canType = !pending || asking; // agent đang trả lời vẫn gõ tiếp được, tin vào hàng chờ
  const canSend = !busy && canType && (!activeRun || asking);

  useEffect(() => { logEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, busy, queue]);
  useEffect(() => { // ngừng gõ MERGE_WAIT_MS mới gửi; gõ hoặc gửi thêm câu thì đếm lại
    if (!queue.length || !canSend) return;
    const timer = setTimeout(() => void flush(), MERGE_WAIT_MS);
    return () => clearTimeout(timer);
  }, [queue, text, canSend]);
  useEffect(() => { // agent dừng ở bước duyệt: trả tin chưa gửi về ô nhập, không tự coi là ý kiến duyệt
    if (canType || !queue.length) return;
    setText((old) => [...queue, old].filter(Boolean).join("\n"));
    setQueue([]);
  }, [canType, queue]);
  useEffect(() => { // ô nhập tự cao theo nội dung, tối đa ~8 dòng
    const box = input.current;
    if (box) { box.style.height = "auto"; box.style.height = `${Math.min(box.scrollHeight, 200)}px`; }
  }, [text]);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loadingTrip, setLoadingTrip] = useState(!!saved.tripId);

  useEffect(() => {
    try { sessionStorage.setItem(`hue.chat.${user.user_id}`, JSON.stringify({ tripId, runId: activeRun?.id ?? null, memoryOff })); }
    catch { /* Không lưu nội dung hội thoại/key; storage bị chặn không làm hỏng trang. */ }
  }, [tripId, activeRun, memoryOff, user.user_id]);
  useEffect(() => { // lúc mở trang và mỗi khi lượt chạy đổi trạng thái: người dùng có thể vừa lưu thêm mục
    api<{ items: MemoryRow[] }>("/memory").then((r) => setMemories(r.items), () => { /* chat vẫn dùng được */ });
    void loadChats();
  }, [activeRun]);

  async function loadChats() {
    try { setChats(await api<Chat[]>("/ui/chats")); } catch { /* chat vẫn dùng được */ }
  }
  function open(chat: Chat | null) { // null = cuộc trò chuyện mới; agent của hội thoại cũ vẫn chạy nền ở server
    if (queue.length && !confirm(t("Tin nhắn đang chờ gửi sẽ bị bỏ. Chuyển hội thoại?", "Messages waiting to be sent will be dropped. Switch chats?"))) return;
    onSwitch({ tripId: chat?.trip_id ?? null, runId: chat?.run_id ?? null, memoryOff });
  }
  async function remove(chat: Chat) {
    if (!confirm(chat.has_itinerary
      ? t(`Xoá hội thoại "${chat.title}"? Lịch trình và nhật ký của chuyến này cũng bị xoá, không khôi phục được.`,
        `Delete the chat "${chat.title}"? Its itinerary and journal are deleted too and cannot be recovered.`)
      : t(`Xoá hội thoại "${chat.title}"? Không khôi phục được.`, `Delete the chat "${chat.title}"? This cannot be undone.`))) return;
    setError("");
    try { await api(`/ui/trips/${encodeURIComponent(chat.trip_id)}`, { method: "DELETE" }); }
    catch (cause) { if ((cause as ApiError).status !== 404) { showError(cause); return; } } // 404: đã xoá ở tab khác
    if (chat.trip_id === tripId) onSwitch({ tripId: null, runId: null, memoryOff });
    else void loadChats();
  }

  // Hội thoại lấy từ server (bảng messages): rời trang rồi quay lại vẫn thấy, agent vẫn chạy nền trong lúc đó.
  async function loadMessages(trip = tripId) {
    if (!trip) return;
    try {
      const rows = await api<{ role: ChatMessage["role"]; content: string }[]>(`/ui/trips/${encodeURIComponent(trip)}/messages`);
      setMessages(rows.map((r) => ({ role: r.role, text: r.content })));
    } catch (cause) {
      if ((cause as ApiError).status === 404) { onSwitch({ tripId: null, runId: null, memoryOff }); return; } // chuyến đã bị xoá ở trang khác
      if ((cause as ApiError).status === 0 || (cause as ApiError).status >= 500) setFailure(classify(cause));
      /* lỗi khác: giữ nội dung đang hiện */
    } finally { setLoadingTrip(false); }
  }
  useEffect(() => { void loadMessages(); void loadItinerary(); }, []);

  async function loadItinerary() {
    if (!tripId) return;
    try { setItinerary(await api<Itinerary>(`/trips/${encodeURIComponent(tripId)}/itinerary`)); }
    catch (cause) { if ((cause as ApiError).status !== 404) setFailure(classify(cause)); return; }
    // Nhãn kiểm chứng UC-11 (nếu đã chạy verify); thiếu thì lịch trình vẫn hiện với tag "chưa xác minh".
    try { setClaims((await api<{ claims?: Claim[] }>(`/ui/trips/${encodeURIComponent(tripId)}`)).claims ?? []); }
    catch { setClaims([]); }
  }

  useEffect(() => {
    if (!activeRun) return;
    setBusy(true);
    return watchRun(activeRun.id, {
      onPlanning: () => void loadMessages(), // hiện ngay câu "đã ghi…, bắt đầu lập lịch", không đợi lập xong
      onInterrupt: (request) => {
        setPending(request);
        setBusy(false);
        void loadMessages(); // câu hỏi ask_user đã được lưu thành tin nhắn của agent
        void loadChats(); // vừa có lịch trình: hộp xác nhận xoá phải cảnh báo mất lịch trình
        if (request.kind !== "ask_user") void loadItinerary();
      },
      onDone: (data) => {
        setBusy(false);
        setActiveRun(null); // lượt lỗi cũng đã kết thúc: phải nhắn tiếp được
        if (data.status === "failed") setFailure(classify(new Error(t(`Agent gặp lỗi, bạn nhắn lại giúp mình nhé. Chi tiết: ${data.message ?? "không rõ"}`,
          `The agent hit an error, please send your message again. Details: ${data.message ?? "unknown"}`))));
        void loadMessages();
        void loadItinerary();
      },
      onError: (message) => { setBusy(false); setFailure(classify(new Error(message))); },
    });
  }, [activeRun, tripId]);

  function showError(cause: unknown) {
    const failure = cause as ApiError;
    if (failure.status === 401) onExpired();
    if (failure.status !== 404 && failure.status !== 405) { setFailure(classify(cause)); return; }
    setError(failure.status === 404 || failure.status === 405
      ? t("Backend hiện chưa có API messages/resume của P1. Bạn có thể dùng Nhập nhanh; không có kết quả hội thoại giả.", "The backend does not have the messages/resume API yet. Use quick entry instead; no fake chat results are shown.")
      : failure.message);
  }

  function send(event?: FormEvent, preset?: string) {
    event?.preventDefault();
    const content = (preset ?? text).trim();
    if (!content || !canType) return;
    setError(""); setFlying(true);
    setQueue((old) => [...old, content]);
    setText("");
  }

  async function flush() {
    const { text: content, count } = mergeQueue(queue);
    setBusy(true);
    setQueue((old) => old.slice(count));
    setMessages((old) => [...old, { role: "user", text: content }]);
    try {
      const trip = tripId ?? (await api<{ trip_id: string }>("/trips", { json: {} })).trip_id;
      setTripId(trip);
      const result = await api<{ run_id: string }>(`/trips/${encodeURIComponent(trip)}/messages`, {
        json: { text: content, memory_ids: memories ? memoryUsed.map((m) => m.memory_id) : null, lang: getLang() },
      });
      setPending(null); setActiveRun({ id: result.run_id });
    } catch (cause) {
      setBusy(false); setText((old) => [content, old].filter(Boolean).join("\n")); setMessages((old) => old.slice(0, -1)); showError(cause);
    }
  }

  function onKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter gửi, Shift+Enter xuống dòng; bỏ qua khi đang gõ dấu tiếng Việt (IME chưa chốt chữ)
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) send(event);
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
        <button type="button" className="chat-new" disabled={!tripId && !messages.length} onClick={() => open(null)}>{t("Cuộc trò chuyện mới", "New chat")}</button>
        {chats.length > 0 && <details className="chat-history">
          <summary>{t(`Hội thoại đã lưu (${chats.length})`, `Saved chats (${chats.length})`)}</summary>
          <ul>
            {chats.map((chat) => <li key={chat.trip_id}>
              <button type="button" className="chat-open" title={chat.title} aria-current={chat.trip_id === tripId ? "true" : undefined}
                disabled={chat.trip_id === tripId} onClick={() => open(chat)}>{chat.title}</button>
              <span className="muted tiny">{new Date(chat.last_at).toLocaleDateString("vi-VN")}</span>
              <button type="button" className="ghost" aria-label={t(`Xoá hội thoại: ${chat.title}`, `Delete chat: ${chat.title}`)}
                onClick={() => void remove(chat)}>{t("Xoá", "Delete")}</button>
            </li>)}
          </ul>
        </details>}
      </header>
      <div role="log" aria-label={t("Hội thoại chuyến đi", "Trip chat")} aria-live="polite" className="chat-log">
        {loadingTrip && <Skeleton rows={3} />}
        {!loadingTrip && messages.length === 0 && !queue.length && !busy && <div className="chat-empty">
          <p>{t("Xin chào! Bạn muốn biết gì về Huế?", "Hi! What would you like to know about Hue?")}</p>
          <div className="chat-suggest">
            {suggestions.map((s) => <button key={s} type="button" disabled={!canSend} onClick={() => send(undefined, s)}>{s}</button>)}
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
        {queue.map((message, index) => <div key={`q${index}`} className="msg user queued">
          <p className="bubble"><span className="sr-only">{t("Bạn (chờ gửi): ", "You (waiting to send): ")}</span>{message}</p>
        </div>)}
        <div ref={logEnd} />
      </div>
      {failure?.kind === "api_down" && <div className="error" role="alert">
        <strong>{t("Không kết nối được máy chủ", "Cannot reach the server")}</strong>
        <p>{t("Backend có thể đang tắt hoặc mất mạng. Lịch trình đã lưu không bị mất; bật lại backend rồi bấm Thử lại.", "The backend may be down or offline. Saved itineraries are kept; restart the backend and press Retry.")}</p>
        <p className="muted small">{failure.message}</p>
        <button onClick={() => { setFailure(null); setLoadingTrip(!!tripId); void loadMessages(); void loadItinerary(); }}>{t("Thử lại", "Retry")}</button>
      </div>}
      {failure?.kind === "llm_timeout" && <div className="error" role="alert">
        <strong>{t("Mô hình AI phản hồi quá lâu", "The AI model timed out")}</strong>
        <p>{t("Không có kết quả bịa: agent dừng khi LLM quá thời gian. Bản tốt nhất đã kiểm (nếu có) vẫn hiện bên dưới. Thử lại sau ít phút.", "No made-up results: the agent stops when the LLM times out. The best checked version (if any) stays below. Try again in a few minutes.")}</p>
        <p className="muted small">{failure.message}</p>
      </div>}
      {failure?.kind === "other" && <p className="error" role="alert">{error}</p>}
      {error && activeRun && <button disabled={busy} onClick={() => { setError(""); setActiveRun({ id: activeRun.id }); }}>{t("Kết nối lại run", "Reconnect to run")}</button>}
      {pending && !asking && <ApprovalCard key={pending.approval_id} request={pending} busy={busy} onAnswer={resume} />}
      {memories && <details className="memory-pick">
        <summary>{memories.length === 0 ? t("Bộ nhớ: chưa có mục nào", "Memory: nothing saved yet")
          : memoryUsed.length === 0 ? t("Bộ nhớ: không dùng cho chuyến này", "Memory: not used for this trip")
          : t(`Bộ nhớ: dùng ${memoryUsed.length}/${memories.length} mục`, `Memory: using ${memoryUsed.length} of ${memories.length}`)}</summary>
        {memories.length === 0
          ? <p className="muted small">{t("Sau khi bạn duyệt một lịch trình, mình sẽ hỏi bạn muốn lưu sở thích nào cho chuyến sau.", "After you approve an itinerary, I'll ask which preferences to save for next time.")}</p>
          : <>
            <p className="muted small">{t("Chọn điều mình nên áp dụng khi lập lịch chuyến này. Thay đổi có hiệu lực từ tin nhắn kế tiếp.", "Pick what I should apply when planning this trip. Changes take effect from your next message.")}</p>
            <div className="memory-chips">
              {memories.map((m) => <label key={m.memory_id}>
                <input type="checkbox" checked={!memoryOff.includes(m.memory_id)}
                  onChange={(e) => setMemoryOff((off) => e.target.checked ? off.filter((id) => id !== m.memory_id) : [...off, m.memory_id])} />
                <span><span className="muted">{memoryKind(m.kind)}:</span> {interest(m.value)}</span>
              </label>)}
            </div>
            <p className="small memory-tools">
              <button type="button" onClick={() => setMemoryOff(memoryUsed.length ? memories.map((m) => m.memory_id) : [])}>
                {memoryUsed.length ? t("Bỏ chọn hết", "Clear all") : t("Chọn hết", "Select all")}</button>
              <a href="#/memory">{t("Sửa hoặc xoá bộ nhớ", "Edit or delete memory")}</a>
            </p>
          </>}
      </details>}
      <form className="composer" onSubmit={send}>
        <label className="sr-only" htmlFor="chat-input">{t("Tin nhắn", "Message")}</label>
        <textarea id="chat-input" ref={input} rows={1} maxLength={2000} value={text} disabled={!canType}
          placeholder={asking ? t("Trả lời agent…", "Reply to the agent…") : t("Nhắn cho Cố Đô Guide…", "Message Co Do Guide…")}
          onChange={(event) => setText(event.target.value)} onKeyDown={onKey} />
        <button type="submit" className="send" disabled={!canType || !text.trim()} aria-label={t("Gửi", "Send")}>
          <span className={flying ? "send-ico fly" : "send-ico"} onAnimationEnd={() => setFlying(false)}><Icon name="send" /></span>
        </button>
      </form>
      <p className="muted tiny chat-hint">{t("Enter để gửi · Shift+Enter xuống dòng · Nhắn liền mấy câu cũng được, mình đọc gộp · Chỉ hỗ trợ Huế", "Enter to send · Shift+Enter for a new line · Messages sent in a row are read together · Hue only")}</p>
    </section>
    {itinerary && <ItineraryPage itinerary={itinerary} claims={claims} />}
  </main>;
}
