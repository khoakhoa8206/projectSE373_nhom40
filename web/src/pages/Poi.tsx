import { useEffect, useState } from "react";
import { api, type ApiError, type PoiDetail } from "../api";
import type { Shell } from "../App";
import MapView from "../MapView";
import { getLang, poiName, t } from "../i18n";
import { category, Empty, fact, factText, hoursOf, Photo, PhotoCredit, priceText, Skeleton } from "../ui";

const NO_SLOTS: never[] = [];
const FACTS = () => [
  ["address", t("Địa chỉ", "Address")], ["stars", t("Hạng sao", "Star rating")], ["rooms", t("Số phòng", "Rooms")],
] as const;

export default function PoiPage({ id, shell }: { id: string; shell: Shell }) {
  const [poi, setPoi] = useState<PoiDetail | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<PoiDetail>(`/ui/pois/${id}`).then(setPoi, (e: ApiError) => setError(e.message));
  }, [id]);

  if (error) return <div className="wrap page"><Empty title={t("Không mở được địa điểm", "Could not open this place")}><p className="muted">{error}</p><a href="#/">{t("Về trang khám phá", "Back to Explore")}</a></Empty></div>;
  if (!poi) return <div className="wrap page"><Skeleton rows={5} /></div>;

  const lang = getLang();
  const about = poi.about.filter((a) => a.lang === lang).length ? poi.about.filter((a) => a.lang === lang) : poi.about;
  const near = poi.nearby.map((n) => ({ ...n, poi: shell.pois.find((p) => p.poi_id === n.poi_id) })).filter((n) => n.poi);
  const name = poiName(poi);
  const other = lang === "en" ? poi.name_vi : poi.name_en;
  const intro = fact(poi, "intro"), notice = fact(poi, "notice"), price = fact(poi, "price_note"), site = fact(poi, "website");
  const facts = FACTS().flatMap(([field, label]) => { const d = fact(poi, field); return d ? [{ label, d }] : []; });
  const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([poi.name_vi, fact(poi, "address")?.value_vi.split(" (")[0], "Huế"].filter(Boolean).join(", "))}`;
  const planText = t(`Tôi muốn đi Huế và ghé ${name}, `, `I want to visit Hue and stop by ${name}, `);

  return (
    <article className="wrap page poi">
      <p className="crumbs"><a href="#/">{t("Khám phá", "Explore")}</a> / {category(poi.category)}</p>
      <h1>{name}</h1>
      {other && other !== name && <p className="muted">{other}</p>}
      <div className="poi-photo"><Photo poi={poi} eager /></div>
      <PhotoCredit poi={poi} />
      {poi.image?.illustrative && <p className="small"><a href={mapsUrl} target="_blank" rel="noreferrer">{t("Xem ảnh thật trên Google Maps", "See real photos on Google Maps")}</a></p>}
      <div className="poi-grid">
        <div>
          {(intro || about.length > 0) && <h2>{t("Giới thiệu", "About")}</h2>}
          {intro && (
            <section className="about">
              <p>{factText(intro)}</p>
              <p className="muted tiny"><a href={intro.source_url} target="_blank" rel="noreferrer">{intro.source_name}</a>, {t("xem ngày", "viewed")} {intro.retrieved_at}</p>
            </section>
          )}
          {about.slice(0, 3).map((a) => (
            <section key={a.doc_id + a.section} className="about">
              <h3>{a.section}</h3>
              <p>{a.text}</p>
              <p className="muted tiny"><a href={a.source_url} target="_blank" rel="noreferrer">[{a.doc_id} §{a.section}]</a> {a.license}</p>
            </section>
          ))}
          <h2>{t("Vị trí", "Location")}</h2>
          <MapView slots={NO_SLOTS} pois={[poi]} />
          {near.length > 0 && (
            <>
              <h2>{t("Gần đây", "Nearby")}</h2>
              <ul className="nearby">
                {near.map((n) => (
                  <li key={n.poi_id}>
                    <a href={`#/poi/${n.poi_id}`}>{poiName(n)}</a>
                    <span className="muted small">{n.minutes} {t("phút lái xe", "min by car")}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
        <aside className="facts">
          <p className="facts-price">{priceText(poi)} {price && <a className="muted tiny" href={price.source_url} target="_blank" rel="noreferrer">{price.source_name}</a>}</p>
          {hoursOf(poi) && <p>{hoursOf(poi)}</p>}
          {poi.category === "lodging" && <p className="muted small">{t("Web này không có chức năng đặt phòng.", "This site does not take room bookings.")}</p>}
          {notice && <p className="small"><b>{t("Lưu ý", "Note")}:</b> {factText(notice)} (<a href={notice.source_url} target="_blank" rel="noreferrer">{notice.source_name}</a>)</p>}
          {facts.length > 0 && (
            <dl className="poi-facts">
              {facts.map(({ label, d }) => (
                <div key={d.field}>
                  <dt>{label}</dt>
                  <dd>{factText(d)} <a className="muted tiny" href={d.source_url} target="_blank" rel="noreferrer">{d.source_name}</a></dd>
                </div>
              ))}
            </dl>
          )}
          {site && <p className="small"><a href={site.value_vi} target="_blank" rel="noreferrer">{t("Trang chính thức", "Official website")}</a></p>}
          <p className="muted tiny">
            {t("Nguồn", "Source")} <a href={poi.source_url} target="_blank" rel="noreferrer">{poi.license}</a>, {t("xác minh", "verified")} {poi.verified_at}
          </p>
          <a className="button primary" href={`#/plan?text=${encodeURIComponent(planText)}`}>{t("Thêm vào chuyến đi", "Add to a trip")}</a>
          <a className="button" href={`#/narrate?poi=${poi.poi_id}`}>{t("Nghe thuyết minh", "Listen to narration")}</a>
        </aside>
      </div>
    </article>
  );
}
