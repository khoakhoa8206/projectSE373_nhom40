# Dữ liệu Huế · P2

Đối chiếu nguồn: 25/10/2026. **Không phải dữ liệu khảo sát thực địa, không phải chứng nhận giá/giờ hiện tại.**

## Nội dung và nguồn
| File | Nội dung | Quyền sử dụng / nguồn |
|---|---|---|
| `destinations/hue/poi.csv` | 88 POI: 42 attraction, 26 food, 20 lodging; 17 cột theo POI | 4 bản ghi Wikivoyage, 84 OSM; license theo từng dòng |
| `destinations/hue/restricted_zones.geojson` | 5 polygon gốc OSM `landuse=military` | © OpenStreetMap contributors, ODbL-1.0 |
| `destinations/hue/osm_snapshot.json` | Trích xuất yếu tố nguồn dùng để tái tạo | © OpenStreetMap contributors, ODbL-1.0 |
| `destinations/hue/travel_matrix.csv` | 7744 cặp có hướng, **drive**; gồm 88 cặp cùng điểm | OSRM, routing trên OSM; dữ liệu dẫn xuất ODbL |
| `destinations/hue/routing_provenance.json` | Endpoint, thời điểm, profile, snap points, số cặp thiếu | Cùng nguồn ma trận |
| `sources_licenses.csv` | 279 dòng: nguồn của từng POI/vùng và từng trường nhập tay (`<poi_id>#<trường>`) | Không thay thế điều khoản giấy phép gốc |

### Attribution và license
- **© OpenStreetMap contributors**, https://www.openstreetmap.org/copyright ; dữ liệu OSM/trích xuất/vùng
  và dữ liệu routing dẫn xuất được cung cấp theo **Open Database License 1.0**:
  https://opendatacommons.org/licenses/odbl/1-0/ . Giữ attribution và nghĩa vụ share-alike khi phân phối database dẫn xuất.
- **Wikivoyage contributors, “Hue”**, revision
  https://en.wikivoyage.org/w/index.php?title=Hue&oldid=5384053 ; **CC BY-SA 4.0**:
  https://creativecommons.org/licenses/by-sa/4.0/ . Các dòng Thiên Mụ/Đại Nội/Tự Đức/Khải Định được tuyển chọn,
  chuẩn hoá tên/ID và chuyển thành CSV; phần chuyển đổi các dòng này giữ CC BY-SA 4.0.
- Giữ các nhãn quyền riêng theo nguồn, không xem giấy phép code repo là giấy phép cho dữ liệu.
  Các nguồn không xác nhận/ủng hộ ứng dụng. Nếu phát hành database tổng hợp bên ngoài lớp học,
  cần kiểm tra cách phân phối/tách nguồn và nghĩa vụ của cả hai giấy phép; đây không phải tư vấn pháp lý.
- Không sao chép ảnh, review người dùng, số điện thoại/email/cá nhân từ dữ liệu trả về.

## Cách thu thập / chuyển đổi
- Overpass đã dùng: `https://overpass.kumi.systems/api/interpreter`, GET với query dạng dưới.
  Snapshot báo `timestamp_osm_base=2026-06-01T08:52:28Z`; ngày tải/đối chiếu là 25/10/2026.
  **Không đồng nhất ngày đối chiếu với ngày bản đồ cập nhật**. Đây là hạn chế freshness cần báo nhóm.
- Query tuyển chọn (không chạy trong runtime):
```text
[out:json][timeout:60];(
nwr["tourism"~"attraction|museum|hotel|guest_house"]["name"](16.34,107.50,16.52,107.68);
nwr["amenity"="restaurant"]["name"](16.43,107.53,16.49,107.64);
way["landuse"="military"](16.2,107.3,16.7,107.9);
way["access"="no"](16.43,107.53,16.49,107.64);
);out center geom;
```
- Đợt 25/10: chọn 26 POI và 5 polygon theo danh sách ID ổn định trong `scripts/prepare_hue_data.py`.
  Way POI dùng **tâm bounding box**, node dùng toạ độ nguồn, Wikivoyage dùng listing point.
  Đây **không phải cổng vào được xác minh**; OSRM snap lên mạng đường, có thể cho tuyến tiếp cận chưa phù hợp thực địa.
  Lần cache hiện tại có 3 snap point lệch >100m, lớn nhất khoảng 334m: không dùng để dẫn đường tới đúng cổng.
