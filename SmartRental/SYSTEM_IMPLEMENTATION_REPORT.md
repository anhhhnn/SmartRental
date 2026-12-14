# 3.2. TRIỂN KHAI HỆ THỐNG SMARTRENTAL

## 1. Phạm vi, phương pháp và quy ước trạng thái

Tài liệu được lập ngày **14/12/2026** bằng cách đọc toàn bộ mã nguồn liên quan trong dự án `SmartRental`, truy vết luồng gọi giữa ASP.NET Core và Python, kiểm tra manifest/thư viện cài đặt, và gọi thử FastAPI trong bộ nhớ bằng `TestClient`. Không sửa mã nguồn, không chạy migration và không thay đổi cơ sở dữ liệu. Giá trị connection string không được đưa vào tài liệu.

Quy ước đánh giá:

- **Đã triển khai**: có mã thực thi và được nối vào luồng ứng dụng hiện tại.
- **Chưa đầy đủ**: có triển khai nhưng còn giới hạn được xác nhận trực tiếp từ mã.
- **Chưa triển khai/không sử dụng**: không có trong luồng chạy hiện tại, dù có thể có file thử nghiệm hoặc mô hình nghiên cứu.

## 2. Môi trường phát triển và cấu trúc dự án

### 2.1. Công nghệ và phiên bản

| Thành phần | Phiên bản/cấu hình được xác nhận | Trạng thái và minh chứng |
|---|---|---|
| Nền tảng web | ASP.NET Core MVC, target `net9.0` | **Đã triển khai** trong `SmartRental.csproj`; dùng MVC Controllers + Razor Views + Razor Pages cho Identity. |
| .NET/ASP.NET Core runtime | ASP.NET Core runtime 9.0.20 có trên máy kiểm tra | Project target .NET 9. Máy còn có SDK 9.0.318 và 10.0.405; không có `global.json`, nên SDK được chọn có thể khác nhưng vẫn build target `net9.0`. |
| EF Core | 9.0.20 | `Microsoft.EntityFrameworkCore`, `Design`, `SqlServer`, `Tools` trong `SmartRental.csproj`. EF CLI quan sát trên máy: 9.0.21. |
| ASP.NET Core Identity | 9.0.20 | `Microsoft.AspNetCore.Identity.EntityFrameworkCore` và `Identity.UI` trong `SmartRental.csproj`. |
| Database | Microsoft SQL Server | `Program.cs` gọi `UseSqlServer`; schema quản lý bằng EF Core Migrations. |
| Python dự kiến bởi script | Python 3.13 | `run-dev.ps1` ưu tiên Python có thể import AI stack và gọi rõ `py -3.13`. Máy kiểm tra có Python 3.13.7 tương thích. |
| Python `.venv` hiện có | CPython 3.14.7 | `.venv/pyvenv.cfg`; môi trường này không phải interpreter tương thích mà `run-dev.ps1` đã chọn trong lần kiểm tra. Script tự bỏ qua candidate không import đủ dependency. |
| FastAPI stack khai báo | `fastapi`, `uvicorn`, `pydantic`, `httpx`, `joblib`, `scikit-learn==1.6.1` | `AI/api/requirements.txt`; chỉ scikit-learn được pin phiên bản. |
| FastAPI stack thực tế của Python 3.13 | FastAPI 0.161.1; Uvicorn 0.54.0; Pydantic 2.14.1; scikit-learn 1.6.1; joblib 1.6.0; httpx 0.28.1; NumPy 2.5.4; SciPy 1.18.1 | Phiên bản quan sát trên môi trường chạy tương thích tại thời điểm lập tài liệu; không phải toàn bộ đều được pin trong requirements. |
| Recommendation | scikit-learn TF-IDF/OneHot/StandardScaler + cosine similarity; SciPy sparse; NumPy | `AI/recommendation/content_based.py`, `AI/recommendation/recommendation_service.py`. Runtime API hiện dùng content-based tối ưu. |
| AI Search | scikit-learn model lưu bằng joblib kết hợp rule/regex tiếng Việt | `AI/api/main.py`, `AI/search_nlp.py`, các file `.pkl` trong `AI/models`. |
| UI | Razor, Bootstrap 5.3.3, Bootstrap Icons 1.11.3, jQuery 3.7.1, jQuery Validation 1.21.0 | `Views/Shared/_Layout.cshtml` và header các file trong `wwwroot/lib`. |
| Bản đồ | Leaflet 1.9.4 + OpenStreetMap tile | `Views/Phongtro/Details.cshtml`. Leaflet được tải từ CDN `unpkg`; tile lấy từ `tile.openstreetmap.org`. |

Lưu ý: `AI/api/requirements.txt` không pin FastAPI/Uvicorn/Pydantic/httpx/joblib. Vì vậy cài lại ở thời điểm khác có thể nhận phiên bản khác với môi trường đã kiểm tra.

### 2.2. Cây thư mục chính

