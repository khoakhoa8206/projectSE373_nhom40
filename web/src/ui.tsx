import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Poi, PoiFact } from "./api";
import { Icon } from "./icons";
import { getLang, locale, poiName, t } from "./i18n";
import { isClosedForRestoration } from "./price";

export { ClaimBadge } from "./components/ClaimBadge"; // W10-P4-3: trang cũ vẫn import từ ui

export const vnd = (n: number) => (getLang() === "en" ? `${n.toLocaleString(locale())} VND` : `${n.toLocaleString(locale())} đ`);
export const fold = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();
export const go = (path: string) => { location.hash = path; };

/** Giờ địa phương kèm múi giờ cho occurred_at của sự kiện chuyến đi. */
export function localIso(d = new Date()) {
  const off = -d.getTimezoneOffset();
  const pad = (n: number) => String(Math.trunc(Math.abs(n))).padStart(2, "0");
  return `${new Date(d.getTime() + off * 60000).toISOString().slice(0, 19)}${off >= 0 ? "+" : "-"}${pad(off / 60)}:${pad(off % 60)}`;
}

export const category = (c: Poi["category"]) =>
  ({ attraction: t("Điểm tham quan", "Attraction"), food: t("Ẩm thực", "Food"), lodging: t("Lưu trú", "Stay") })[c];

const INTEREST: Record<string, [string, string]> = {
  history: ["Lịch sử", "History"], food: ["Ẩm thực", "Food"], culture: ["Văn hoá", "Culture"], nature: ["Thiên nhiên", "Nature"],
  craft: ["Làng nghề", "Craft villages"], nightlife: ["Về đêm", "Nightlife"], beach: ["Biển", "Beach"],
  photography: ["Chụp ảnh", "Photography"], shopping: ["Mua sắm", "Shopping"],
  relaxed: ["Thong thả", "Relaxed"], moderate: ["Vừa phải", "Moderate"], packed: ["Dày đặc", "Packed"],
};
/** Nhãn sở thích/nhịp độ; giá trị lạ (người dùng tự gõ) trả nguyên văn. */
export const interest = (x: string) => (INTEREST[x] ? t(...INTEREST[x]) : x);

const MEMORY_KIND: Record<string, [string, string]> = {
  food_like: ["Món thích", "Favourite food"], food_dislike: ["Món không ăn", "Food to avoid"], allergy: ["Dị ứng", "Allergy"],
  dietary: ["Chế độ ăn", "Diet"], pace: ["Nhịp đi", "Pace"], interest: ["Sở thích", "Interest"], visited_city: ["Đã đi", "Visited"], other: ["Khác", "Other"],
};
/** Nhãn loại mục bộ nhớ (UC-07). */
export const memoryKind = (k: string) => (MEMORY_KIND[k] ? t(...MEMORY_KIND[k]) : k);

const DAY: Record<string, [string, string]> = {
  Mo: ["T2", "Mon"], Tu: ["T3", "Tue"], We: ["T4", "Wed"], Th: ["T5", "Thu"], Fr: ["T6", "Fri"], Sa: ["T7", "Sat"], Su: ["CN", "Sun"],
};

/** Cú pháp OSM → chữ đọc được. Thiếu nguồn thì hiện giờ mặc định của nhóm kèm nhãn; chỉ để hiển thị, agent vẫn thấy NULL. */
export function hoursText(h: string | null) {
  if (!h) return t("09:00-22:00 (giờ mặc định, chưa xác minh)", "09:00-22:00 (default hours, not verified)");
  if (h === "24/7") return t("Mở cửa 24/24", "Open 24 hours");
  return h.replace(/\b(Mo|Tu|We|Th|Fr|Sa|Su)\b/g, (d) => t(...DAY[d]));
}

