import { t } from "./i18n";

/** Nhãn giá 0đ: "Miễn phí", hoặc "Đã gồm vé Đại Nội" nếu POI không bán vé riêng (tag included_in:<poi_id>). */
const INCLUDED_NAME: Record<string, [string, string]> = { "hue-dai-noi": ["Đại Nội", "Imperial City"] };
export function freeLabel(poiTags?: string | null) {
  let tags: unknown = [];
  try { tags = JSON.parse(poiTags ?? "[]"); } catch { tags = []; }
  const parent = Array.isArray(tags) ? tags.find((x) => typeof x === "string" && x.startsWith("included_in:")) : undefined;
  if (typeof parent === "string") {
    const [vi, en] = INCLUDED_NAME[parent.slice(12)] ?? ["điểm chính", "the main site"];
    return t(`Đã gồm vé ${vi}`, `Included in ${en} ticket`);
  }
  return t("Miễn phí", "Free");
}

/** Giá ước tính (tag price_est:<thấp>-<cao> = mỗi người; price_est_night:... = mỗi đêm). KHÔNG phải giá niêm yết. */
export function priceEstimate(tags?: unknown): [number, number, "person" | "night"] | null {
  if (!Array.isArray(tags)) return null;
  for (const x of tags) {
    const m = typeof x === "string" ? /^price_est(_night)?:(\d+)-(\d+)$/.exec(x) : null;
    if (m) return [Number(m[2]), Number(m[3]), m[1] ? "night" : "person"];
  }
  return null;
}

/** POI đang đóng để trùng tu (tag closed_restoration). */
export const isClosedForRestoration = (tags?: unknown) => Array.isArray(tags) && tags.includes("closed_restoration");