```text
SmartRental/
├── Areas/Identity/Pages/Account/     # Razor Pages đăng nhập, đăng ký
├── Controllers/                      # MVC controller và nghiệp vụ HTTP
├── Data/                             # DbContext, seed, dữ liệu/kỹ thuật tọa độ
├── Migrations/                       # EF Core migrations và ModelSnapshot
├── Models/                           # Entity EF Core và ApplicationUser
├── Security/                         # Hằng vai trò ứng dụng
├── Services/                         # Client AI, recommendation, khoảng cách địa lý
├── ViewModels/                       # Model trình bày/DTO JSON
├── Views/                            # Razor Views theo controller và partial dùng chung
├── wwwroot/
│   ├── css/                          # CSS ứng dụng
│   ├── js/                           # JavaScript ứng dụng
│   ├── lib/                          # Bootstrap, jQuery, validation cục bộ
│   └── uploads/                      # Ảnh phòng tải lên
├── AI/
│   ├── api/                          # FastAPI entry point, requirements, API tests
│   ├── DATA/                         # CSV phòng và tương tác xuất cho AI
│   ├── models/                       # Model tìm kiếm, metadata, collaborative model
│   ├── recommendation/               # Content-based, collaborative, runtime service
│   └── evaluation/                   # Đánh giá, tuning, demo và báo cáo mô hình
├── Properties/launchSettings.json   # Profile localhost của ASP.NET Core
├── Program.cs                        # DI, middleware, routing, seeding
├── appsettings*.json                 # Logging, SQL và AI BaseUrl theo môi trường
├── run-dev.ps1 / run-dev.bat         # Khởi động đồng thời FastAPI và ASP.NET Core
└── SmartRental.csproj / .sln         # Project và solution .NET
```

Các thư mục `.vs`, `bin`, `obj` là artefact IDE/build; `.venv` là virtual environment cục bộ, không phải mã nghiệp vụ.

### 2.3. Kiến trúc triển khai ở mức thành phần

```text
Trình duyệt
   │ HTTP/HTTPS, Razor form
   ▼
ASP.NET Core MVC (localhost:5038 / 7205)
   ├── EF Core ──► SQL Server / SmartRentalDB
   ├── file ảnh ─► wwwroot/uploads
   └── HttpClient, timeout 5 giây
          ▼
      FastAPI (127.0.0.1:8000)
          ├── AI Search models/rules
          ├── Content-based recommendation in-memory
          └── CSV + model artefacts trong AI/
```

Minh chứng chính: `Program.cs` (`AddDbContext`, `AddHttpClient`, middleware), `Services/AiSearchService.cs`, `Services/RecommendationService.cs`, `AI/api/main.py`.

## 3. Tích hợp dịch vụ AI

### 3.1. Cách ASP.NET Core giao tiếp với FastAPI

**Đã triển khai.** Hai typed `HttpClient` được đăng ký trong `Program.cs`:

- `AiSearchService`: phân tích câu tìm kiếm tự nhiên.
- `RecommendationService`: đồng bộ catalog/tương tác và lấy gợi ý.

Cả hai dùng `AiService:BaseUrl`; nếu thiếu thì fallback cấu hình về `http://127.0.0.1:8000`. Timeout chung là **5 giây**. Giao tiếp là HTTP JSON server-to-server, không phải gọi Python trực tiếp trong process .NET.

Luồng AI Search:

1. Người dùng gửi `aiQuery` đến `PhongtroController.Index(...)`.
2. `AiSearchService.ParseAsync` POST JSON đến `parse-search`.
3. FastAPI `parse_search_api` gọi `parse_search` để tách giá, số người, khu vực, tiện nghi, địa danh và bán kính.
4. MVC áp các tiêu chí vào LINQ/EF Core. Riêng khoảng cách được tính bằng Haversine trong bộ nhớ.

Luồng Recommendation:

1. `PhongtroController.LoadRecommendationsAsync` chỉ chạy cho người dùng đã đăng nhập và khi trang không có bộ lọc/tìm kiếm đang hoạt động.
2. `RecommendationService.SyncLatestAsync` đồng bộ catalog nếu dirty và đồng bộ tương tác của user nếu dirty.
3. `RecommendationService.GetRecommendationsAsync` GET danh sách gợi ý.
4. MVC tải các `Phongtros` tương ứng từ SQL Server, giữ thứ tự `rank`, rồi `Views/Phongtro/Index.cshtml` hiển thị lý do gợi ý.

### 3.2. Endpoint FastAPI

| Endpoint | HTTP | Đầu vào | Đầu ra/chức năng | Nơi triển khai |
|---|---|---|---|---|
| `/` | GET | Không | Thông báo API hoạt động | `AI/api/main.py`, `home` |
| `/health` | GET | Không | Trạng thái search/recommendation, số phòng/profile | `AI/api/main.py`, `health` |
| `/parse-search` | POST | Body `{"text": string}` | Tiêu chí tìm kiếm có cấu trúc | `AI/api/main.py`, `SearchRequest`, `parse_search_api` |
| `/sync/catalog` | POST | Body `{ "rooms": [...] }` | Cập nhật catalog recommendation trong bộ nhớ | `AI/api/main.py`, `sync_catalog`; .NET gọi tại `RecommendationService.SyncLatestAsync` |
| `/sync/user` | POST | Body `userId`, danh sách `interactions` | Thay tương tác/profile một user trong bộ nhớ | `AI/api/main.py`, `sync_user`; .NET gọi tại `RecommendationService.SyncUserAsync` |
| `/recommend/{user_id}` | GET | Path `user_id`; query `top_n` (1–50, mặc định 10), `exclude_seen` (mặc định true) | Recommendation response | `AI/api/main.py`, `recommend` |

Schema đồng bộ catalog:

