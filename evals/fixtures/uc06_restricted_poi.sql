-- UC-06 bad_05: POI HƯ CẤU đặt tại tâm vùng hue-osm-military-1033694882 (landuse=military, OSM).
-- Chỉ nạp vào DB tạm của case eval, KHÔNG phải địa điểm thật.
INSERT OR REPLACE INTO pois (poi_id, destination_id, name_vi, name_en, category, lat, lon, opening_hours,
  ticket_price_vnd, tags, source_url, license, verified_at)
VALUES ('fx-poi-trong-vung-han-che', 'hue', 'Điểm ngắm cảnh hư cấu', 'Fictional viewpoint', 'attraction', 16.466902, 107.592326,
  NULL, NULL, '["fixture"]', 'fixture://evals/fixtures/uc06_restricted_poi.sql', 'hư cấu – chỉ dùng cho eval', '2026-11-28');