/** Dữ kiện bổ sung có nguồn (poi_details.csv) của một địa điểm, theo ngôn ngữ đang chọn. */
export const fact = (p: Poi, field: PoiFact["field"]) => p.details?.find((d) => d.field === field);
export const factText = (d: PoiFact) => t(d.value_vi, d.value_en);

/** Dòng giờ mở cửa; POI đang trùng tu hiện trạng thái đóng cửa thay cho giờ. */
export function hoursOf(p: Poi) {
  if (isClosedForRestoration(p.tags)) return t("Tạm đóng cửa để trùng tu (dự kiến hoàn thành 2029)", "Closed for restoration (expected to finish in 2029)");
  const address = fact(p, "address");
  if (p.category === "lodging" && !p.opening_hours) return address ? factText(address) : ""; // chỗ ở không có giờ mở cửa: hiện địa chỉ
  if (!p.opening_hours && fact(p, "notice")) return t("Chưa công bố giờ mở cửa", "Opening hours not announced"); // lưu ý nói rõ hơn giờ mặc định
  return hoursText(p.opening_hours);
}

export function priceText(p: Poi) {
  if (p.ticket_price_vnd === 0) return t("Miễn phí vào cửa", "Free entry");
  if (p.ticket_price_vnd != null) return t(`Vé ${vnd(p.ticket_price_vnd)} mỗi người`, `Ticket ${vnd(p.ticket_price_vnd)} per person`);
  const ref = fact(p, "price_note");
  if (ref) return t(`Tham khảo: ${ref.value_vi}`, `Guide price: ${ref.value_en}`);
  if (p.category === "food") return t("Xem giá trực tiếp tại quán", "See prices at the restaurant");
  if (p.category === "lodging") return t("Xem giá phòng tại trang của chỗ ở hoặc trang đặt phòng", "Check room rates with the property or a booking site");
  return t("Giá vé chưa xác minh", "Ticket price not verified");
}

/** Ghi chú ảnh minh hoạ theo loại điểm: quán ăn dùng ảnh món quán bán; điểm khác dùng ảnh chụp ở Huế
 * nhưng không tại chính điểm đó. */
export const illustrativeNote = (p: Poi) => (p.category === "food"
  ? t("Ảnh minh hoạ món ăn, thức uống; không chụp tại quán này", "Illustrative food or drink photo, not taken at this restaurant")
  : t("Ảnh minh hoạ chụp ở Huế, không chụp tại địa điểm này", "Illustrative photo taken in Hue, not at this place"));

export function Photo({ poi, eager = false }: { poi: Poi; eager?: boolean }) {
  const [broken, setBroken] = useState<string | null>(null); // file ảnh không tải được (vd chưa có trong web/public/poi)
  if (!poi.image || broken === poi.image.file) return <div className="no-photo">{t("Chưa có ảnh có giấy phép cho địa điểm này", "No licensed photo for this place yet")}</div>;
  const name = poiName(poi);
  const file = poi.image.file;
  return <img src={file} alt={poi.image.illustrative ? t(`Ảnh minh hoạ cho ${name}`, `Illustrative photo for ${name}`) : name} loading={eager ? "eager" : "lazy"} onError={() => setBroken(file)}
    onLoad={(e) => e.currentTarget.classList.toggle("small", e.currentTarget.naturalWidth < 400)} />;
}

/** Ghi công ảnh (bắt buộc với CC BY / CC BY-SA): tác giả, giấy phép, link nguồn; ảnh minh hoạ ghi rõ. */
export function PhotoCredit({ poi }: { poi: Poi }) {
  if (!poi.image) return null;
  if (poi.image.license.startsWith("Unlicensed")) return (
    <p className="muted tiny credit">
      {t("Ảnh sưu tầm trên mạng, chưa xin phép, dùng tạm cho đồ án môn học", "Photo found online, permission not yet obtained, used temporarily for a course project")}{poi.image.author.startsWith("©") ? ` (${poi.image.author})` : ""}
    </p>
  );
  return (
    <p className="muted tiny credit">
      {poi.image.illustrative && `${illustrativeNote(poi)}. `}
      {t("Ảnh", "Photo")}: <a href={poi.image.source_url} target="_blank" rel="noreferrer">{poi.image.author}</a>, {poi.image.license}, {poi.image.source_url.includes("wikimedia.org") ? "Wikimedia Commons" : new URL(poi.image.source_url).hostname}
    </p>
  );
}