```json
{
  "rooms": [
    {
      "roomId": 101,
      "area": "Tân Thịnh",
      "price": 1800000,
      "size": 25,
      "capacity": 2,
      "amenities": ["Wifi", "Điều hòa"],
      "isVisible": true
    }
  ]
}
```

Schema đồng bộ user:

```json
{
  "userId": "<identity-user-id>",
  "interactions": [
    {
      "roomId": 101,
      "views": 3,
      "favorite": true,
      "booking": false,
      "rating": 4
    }
  ]
}
```

Hai ví dụ sync trên phản ánh đúng DTO `RecommendationRoomSync`, `RecommendationUserSync` và Pydantic model; chúng không phải payload đã POST trong lần kiểm tra này để tránh thay đổi trạng thái in-memory của dịch vụ đang chạy.

### 3.3. Request/response thực tế của AI Search

Ví dụ sau được gọi trực tiếp qua FastAPI `TestClient` từ code hiện tại và trả HTTP 200:

```http
POST /parse-search
Content-Type: application/json
```

```json
{
  "text": "Tìm phòng dưới 2 triệu gần Đại học Nông Lâm trong 3 km, cho 2 người, có wifi"
}
```

Response thực tế:

```json
{
  "minPrice": null,
  "maxPrice": 2000000,
  "soNguoi": 2,
  "khuVuc": null,
  "tienNghi": ["wifi"],
  "excludedAmenities": [],
  "amenityMatchMode": "all",
  "nearPlace": "Đại học Nông Lâm",
  "maxDistanceKm": 3.0
}
```

Minh chứng DTO phía .NET: `ViewModels/AiSearchModels.cs` (`AiSearchRequest`, `AiSearchResult`). Logic phía Python: `AI/api/main.py` (`extract_price_bounds`, `extract_people`, `extract_landmark`, `extract_distance_km`, `predict_area`, `predict_amenities`, `parse_search`) và `AI/search_nlp.py`.

### 3.4. Request/response thực tế của Recommendation

Ví dụ dùng user tổng hợp `report-demo-user` không có trong dữ liệu, nhằm kiểm tra cold-start mà không tiết lộ ID người dùng thực. Request trả HTTP 200:

```http
GET /recommend/report-demo-user?top_n=3&exclude_seen=true
```

Response thực tế tại thời điểm kiểm tra:

```json
{
  "userId": "report-demo-user",
  "userKnown": false,
  "coldStart": true,
  "model": "popular_fallback",
  "recommendations": [
    {
      "phongtroId": 117,
      "score": 1.0,
      "rank": 1,
      "reasons": ["Phòng đang được nhiều người quan tâm"]
    },
    {
      "phongtroId": 162,
      "score": 0.997624703087886,
      "rank": 2,
      "reasons": ["Phòng đang được nhiều người quan tâm"]
    },
    {
      "phongtroId": 156,
      "score": 0.995249406175772,
      "rank": 3,
      "reasons": ["Phòng đang được nhiều người quan tâm"]
    }
  ],
  "profile": {
    "userKnown": false,
    "coldStart": true,
    "interactionCount": 0,
    "topAreas": [],
    "topAmenities": [],
    "averagePrice": null,
    "averageSize": null,
    "averageCapacity": null
  }
}
```

Các ID/ranking phụ thuộc artefact dữ liệu tại thời điểm chạy. `/health` cùng lần kiểm tra trả `status=ok`, `search=ready`, `recommendation=ready`, 450 phòng và 74 profile.

### 3.5. Thuật toán recommendation thực sự được nối vào API

- **Đã triển khai và đang dùng**: content-based tối ưu trong `AI/recommendation/content_based.py`; `AI/recommendation/recommendation_service.py` xây hồ sơ user, tính cosine similarity, xếp hạng phòng visible và tạo lý do theo khu vực/tiện nghi/giá/sức chứa.
- **Đã triển khai fallback trong Python**: `RecommendationService._fallback` xếp phòng visible theo tín hiệu độ phổ biến khi không có profile; response ghi `model = popular_fallback`.
- **Có mã nhưng chưa nối vào FastAPI runtime**: `AI/recommendation/collaborative.py` và `AI/models/collaborative_model.npz`. `AI/api/main.py` khởi tạo runtime `recommendation.recommendation_service.RecommendationService`, lớp này dùng `ContentBasedRecommender`, không gọi `CollaborativeRecommender`. Vì vậy không nên mô tả endpoint hiện tại là hybrid hoặc collaborative.

### 3.6. Timeout, lỗi và fallback

| Tình huống | Xử lý hiện tại | Đánh giá |
|---|---|---|
| AI Search timeout/request bị hủy | `AiSearchService.ParseAsync` bắt `TaskCanceledException`, log warning, trả `null` | **Đã triển khai** |
| AI Search mất kết nối | Bắt `HttpRequestException`, trả `null` | **Đã triển khai** |
| AI Search HTTP lỗi | Kiểm tra `IsSuccessStatusCode`, log mã lỗi, trả `null` | **Đã triển khai** |
| JSON AI Search sai/không hỗ trợ | Bắt `JsonException`, `NotSupportedException`, trả `null` | **Đã triển khai** |
| UI khi AI Search lỗi | `PhongtroController.Index` hiển thị cảnh báo; bộ lọc thường vẫn hoạt động | **Đã triển khai fallback chức năng** |
| Recommendation timeout/mất kết nối/JSON lỗi/HTTP lỗi | `RecommendationService.GetRecommendationsAsync` log và trả `null` | **Đã triển khai** |
| UI khi Recommendation lỗi | `LoadRecommendationsAsync` trả danh sách rỗng; trang chính vẫn hiển thị danh sách phòng bình thường, chỉ không có section gợi ý | **Đã triển khai graceful degradation**, không có fallback recommendation phía C# |
| User chưa có profile nhưng FastAPI hoạt động | Python trả `popular_fallback` | **Đã triển khai** |
| Recommendation model lỗi lúc FastAPI startup | `lifespan` bắt exception, search vẫn hoạt động; `/health` báo degraded; sync/recommend trả 503 | **Đã triển khai** |
| Đồng bộ catalog/user lỗi | `PostJsonAsync` trả false; `RecommendationChangeTracker` không đánh dấu synced nên lần sau có thể thử lại | **Đã triển khai retry gián tiếp**, không có hàng đợi/background retry |