- `name_vi` ưu tiên name:vi rồi name. OSM chỉ có tên Latin không dấu, thiếu name:en, hoặc name:vi bất nhất (Làng
  hương Thủy Xuân) thì dùng tên hiển thị trong `NAMES` của `prepare_hue_data.py`: nhóm chỉ thêm dấu/dịch tên, không
  thêm dữ kiện; tên gốc giữ trong `osm_snapshot.json`; tên thương hiệu (Madam Thu, Spice Viet) giữ nguyên.
  Mọi POI có `name_en` để giao diện chế độ US hiện tên tiếng Anh. Tags history/food/lodging là nhãn tuyển chọn;
  vegetarian chỉ gắn khi OSM có diet:vegetarian=only hoặc diet:vegan=only.
- Không suy ra is_outdoor/min_age/walking_level/avg_visit_minutes từ tên.
- W8-P2-2 bổ sung tag `riverside` cho Thiên Mụ từ mô tả Vietnam Tourism, nguồn theo trường trong
  `sources_licenses.csv`. Tháng mùa lũ chính vụ và phạm vi policy: xem `manifest.md`.
  `prepare_hue_data.py` không giữ phần bổ sung thủ công này.
- Giá: 39/42 điểm tham quan có giá hoặc miễn phí, mỗi giá trị có dòng nguồn riêng trong `sources_licenses.csv`
  (`<poi_id>#ticket_price_vnd`). Ba điểm còn lại, mọi quán ăn và chỗ ở để **NULL** vì chưa có nguồn trích dẫn được.
  Đợt 27 điểm W12-P2-3: xem `docs/internal/P2_W12_HANDOFF.md`. Chạy lại `prepare_hue_data.py` sẽ xoá các giá trị bổ sung tay: chạy tiếp `python -m scripts.apply_verified_data_2811`
  để nhập lại (đợt 28/11, 30/11 và 12/12/2026; bảng nguồn ở `report/ch_data.md`).
  Chỉ giữ opening_hours thật có trong nguồn; một số cú pháp chưa hỗ trợ sẽ trả unverified.
  Điện Thái Hoà là điểm con Đại Nội: không coi là vé độc lập hoặc đếm như một lần ghé riêng khi xếp lịch.

### Đợt W12-P4-3 (10/12/2026): +22 quán ăn, +15 chỗ ở
- Nguồn: Overpass `https://z.overpass-api.de/api/interpreter` (máy chủ chính và kumi.systems từ chối/quá tải hôm đó),
  `timestamp_osm_base=2026-12-10T16:02:33Z`, verified_at `2026-12-10`. Danh sách node ở `OSM_POIS_W12` của
  `prepare_hue_data.py` (chạy lại vẫn ra đúng ngày xác minh này). Query:
```text
[out:json][timeout:120];(
nwr["amenity"~"^(restaurant|cafe|fast_food|food_court)$"]["name"](16.38,107.52,16.52,107.66);
nwr["tourism"~"^(hotel|hostel|guest_house|motel|apartment|chalet)$"]["name"](16.36,107.50,16.52,107.66);
nwr["shop"~"^(confectionery|deli|tea|pastry|food|seafood)$"]["name"](16.43,107.55,16.49,107.62);
nwr["place"~"islet|island"]["name"](16.45,107.57,16.49,107.61);
);out center tags;
```
- Chọn theo tên món trong `name`/`cuisine` OSM: 4 bún bò Huế, 3 chè, 2 bánh bèo/nậm/lọc, 2 bánh canh, 2 nem lụi,
  2 cơm hến, 3 cà phê/trà, 2 món Huế (Ancient Hue, Bếp Thị), 2 chay (`diet:vegetarian=only`). Chỗ ở: 4 khách sạn
  trung tâm, 4 hostel/guesthouse quanh Phạm Ngũ Lão, 3 homestay phía tây/đường Lê Ngô Cát, 2 resort, 2 gần ga Huế
  (OSM node 7619993810). Không điểm nào nằm trong 5 vùng hạn chế.
- **Không có trên OSM nên bỏ** (quy tắc: không thấy nguồn thì không thêm): Bún bò Mụ Rớt, Bún bò O Cương Chú Điệp,
  Chè Hẻm, Cơm âm phủ, cửa hàng mè xửng/tôm chua/trà cung đình. Cồn Hến (OSM way 52656963) chỉ có Cơm hến Hoa Đông
  (đã có) và một quán chay, nên 2 quán cơm hến mới ở bên Vỹ Dạ, không gắn `riverside`.
- Tên: giữ tên OSM; chỉ thêm dấu khi chắc chắn (vd `Com Hen 05 Han Mac Tu` có `addr:street=Hàn Mặc Tử`), còn lại giữ
  không dấu (Tran Ly, Thai Binh 2, Nem lụi Ba Ty) thay vì đoán thanh điệu. `name_en` là dịch mô tả, không phải dữ kiện.