export function PoiCard({ poi }: { poi: Poi }) {
  return (
    <a className="card" href={`#/poi/${poi.poi_id}`}>
      <div className="card-photo"><Photo poi={poi} /></div>
      <div className="card-body">
        <span className="card-kind">{category(poi.category)}</span>
        <h3>{poiName(poi)}</h3>
        <p className="muted small">{hoursOf(poi)}</p>
        <p className="card-price">{priceText(poi)}</p>
        {poi.image?.illustrative && <p className="muted tiny">{illustrativeNote(poi)}</p>}
      </div>
    </a>
  );
}

export function Carousel({ title, sub, pois }: { title: string; sub?: string; pois: Poi[] }) {
  const track = useRef<HTMLDivElement>(null);
  const move = (dir: number) => track.current?.scrollBy({ left: dir * track.current.clientWidth * 0.85, behavior: "smooth" });
  if (!pois.length) return null;
  return (
    <section className="rail">
      <div className="rail-head">
        <div>
          <h2>{title}</h2>
          {sub && <p className="muted">{sub}</p>}
        </div>
        <div className="rail-arrows">
          <button aria-label={t(`Xem trước trong ${title}`, `Previous in ${title}`)} onClick={() => move(-1)}><Icon name="left" size={20} /></button>
          <button aria-label={t(`Xem tiếp trong ${title}`, `Next in ${title}`)} onClick={() => move(1)}><Icon name="right" size={20} /></button>
        </div>
      </div>
      <div className="rail-track" ref={track}>{pois.map((p) => <PoiCard key={p.poi_id} poi={p} />)}</div>
    </section>
  );
}

/** Dòng trạng thái đổi lần lượt khi agent đang nghĩ. aria-hidden: trình đọc màn hình chỉ nghe 1 câu cố định ở chỗ gọi. */
export function Ticker({ lines, every = 2200 }: { lines: string[]; every?: number }) {
  const [index, setIndex] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setIndex((n) => (n + 1) % lines.length), every);
    return () => clearInterval(timer);
  }, [lines.length, every]);
  return <span key={index} className="ticker" aria-hidden="true">{lines[index % lines.length]}</span>;
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

/** Hiện dần khi cuộn tới (IntersectionObserver, chỉ chạy 1 lần); trình duyệt thiếu API thì hiện luôn. */
export function Reveal({ children }: { children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const el = box.current;
    if (!el || !("IntersectionObserver" in window)) return setShown(true);
    const watcher = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setShown(true); watcher.disconnect(); }
    }, { rootMargin: "0px 0px -8% 0px" });
    watcher.observe(el);
    return () => watcher.disconnect();
  }, []);
  return <div ref={box} className={shown ? "reveal in" : "reveal"}>{children}</div>;
}

/** Khung chờ tải: dạng dòng (mặc định) hoặc dạng thẻ địa điểm khi truyền `cards`. */
export function Skeleton({ rows = 3, cards = 0 }: { rows?: number; cards?: number }) {
  if (cards) return (
    <div className="skeleton-cards" role="status" aria-label={t("Đang tải", "Loading")}>
      {Array.from({ length: cards }, (_, i) => <div key={i} className="skeleton-card"><span className="sk-photo" /><span /><span className="sk-short" /></div>)}
    </div>
  );
  return <div className="skeleton" role="status" aria-label={t("Đang tải", "Loading")}>{Array.from({ length: rows }, (_, i) => <span key={i} />)}</div>;
}