Giới hạn đã xác minh:

- `RecommendationChangeTracker` là singleton in-memory. Trạng thái dirty/synced mất khi ASP.NET Core restart.
- FastAPI sync catalog/user cũng chỉ cập nhật runtime in-memory; restart FastAPI sẽ nạp lại CSV/artefact ban đầu.
- `PhongtroController.AddYeuThich` hiện không gọi `MarkUserDirty`, trong khi remove favorite, xem phòng, đánh giá và lịch xem có đánh dấu. Vì vậy một favorite mới có thể chưa được đồng bộ ngay nếu user đã từng được đánh dấu synced. Đây là phần **chưa đầy đủ**.
- FastAPI endpoint không có API key/authentication. Script bind vào `127.0.0.1`, nên phạm vi localhost giảm tiếp xúc; nếu đưa FastAPI ra mạng thì bảo vệ endpoint **chưa được triển khai**.

## 4. Triển khai chức năng nhắn tin

### 4.1. Công nghệ thực tế

**Không dùng SignalR, WebSocket, AJAX hay AJAX polling.** Chức năng nhắn tin hiện dùng:

- Razor View render từ server.
- Form HTTP POST đồng bộ đến `MessagesController.Send`.
- EF Core lưu tin nhắn vào SQL Server.
- Sau khi lưu, controller redirect về `Messages/Index`; trình duyệt tải lại trang để thấy tin mới.

Không có `AddSignalR`, `MapHub`, Hub class, `HubConnection`, `fetch`, `XMLHttpRequest` hay `setInterval` cho chat trong source ứng dụng. JavaScript tại `Views/Messages/Index.cshtml` chỉ cuộn khung chat và lọc danh sách hội thoại ở client.

Đánh giá: **đã triển khai nhắn tin bất đồng bộ theo lượt tải trang**, nhưng **chưa triển khai realtime/polling**. Người nhận chỉ thấy tin mới khi mở hoặc tải lại trang.

### 4.2. Quy trình gửi, nhận và lưu trữ

1. **Bắt đầu hội thoại** – `MessagesController.Start(int phongtroId)`:
   - yêu cầu đăng nhập do `[Authorize]` ở controller;
   - kiểm tra phòng tồn tại, có chủ và người gửi không phải chính chủ;
   - tìm hội thoại theo cặp `NguoiThueId`–`ChuTroId`, nếu chưa có thì tạo `CuocTroChuyen`;
   - thêm tin hệ thống loại `PhongTro`, cập nhật `LanCapNhatCuoi`, lưu DB và redirect.
2. **Gửi tin** – `MessagesController.Send(int conversationId, string noiDung)`:
   - kiểm tra user là người thuê hoặc chủ trọ của hội thoại;
   - từ chối nội dung rỗng hoặc dài hơn 2.000 ký tự;
   - thêm `TinNhan`, cập nhật `CuocTroChuyen.LanCapNhatCuoi`;
   - tạo `ThongBao` cho người còn lại;
   - `SaveChangesAsync`, sau đó redirect về hội thoại.
3. **Nhận/đọc tin** – `MessagesController.Index(int? id)`:
   - chỉ tải hội thoại mà user hiện tại là `NguoiThueId` hoặc `ChuTroId`;
   - nếu URL chỉ tới hội thoại ngoài danh sách của user thì trả `Forbid`;
   - đánh dấu các tin của người khác là `DaDoc = true` khi mở hội thoại;
   - tải tin theo `NgayGui` tăng dần và render toàn bộ bằng Razor.
4. **Tin lịch xem phòng** – `LichXemPhongController.Create`, `Respond`, `Cancel`:
   - tạo các `TinNhan` có `LoaiTinNhan = Lich:<bookingId>:<event>`;
   - view ghép chúng với `LichXemPhong` để hiển thị thẻ lịch hẹn và trạng thái.
5. **Badge chưa đọc** – `Views/Shared/_LoginPartial.cshtml` đếm `TinNhans` chưa đọc mỗi lần layout được render.

### 4.3. Thành phần liên quan

| Loại | File/hàm/lớp |
|---|---|
| Controller chính | `Controllers/MessagesController.cs`: `Index`, `Start`, `Send` |
| Controller tích hợp lịch | `Controllers/LichXemPhongController.cs`: `Create`, `Respond`, `Cancel`, `GetConversationAsync`, `BookingMessageType` |
| Models | `Models/CuocTroChuyen.cs`, `Models/TinNhan.cs`, `Models/ThongBao.cs`, `Models/LichXemPhong.cs` |
| DbContext mapping | `Data/ApplicationDbContext.cs`: cấu hình unique cặp người tham gia; FK và delete behavior |
| ViewModel | `ViewModels/Messages/MessagesIndexViewModel.cs` |
| View | `Views/Messages/Index.cshtml` |
| Điểm bắt đầu từ phòng | `Views/Phongtro/Details.cshtml`, form POST đến `Messages.Start` |
| Badge điều hướng | `Views/Shared/_LoginPartial.cshtml` |
| Service realtime | **Không có** |

