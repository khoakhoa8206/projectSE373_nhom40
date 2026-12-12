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

/** POI đang đóng để trùng tu (tag closed_restoration). */
export const isClosedForRestoration = (tags?: unknown) => Array.isArray(tags) && tags.includes("closed_restoration");
