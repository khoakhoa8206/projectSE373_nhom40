import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { t } from "../i18n";
import { Plane } from "../icons";

const INTRO_SEEN_KEY = "codo_intro_seen";
const FLIGHT_MS = 2000; // máy bay bay hết đường cong
const TEAR_AT = 1450; // bầu trời bắt đầu xé ra
const END_AT = 2300; // gỡ lớp phủ
const PUFFS = 16; // số vệt gió đặt dọc đường bay

type Pt = { x: number; y: number };

/** Đường cong bezier bậc 3 theo tỉ lệ khung nhìn: từ dưới trái, võng xuống rồi vút lên góc phải trên. */
function curve(w: number, h: number): [Pt, Pt, Pt, Pt] {
  return [{ x: -0.12 * w, y: 0.8 * h }, { x: 0.32 * w, y: 1.02 * h }, { x: 0.58 * w, y: 0.12 * h }, { x: 1.15 * w, y: 0.06 * h }];
}
function at([a, b, c, d]: [Pt, Pt, Pt, Pt], s: number): Pt {
  const u = 1 - s;
  return { x: u * u * u * a.x + 3 * u * u * s * b.x + 3 * u * s * s * c.x + s * s * s * d.x,
    y: u * u * u * a.y + 3 * u * u * s * b.y + 3 * u * s * s * c.y + s * s * s * d.y };
}
const ease = (p: number) => 0.5 - Math.cos(Math.PI * p) / 2; // easeInOutSine: cất cánh và ra khỏi màn hình đều mềm

/** Mép giấy xé: đường răng cưa ngẫu nhiên nhưng cố định giữa hai nửa để khớp nhau. */
function tornEdge(steps = 22): number[] {
  return Array.from({ length: steps + 1 }, (_, i) => 50 + Math.sin(i * 2.3) * 2.2 + ((i * 37) % 5) * 0.7);
}

/** Màn mở đầu 1 lần mỗi phiên: máy bay kéo gió qua bầu trời Huế rồi trời "xé" ra để lộ trang chủ.
 * Chỉ animate transform/opacity; có nút Bỏ qua (và phím Esc); prefers-reduced-motion thì không hiện. */
export default function IntroFlight() {
  const [visible, setVisible] = useState(() => {
    if (typeof window === "undefined") return false;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return false;
    try { return !sessionStorage.getItem(INTRO_SEEN_KEY); } catch { return false; }
  });
  const [torn, setTorn] = useState(false);
  const planeRef = useRef<HTMLDivElement>(null);
  const size = useMemo(() => ({ w: window.innerWidth, h: window.innerHeight }), []);
  const path = useMemo(() => curve(size.w, size.h), [size]);
  const edge = useMemo(() => tornEdge(), []);
  // Vị trí từng vệt gió theo thời điểm máy bay đi qua (cùng hàm ease) để vệt hiện đúng sau đuôi
  const puffs = useMemo(() => Array.from({ length: PUFFS }, (_, i) => {
    const p = (i + 1) / (PUFFS + 2);
    return { ...at(path, ease(p)), delay: p * FLIGHT_MS };
  }), [path]);

  useEffect(() => {
    if (!visible) return;
    try { sessionStorage.setItem(INTRO_SEEN_KEY, "1"); } catch { /* storage bị chặn: chỉ là không nhớ đã xem */ }
    const plane = planeRef.current;
    const start = performance.now();
    let raf = 0;
    const frame = (now: number) => {
      const p = Math.min(1, (now - start) / FLIGHT_MS);
      const s = ease(p);
      const pt = at(path, s);
      const ahead = at(path, Math.min(1, s + 0.01));
      const deg = Math.atan2(ahead.y - pt.y, ahead.x - pt.x) * (180 / Math.PI);
      if (plane) plane.style.transform = `translate3d(${pt.x.toFixed(1)}px, ${pt.y.toFixed(1)}px, 0) rotate(${deg.toFixed(1)}deg)`;
      if (p < 1) raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
    const tear = window.setTimeout(() => setTorn(true), TEAR_AT);
    const end = window.setTimeout(() => setVisible(false), END_AT);
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setVisible(false); };
    window.addEventListener("keydown", onKey);
    return () => { cancelAnimationFrame(raf); clearTimeout(tear); clearTimeout(end); window.removeEventListener("keydown", onKey); };
  }, [visible, path]);

  if (!visible) return null;
  const n = edge.length - 1;
  const top = `polygon(0 0, 100% 0, ${edge.map((y, i) => `${100 - (i / n) * 100}% ${y + 2}%`).join(", ")})`;
  const bottom = `polygon(${edge.map((y, i) => `${(i / n) * 100}% ${edge[n - i] - 2}%`).join(", ")}, 100% 100%, 0 100%)`;

  return (
    <div className={torn ? "intro torn" : "intro"}>
      <div className="intro-sky top" style={{ clipPath: top }} aria-hidden="true" />
      <div className="intro-sky bottom" style={{ clipPath: bottom }} aria-hidden="true" />
      <div className="intro-air" aria-hidden="true">
        {[0, 1, 2, 3, 4].map((i) => <span key={i} className={`intro-cloud c${i}`} />)}
        {Array.from({ length: 9 }, (_, i) => (
          <i key={i} className="intro-gust" style={{ top: `${8 + ((i * 41) % 84)}%`, animationDelay: `${(i * 173) % 900}ms` } as CSSProperties} />
        ))}
        {puffs.map((q, i) => (
          // vị trí đứng yên bằng left/top; animation chỉ đổi transform (scale) và opacity
          <b key={i} className="intro-puff" style={{ left: `${q.x.toFixed(0)}px`, top: `${q.y.toFixed(0)}px`, animationDelay: `${q.delay.toFixed(0)}ms` }} />
        ))}
        <div className="intro-plane" ref={planeRef} style={{ transform: `translate3d(${path[0].x}px, ${path[0].y}px, 0)` }}>
          <span className="intro-wind"><i /><i /><i /></span>
          <Plane size={size.w < 600 ? 54 : 76} className="intro-plane-svg" />
        </div>
      </div>
      <div className="intro-brand">
        <p className="intro-logo">Cố Đô <span>Guide</span></p>
        <p className="intro-tag">{t("Cất cánh tới Huế", "Taking off to Hue")}</p>
      </div>
      <button className="intro-skip" type="button" onClick={() => setVisible(false)}>{t("Bỏ qua", "Skip")}</button>
    </div>
  );
}