## 5. Tích hợp bản đồ số

### 5.1. Leaflet và OpenStreetMap

**Đã triển khai trên trang chi tiết phòng.** Khi phòng có cả latitude và longitude:

- `Views/Phongtro/Details.cshtml` tải Leaflet 1.9.4 CSS/JS từ `unpkg.com`, có `integrity` và `crossorigin`.
- Tạo bản đồ bằng `L.map`.
- Nạp tile OpenStreetMap qua `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png` và hiển thị attribution OSM.
- Tạo marker phòng, vòng tròn bán kính 250 m và marker các địa điểm gần.
- Dữ liệu popup được đưa vào DOM bằng `textContent`, không ghép nội dung database thành HTML trong hàm `popupContent`.
- Nếu phòng không có đủ tọa độ thì không tải/khởi tạo bản đồ.

### 5.2. Lưu trữ tọa độ

- `Models/Phongtro.cs`: `double? Latitude`, `double? Longitude`; cho phép NULL.
- `Models/DiaDiem.cs`: tọa độ bắt buộc cho địa điểm/mốc.
- Migration `20261023094804_AddRoomCoordinatesAndLandmarks.cs` tạo các cột và bảng `DiaDiems`.
- `Data/DiaDiemSeed.cs` seed các trường đại học trong Development.
- `Data/GeoCoordinateGenerator.cs` và `Data/RoomCoordinateSeeder.cs` sinh tọa độ demo xác định theo khu vực/ID. Comment trong code nói rõ đây là điểm đại diện/demo, không phải GPS chính xác của phòng.

### 5.3. Hiển thị địa điểm gần

`PhongtroController.Details`:

- tải địa điểm active và kiểm tra miền latitude/longitude hợp lệ;
- gọi `GeoDistanceService.CalculateDistanceKm`;
- lấy tối đa 5 địa điểm trong bán kính 5 km, sắp theo khoảng cách;
- trả qua `PhongtroDetailsViewModel.NearbyLandmarks` để view tạo marker.

### 5.4. Tìm kiếm theo khoảng cách

**Đã triển khai trong AI Search, nhưng chưa dùng SQL Server spatial.**

- FastAPI nhận dạng `nearPlace` và `maxDistanceKm`.
- `PhongtroController.Index` đối chiếu tên/alias trong `DiaDiems`.
- Các bộ lọc SQL thông thường được áp trước.
- Phòng có tọa độ được materialize, sau đó tính Haversine trong bộ nhớ bằng `Services/GeoDistanceService.cs`.
- Nếu có bán kính, lọc `DistanceKm <= MaxDistanceKm`; kết quả mặc định được ưu tiên theo khoảng cách.

Giới hạn được comment ngay trong `PhongtroController.Index`: SQL Server spatial types chưa cấu hình; cách tính in-memory phù hợp dataset prototype nhưng **chưa tối ưu cho dữ liệu lớn**. Ngoài ra, form tạo/sửa phòng không nhận GPS thật; dữ liệu hiện được seed/sinh demo nên độ chính xác vị trí thực tế **chưa đầy đủ**.

## 6. Bảo mật hệ thống

### 6.1. Băm mật khẩu

**Đã triển khai thông qua ASP.NET Core Identity.**

- Đăng ký gọi `UserManager<ApplicationUser>.CreateAsync(user, password)` tại `Areas/Identity/Pages/Account/Register.cshtml.cs`, không tự lưu mật khẩu thuần.
- Đăng nhập gọi `SignInManager.PasswordSignInAsync` tại `Login.cshtml.cs`.
- Đổi mật khẩu gọi API của `UserManager` trong `AccountController`/`ProfileController`.
- Identity sử dụng `IPasswordHasher<TUser>` mặc định, cơ chế PBKDF2 với salt và định dạng hash có version. Dự án không ghi đè `PasswordHasherOptions`, nên tham số chi tiết theo mặc định của ASP.NET Core Identity 9, không được hard-code trong source SmartRental.

Không thấy mã log hoặc lưu mật khẩu thuần. `AspNetUsers` lưu `PasswordHash` theo schema Identity.

### 6.2. Xác thực và phân quyền

**Đã triển khai.**

- `Program.cs`: `AddDefaultIdentity<ApplicationUser>().AddRoles<IdentityRole>()`, `UseAuthentication`, `UseAuthorization`.
- `Security/AppRoles.cs`: `Admin`, `ChuTro`, `NguoiThue`; `CanManageRooms = Admin,ChuTro`.
- `Data/IdentitySeed.cs`, `SeedRolesAsync`: tạo role thiếu khi startup.
- Register gán `ChuTro` hoặc `NguoiThue`; người dùng không tự đăng ký `Admin` qua form này.
- `AdminController` có `[Authorize(Roles = AppRoles.Admin)]`.
- CRUD phòng yêu cầu `[Authorize(Roles = AppRoles.CanManageRooms)]`.
- Messages, booking, profile, notification yêu cầu `[Authorize]`.
- Trang công khai: danh sách/chi tiết phòng và Home.