- Giá món, giá phòng: **để trống** (chưa có nguồn đáng tin; chưa tạo `lodging_prices.csv`, chưa đổi schema).
  Giờ mở cửa chỉ chép từ `opening_hours` OSM (10/37 điểm); `Mo-Su 16:00+` (Chè Thanh) là cú pháp chưa hỗ trợ nên
  app trả "chưa xác minh".
- Tag `culture` của `hue-ancient-hue-royal-cuisine`: nguồn theo trường `#tags` (trang chính thức, mục Phú Mộng
  Private & Royal Dining). Như tag riverside, `prepare_hue_data.py` không giữ phần nhập tay này.

### Đợt gộp 12/12/2026
- Gộp 27 điểm tham quan của W12-P2-3 với 37 quán ăn, chỗ ở của W12-P4-3: 94 POI, ma trận OSRM dựng lại (8836 cặp, 0 cặp thiếu).
- 12/12/2026 gỡ Di Nhiên Trà Thất (đã chuyển đi) và Quán Chay Thanh Liễu (OSM gỡ 22/11/2026): còn 92 POI, 8464 cặp (bỏ dòng của 2 quán, không gọi lại OSRM).
- 13/12/2026 gỡ Dì Gái Bún Bò Huế, Hương Cơm Hến, My Chay, Loving Hut (nhóm báo đã nghỉ, không xác minh được địa chỉ): còn 88 POI, 7744 cặp (bỏ dòng của 4 quán, không gọi lại OSRM).
- **Bỏ mọi giá trị xem từ Google Maps và Foody** (giờ, giá, tag `price_est:*`): điều khoản của hai nguồn không cho trích dữ liệu,
  và giá chỉ là ước lượng. `tests/test_data_sources.py` chặn hai nguồn này quay lại.
- Thêm 5 giá trị có nguồn đã mở lại ngày 12/12: Quốc Tử Giám `off` (đang trùng tu, Báo Văn hóa) nên agent không xếp vào lịch;
  cầu ngói Thanh Toàn miễn phí; giờ của Lạc Thiện, Quán Hạnh, Quán Chay Thanh Liễu.

## Vùng hạn chế
5 way nguồn: `1033694882`, `1172668060`, `1332926251`, `1346325479`, `1493416350`.
Giữ nguyên toạ độ polygon, không vẽ vòng tròn/tăng bán kính để đủ số lượng.
`zone_type=military` là cách ứng dụng loại vùng landuse=military khỏi gợi ý du lịch, **không phải quyết định cấm
chính thức**, không khẳng định có cảnh báo đang có hiệu lực. active_from/active_to=NULL vì nguồn không có ngày;
policy thận trọng coi vùng này cần tránh khi không có giới hạn thời gian. Không đầy đủ mọi vùng nguy hiểm ở Huế.
Validator chỉ xét **điểm POI nằm trong vùng**, không xét giao cắt toàn bộ tuyến đường vì ma trận không lưu route geometry.

## Nạp và kiểm tra (PowerShell, trong repo)
```powershell
.\.venv\Scripts\python.exe -X utf8 -m scripts.check_destination
# Chọn DB mới, KHÔNG dùng init trên DB chuyến đi cần giữ.
$env:DB_PATH = Join-Path $env:TEMP ("hue-p2-" + [guid]::NewGuid().ToString("N") + ".db")
.\.venv\Scripts\python.exe -X utf8 -m agent.db.init
.\.venv\Scripts\python.exe -X utf8 scripts/load_destination.py hue --complete
```
Loader dùng repo/DB_PATH, kiểm toàn bộ file trước khi ghi, 1 transaction, upsert, không xoá POI cũ/trips.
Nếu từng dùng ID underscore cũ, nạp vào DB mới hoặc thống nhất migration với lead (upsert không tự xoá mã cũ).

## Tái tạo (chỉ khi cần, có thể ghi đè file data)
```powershell
.\.venv\Scripts\python.exe -X utf8 -m scripts.prepare_hue_data --osm-input data/destinations/hue/osm_snapshot.json
# Lệnh dưới gọi mạng OSRM công khai: timeout 10s, tối đa 2 retry, không cần key.
.\.venv\Scripts\python.exe -X utf8 -m scripts.build_travel_matrix
```
Không tự chạy lại API routing trong mỗi request/demo; cache CSV/DB hoạt động offline.
Ma trận ceil(seconds/60), ceil(metres), profile driving; không traffic realtime, không walking/bike,
không mặc định đối xứng. OSRM trả null → không tạo dòng, ghi missing_pairs; không thay bằng thời gian ước đoán.