Cấu hình hiện tại `RequireConfirmedAccount = false`; login dùng `lockoutOnFailure: false`. Xác nhận email và khóa do đăng nhập sai vì vậy **chưa được áp dụng đầy đủ**.

### 6.3. Chống CSRF

**Đã triển khai cho các thao tác thay đổi dữ liệu MVC.** Các POST controller đều dùng `[ValidateAntiForgeryToken]`, gồm CRUD phòng/ảnh, yêu thích, đánh giá, messages, lịch xem, profile, notification và admin. Form Razor dùng Form Tag Helper để phát token.

Đăng nhập/đăng ký là Razor Pages; POST Razor Pages dùng cơ chế antiforgery mặc định của Razor Pages. Không có endpoint JSON ghi dữ liệu trực tiếp từ browser trong MVC.

FastAPI không có CSRF vì được gọi server-to-server và không dùng cookie Identity; tuy nhiên cũng không có authentication/API key.

### 6.4. Kiểm tra dữ liệu đầu vào

**Đã triển khai ở nhiều lớp:**

- Data annotations trên entity/view model: `[Required]`, `[StringLength]`, `[Range]`, `[EmailAddress]`, `[Phone]`, `[Compare]`.
- Controller kiểm tra `ModelState.IsValid` cho phòng và hồ sơ.
- `[Bind(...)]` ở create/edit phòng giới hạn thuộc tính nhận từ form; `OwnerId`, `IsVisible`, ảnh và thời điểm được gán phía server.
- `ThaiNguyenAreas.Normalize` chỉ chấp nhận khu vực hợp lệ.
- Đánh giá kiểm tra 1–5 sao và nội dung tối đa 1.000 ký tự.
- Tin nhắn kiểm tra không rỗng và tối đa 2.000 ký tự.
- Lịch xem kiểm tra độ dài, trạng thái, thời gian tương lai, tối đa một năm, khung 08:00–20:00, bước 30 phút và chống lịch trùng trong transaction `Serializable`.
- `Url.IsLocalUrl` trong `PhongtroController.RedirectToLocalOrAction` ngăn redirect ra URL ngoài qua `returnUrl`.
- EF Core LINQ tạo query có tham số; không thấy ghép chuỗi SQL từ input trong controller.

Giới hạn: một số validation là thủ công/application-level, database không có CHECK constraint tương ứng. FastAPI dựa vào Pydantic cho schema nhưng `SearchRequest.text` chưa đặt giới hạn độ dài trong model.

### 6.5. File ảnh tải lên

`PhongtroController.ValidateImageFiles` và `SaveImage` triển khai:

- chỉ chấp nhận extension `.jpg`, `.jpeg`, `.png`, `.webp`;
- giới hạn 5 MB mỗi file;
- create yêu cầu ít nhất một ảnh và tối đa 10 ảnh; edit bảo đảm tổng số ảnh không quá 10;
- đổi tên bằng `Guid.NewGuid()` và chỉ giữ extension, không dùng tên gốc làm đường dẫn;
- lưu dưới `wwwroot/uploads`;
- khi xóa dùng `Path.GetFileName` trước khi kết hợp đường dẫn;
- kiểm tra quyền quản lý phòng trước khi đặt ảnh chính/xóa ảnh.

Đánh giá: **triển khai chưa đầy đủ về kiểm tra nội dung file**. Không thấy kiểm tra `ContentType`, magic bytes/file signature, thử giải mã ảnh, quét mã độc hoặc tái mã hóa ảnh. File có extension hợp lệ nhưng nội dung không phải ảnh vẫn có thể được lưu và phục vụ như static file. Không có cấu hình giới hạn request body riêng trong source ngoài giới hạn kiểm tra sau model binding.

### 6.6. Kiểm tra quyền sở hữu dữ liệu

**Đã triển khai ở các luồng chính:**

- `PhongtroController.CanManageRoom`: chỉ Admin hoặc `OwnerId == currentUserId` được edit/delete/set primary/delete image/xem phòng ẩn.
- `MessagesController.Index/Send`: user phải là một trong hai người tham gia hội thoại.
- `MessagesController.Start`: không cho chủ phòng tự mở hội thoại với chính mình.
- `LichXemPhongController.Respond`: chỉ `ChuTroId` của lịch được phản hồi.
- `LichXemPhongController.Cancel`: chỉ `NguoiThueId` được hủy.
- `ThongBaoController.Read`: chỉ chủ notification.
- Favorite/history/profile query luôn lọc theo ID hiện tại.
- Review edit tìm theo khóa `(currentUserId, phongtroId)`; xóa review của người khác chỉ dành cho Admin.
- `AdminController` được bảo vệ toàn controller bằng role Admin.

### 6.7. Các biện pháp và khoảng trống khác

- Non-Development dùng `UseExceptionHandler` và `UseHsts`; mọi môi trường gọi `UseHttpsRedirection` (**đã triển khai**).
- Razor mặc định HTML-encode output. Popup bản đồ dùng `textContent` (**đã triển khai**).
- Không thấy rate limiting, CAPTCHA, CSP/security headers tùy chỉnh, antivirus upload hoặc secret manager setup trong repository (**chưa triển khai/không có bằng chứng**).
- FastAPI chỉ được script bind loopback, nhưng endpoint sync/recommend không auth (**chưa phù hợp nếu public hosting**).

## 7. Cấu hình và chạy hệ thống

### 7.1. Phần mềm cần cài đặt

Theo project và script hiện tại:

1. .NET SDK hỗ trợ target .NET 9 (khuyến nghị .NET SDK 9.x; máy kiểm tra có 9.0.318).
2. SQL Server và quyền truy cập database; project dùng provider EF Core SQL Server.
3. EF Core CLI (`dotnet-ef`) để quản lý migration khi cần.
4. Python 3.13 và Python Launcher `py` trên Windows theo `run-dev.ps1`.
5. Các package trong `AI/api/requirements.txt`.
6. Trình duyệt có mạng truy cập CDN Leaflet/Bootstrap Icons và OpenStreetMap tiles. Bootstrap/jQuery chính được phục vụ cục bộ.

### 7.2. Cấu hình SQL Server và Migration

- Development connection string đặt tại `appsettings.Development.json`, key `ConnectionStrings:DefaultConnection`; giá trị cụ thể đã được lược bỏ khỏi báo cáo.
- `Program.cs` đọc qua `GetConnectionString("DefaultConnection")` và `UseSqlServer`.
- Với môi trường khác nên cung cấp bằng configuration provider/biến môi trường, ví dụ `ConnectionStrings__DefaultConnection`, không ghi credential vào source.
- Repository có migrations trong `Migrations/` và snapshot cuối.
- `Program.cs` **không gọi** `Database.Migrate`; migration không tự áp dụng khi app start.

Các lệnh chuẩn từ thư mục project:

```powershell
dotnet restore
dotnet ef migrations list
dotnet ef database update
```

`database update` làm thay đổi database và chỉ nên chạy khi đã chọn đúng connection/môi trường. Trong quá trình lập tài liệu, lệnh này không được chạy.

Lưu ý startup dữ liệu:

- `IdentitySeed.SeedRolesAsync` chạy ở mọi môi trường.
- Trong Development, `DiaDiemSeed.SeedAsync`, `DemoDataSeed.SeedAsync`, `RoomCoordinateSeeder.SeedAsync` tự chạy. Vì vậy `dotnet run` với profile Development có thể thêm/cập nhật dữ liệu seed dù không chạy migration.
- Có cờ `--seed-room-coordinates-only` và `--seed-demo-data-only`, chỉ cho Development rồi thoát.

### 7.3. Cài đặt Python

Một quy trình phù hợp với `run-dev.ps1`:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\AI\api\requirements.txt
```

Kiểm tra bắt buộc mà script thực hiện:

```powershell
python -c "import fastapi, uvicorn, joblib, sklearn, pydantic; assert sklearn.__version__ == '1.6.1'"
```

Tình trạng local tại thời điểm kiểm tra: `.venv` đang là Python 3.14.7 và không được script chọn; script tìm thấy Python 3.13.7 hệ thống với stack tương thích. Do đó nên tái tạo `.venv` bằng 3.13 để môi trường rõ ràng và tái lập tốt hơn.

### 7.4. Khởi động thủ công

Terminal 1 – FastAPI:

```powershell
Set-Location .\AI\api
py -3.13 -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Có thể kiểm tra:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/docs
```

Terminal 2 – ASP.NET Core MVC:

```powershell
Set-Location D:\aspc#\git_projec\repo\SmartRental
dotnet run
```

Các profile trong `Properties/launchSettings.json`:

- HTTP: `http://localhost:5038`.
- HTTPS: `https://localhost:7205` và HTTP 5038.
- Cả hai đặt `ASPNETCORE_ENVIRONMENT=Development`.

Khởi động rõ profile HTTPS:

```powershell
dotnet run --launch-profile https
```

### 7.5. Script khởi động

Có thể chạy một trong hai:

```powershell
.\run-dev.ps1
```

hoặc:

```bat
run-dev.bat
```

`run-dev.ps1` thực hiện:

1. Kiểm tra `py`, `dotnet`, file `AI/api/main.py`.
2. Chọn interpreter import được stack và có scikit-learn 1.6.1.
3. Khóa mutex để tránh hai lần start đồng thời.
4. Kiểm tra port 8000; chỉ tái sử dụng nếu đúng SmartRental API và health/OpenAPI hợp lệ; không tự dừng process lạ.
5. Start Uvicorn ẩn, log startup vào thư mục tạm, chờ tối đa 90 giây.
6. Khi FastAPI ready, chạy `dotnet run` ở foreground.

### 7.6. Tình trạng triển khai thực tế

**Chỉ có cấu hình localhost/development trong repository.** Bằng chứng:

- FastAPI BaseUrl là loopback và script bind `127.0.0.1:8000`.
- ASP.NET Core launch profile dùng `localhost:5038/7205`.
- Không có Dockerfile, docker-compose, IIS publish profile, Azure/Render/Nginx configuration, `web.config`, Procfile hoặc CI/CD workflow có nội dung.
- `appsettings.json` production chỉ có logging/AllowedHosts; không chứa cấu hình SQL hay AI production.

Tại thời điểm kiểm tra có listener FastAPI ở `127.0.0.1:8000`; không phát hiện listener MVC tại 5038/7205. Điều này chỉ phản ánh trạng thái máy lúc kiểm tra, không phải bằng chứng hosting.

Đánh giá: **localhost đã triển khai và có script hỗ trợ; hosting production chưa được triển khai trong source hiện tại**.

## 8. Bảng tổng hợp mức độ hoàn thiện

| Hạng mục | Trạng thái | Ghi chú ngắn |
|---|---|---|
| ASP.NET Core MVC + EF Core + SQL Server | Đã triển khai | .NET 9, EF/Identity 9.0.20 |
| AI Search HTTP integration | Đã triển khai | POST JSON, timeout/error handling, fallback về bộ lọc thường |
| Content-based recommendation | Đã triển khai | Sync runtime, profile, cosine similarity, reason, cold-start popular fallback |
| Collaborative recommendation trong API | Chưa sử dụng | Có module/model/evaluation nhưng không nối endpoint runtime |
| AI persistence sau restart | Chưa đầy đủ | Sync chỉ in-memory; restart nạp lại CSV/artefact |
| Bảo vệ FastAPI bằng auth/API key | Chưa triển khai | Hiện dựa vào bind loopback |
| Nhắn tin lưu DB | Đã triển khai | Form POST, redirect, notification, unread |
| Nhắn tin realtime/SignalR/polling | Chưa triển khai | Chỉ thấy tin mới khi mở/tải lại trang |
| Leaflet + OpenStreetMap | Đã triển khai | Marker phòng/địa điểm, tile OSM, attribution |
| Tìm theo khoảng cách | Đã triển khai cho prototype | Haversine in-memory, chưa có SQL spatial |
| Tọa độ GPS phòng thật | Chưa đầy đủ | Chủ yếu seed/sinh demo, form không nhập GPS |
| Identity, role, ownership, CSRF | Đã triển khai | Có hạn chế: không bắt buộc email confirmed, login không lockout-on-failure |
| Kiểm tra upload cơ bản | Đã triển khai | Extension, 5 MB, 10 ảnh, GUID |
| Xác minh nội dung ảnh | Chưa triển khai | Không MIME/signature/decode/antivirus |
| Script chạy local | Đã triển khai | Health check, port check, Uvicorn + dotnet |
| Hosting production | Chưa triển khai | Không có artefact/config deployment |

## 9. Các file/hàm minh chứng trọng tâm

| Nội dung | File và tên hàm/lớp |
|---|---|
| DI, timeout, auth middleware | `Program.cs` |
| AI Search client | `Services/AiSearchService.cs` – `ParseAsync` |
| Recommendation client/sync | `Services/RecommendationService.cs` – `SyncLatestAsync`, `SyncUserAsync`, `PostJsonAsync`, `GetRecommendationsAsync` |
| Dirty tracking | `Services/RecommendationChangeTracker.cs` |
| Consumer AI trong MVC | `Controllers/PhongtroController.cs` – `Index`, `LoadRecommendationsAsync` |
| FastAPI routes | `AI/api/main.py` – `parse_search_api`, `sync_catalog`, `sync_user`, `recommend`, `health` |
| Search NLP | `AI/api/main.py` – `parse_search` và các hàm extract; `AI/search_nlp.py` |
| Runtime recommendation | `AI/recommendation/recommendation_service.py` – `RecommendationService.recommend_for_user`, `_fallback`, `_reasons_for_room` |
| Content model | `AI/recommendation/content_based.py` – `ContentBasedRecommender` |
| Collaborative chưa tích hợp | `AI/recommendation/collaborative.py` – `CollaborativeRecommender` |
| Messaging | `Controllers/MessagesController.cs` – `Index`, `Start`, `Send`; `Views/Messages/Index.cshtml` |
| Booking/message integration | `Controllers/LichXemPhongController.cs` – `Create`, `Respond`, `Cancel` |
| Khoảng cách | `Services/GeoDistanceService.cs` – `CalculateDistanceKm` |
| Map | `Controllers/PhongtroController.cs` – `Details`; `Views/Phongtro/Details.cshtml` |
| Upload/ownership phòng | `Controllers/PhongtroController.cs` – `ValidateImageFiles`, `SaveImage`, `CanManageRoom` |
| Identity | `Areas/Identity/Pages/Account/Register.cshtml.cs`, `Login.cshtml.cs` |
| Roles | `Security/AppRoles.cs`, `Data/IdentitySeed.cs` |
| Local startup | `run-dev.ps1`, `run-dev.bat`, `Properties/launchSettings.json` |

## 10. Kết luận dùng cho mục 3.2

SmartRental được triển khai theo kiến trúc web ASP.NET Core MVC kết hợp SQL Server/EF Core, trong đó dịch vụ AI FastAPI chạy như một process độc lập và giao tiếp với MVC qua HTTP JSON. AI Search đã chuyển câu tiếng Việt thành bộ lọc có cấu trúc; Recommendation runtime dùng mô hình content-based và fallback độ phổ biến. Hệ thống có Identity, role, CSRF, kiểm tra quyền sở hữu, validation nghiệp vụ và kiểm tra upload cơ bản. Bản đồ Leaflet/OpenStreetMap và tìm kiếm Haversine đã hoạt động ở quy mô prototype. Nhắn tin đã lưu trữ đầy đủ trong database nhưng hiện là POST–Redirect–GET, chưa realtime. Toàn bộ cấu hình triển khai được xác nhận mới dừng ở localhost/development; production hosting, bảo vệ FastAPI, xác minh nội dung ảnh và lưu bền trạng thái sync AI là các phần chưa triển khai hoặc chưa đầy đủ.
