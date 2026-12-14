# BÁO CÁO KIỂM TRA VÀ NÂNG CẤP RECOMMENDATION SYSTEM

Ngày thực nghiệm: 14/12/2026 (Asia/Bangkok)  
Dự án: SmartRental  
Kiến trúc: ASP.NET Core MVC + SQL Server + FastAPI/Python

## 1. Kết luận điều hành

Hệ thống triển khai cuối cùng tiếp tục dùng **Content-Based Filtering tối ưu**. Không chuyển runtime sang ALS hoặc Hybrid vì phương pháp được chọn phải dựa trên validation và mức cải thiện phải đáng tin cậy:

- Trên validation, Content-Based có NDCG@10 `0,031391`, nhỉnh hơn Hybrid `0,031355`.
- Trên outer test độc lập, Hybrid đạt NDCG@10 `0,040939` và HitRate@10 `0,287671`, nhưng khoảng tin cậy bootstrap 95% của mức tăng so với Content vẫn cắt qua 0.
- Cấu hình Content challenger mới cũng không tốt hơn incumbent một cách đáng tin cậy. CI 95% của chênh lệch NDCG@10 là `[-0,006741; 0,004433]`.
- Vì vậy cấu hình runtime được giữ nguyên ở `B_non_negative__feature_2`; không dùng test để đổi trọng số.

Các nâng cấp đã triển khai tập trung vào tính đúng đắn và độ ổn định: đồng bộ interaction/catalog an toàn hơn, cập nhật popularity sau interaction mới, khóa tránh race trong FastAPI, không mất dirty event trong ASP.NET, cold-start đa dạng khu vực và fallback SQL khi dịch vụ AI ngừng hoạt động.

## 2. Hiện trạng thuật toán trước và sau kiểm tra

### 2.1. Thuật toán đang triển khai

Runtime dùng Content-Based Filtering:

1. Mã hóa khu vực bằng one-hot.
2. Mã hóa tiện nghi bằng multi-hot.
3. Chuẩn hóa giá, diện tích và sức chứa bằng `StandardScaler`.
4. Ghép các nhóm đặc trưng thành vector sparse.
5. Tạo hồ sơ người dùng bằng trung bình vector phòng có trọng số hành vi.
6. Tính cosine similarity giữa hồ sơ và toàn bộ phòng ứng viên.
7. Loại phòng ẩn và, khi được yêu cầu, loại phòng đã tương tác.
8. Xếp giảm dần theo cosine score, dùng mã phòng làm tie-breaker ổn định.

### 2.2. Trọng số đặc trưng đang triển khai

| Đặc trưng | Trọng số |
|---|---:|
| Khu vực | 1,3 |
| Tiện nghi | 1,7 |
| Giá | 1,4 |
| Diện tích | 0,8 |
| Sức chứa | 0,8 |

### 2.3. Trọng số hành vi đang triển khai

`weight = log1p(Views) × 1 + Favorite × 3 + Booking × 5 + RatingSignal`

| Rating | RatingSignal |
|---:|---:|
| 0 | 0,0 |
| 1 | 0,0 |
| 2 | 0,0 |
| 3 | 0,5 |
| 4 | 2,0 |
| 5 | 4,0 |

`log1p` ngăn số lượt xem lớn lấn át yêu thích, đặt lịch và đánh giá tốt. Rating 1–2 không được coi là tín hiệu yêu thích.

### 2.4. Hồ sơ sở thích

Hồ sơ vector là trung bình có trọng số của các phòng đã tương tác. API đồng thời trả bản tóm tắt có thể giải thích gồm ba khu vực, ba tiện nghi nổi bật, giá, diện tích và sức chứa trung bình có trọng số.

Phương pháp hiện tại vẫn là một centroid. Multi-interest profile chưa được đưa vào runtime vì dữ liệu thật quá ít và thí nghiệm hiện tại chưa chứng minh cải thiện ổn định. Đây là hạn chế được ghi nhận, không bị che giấu.

### 2.5. Cold start

Người dùng chưa có profile nhận fallback theo các tín hiệu lần lượt: số người tương tác, số yêu thích, điểm đánh giá trung bình, lượt xem và mã phòng. Sau nâng cấp, danh sách được đa dạng hóa theo khu vực: ở lượt chọn đầu, một khu vực không được chiếm quá `ceil(topN / 3)` vị trí; nếu thiếu ứng viên mới dùng lượt lấp đầy thứ hai.

## 3. Audit và thống kê dữ liệu

### 3.1. Xác minh nguồn

Hai exporter chỉ đọc đã được chạy trực tiếp với `SmartRentalDB`. CSV phòng trùng checksum SHA-256 với bản xuất mới. CSV interaction cũ có 3.740 cặp và đã được tái xuất thành 3.750 cặp để đồng bộ với SQL Server. Không có lệnh ghi hoặc thay đổi schema SQL.

### 3.2. Quy mô dữ liệu

| Hạng mục | Giá trị |
|---|---:|
| Tổng tài khoản SQL | 98 |
| Tài khoản vai trò `NguoiThue` | 74 |
| User có interaction trong dataset | 74 |
| Tổng phòng | 450 |
| Phòng hiển thị | 421 |
| Phòng ẩn | 29 |
| Cặp user–phòng sau tổng hợp | 3.750 |
| Lượt xem trong dataset tenant | 20.167 |
| Cặp có Views > 0 | 2.773 |
| Cặp có Favorite | 745 |
| Cặp có Booking hợp lệ | 156 |
| Cặp có Rating | 913 |

Số dòng thô trong toàn DB: 2.787 dòng lịch sử xem (20.187 lượt), 746 yêu thích, 241 lịch xem phòng, 156 lịch đang được tính là tín hiệu (`ChoXacNhan` hoặc `DaDongY`), và 914 đánh giá. Chênh lệch so với dataset là do bộ lọc vai trò tenant.

### 3.3. Dữ liệu thật và mô phỏng

| Nguồn | Users | Interactions | Tỷ lệ interaction |
|---|---:|---:|---:|
| Tài khoản demo `nguoithue*@smartrental.local` | 72 | 3.726 | 99,36% |
| Tenant không-demo | 2 | 24 | 0,64% |

Số liệu offline chủ yếu phản ánh dữ liệu mô phỏng. Báo cáo không tuyên bố đây là bằng chứng production-ready.

### 3.4. Độ thưa và chất lượng

| Chỉ số | Kết quả |
|---|---:|
| Density | 11,2613% |
| Sparsity | 88,7387% |
| Interaction/user nhỏ nhất | 3 |
| Trung vị | 51 |
| Trung bình | 50,676 |
| Lớn nhất | 64 |
| Duplicate `(UserId, PhongtroId)` | 0 |
| Orphan interaction | 0 |
| Views âm / rating ngoài miền | 0 / 0 |

Khu vực đứng đầu theo sở thích chủ đạo của user: Đồng Quang 15 user, Tân Thịnh 9, Gia Sàng 7, Quan Triều 7, Phan Đình Phùng 6, Phú Xá 5 và Trung Thành 5.

## 4. Vấn đề phát hiện

1. Benchmark cũ dùng một holdout hai phần để vừa chọn cấu hình vừa báo cáo, không có validation độc lập. Số tham chiếu cũ vì vậy không so sánh trực tiếp được với outer test mới.
2. Benchmark cũ thiếu NDCG@5, latency trung bình/P95 và chưa so Popularity, Content, ALS, Hybrid trên đúng cùng split/candidate.
3. Snapshot interaction trong repository chậm hơn SQL Server 10 cặp.
4. `sync_user` thay profile nhưng không cập nhật `self.interactions` và fallback order, nên cold-start popularity có thể cũ.
5. FastAPI có thể đồng thời sync catalog/user và đọc recommendation mà không có khóa bảo vệ state nhiều thành phần.
6. Catalog cùng nội dung nhưng khác thứ tự có thể bị hiểu là thay đổi.
7. Dirty flag kiểu boolean/set có thể bị xóa sau một sync trong khi interaction mới phát sinh giữa lúc query SQL và lúc đánh dấu synced.
8. Khi FastAPI không hoạt động, website xử lý an toàn nhưng trả danh sách gợi ý rỗng, chưa có fallback cục bộ.
9. Cold-start thuần popularity có độ tập trung cao; benchmark cho thấy Jaccard Top10 `0,667454` và coverage chỉ `4,038%`.
10. Dữ liệu không có timestamp sự kiện trong export nên chưa thể chia chronological và chưa mô hình hóa decay theo thời gian.

## 5. Quy trình thực nghiệm mới

Script tái lập: `AI/evaluation/evaluate_recommendation_upgrade.py`.

- Seed cố định: `20261028`.
- Chỉ user có ít nhất 5 interaction và ít nhất 2 phòng visible có thể holdout.
- Chọn outer test trước, sau đó chọn validation trên phần còn lại; profile train luôn còn ít nhất một interaction.
- Train: 2.435 cặp; validation: 585; test: 730.
- User đánh giá: 73; loại: 1.
- Leakage train–validation, train–test, validation–test: đều 0.
- Candidate cho mọi phương pháp: cùng 421 phòng visible, loại interaction đã quan sát của user.
- Tối ưu Content trên 24 cấu hình, ALS trên 3 cấu hình, Hybrid trên 5 bộ trọng số; chỉ dùng validation.
- Outer test được chấm sau khi khóa cấu hình và fit lại trên train + validation.

Do không có timestamp, split là deterministic random theo user, không phải chronological. Đây là giới hạn bắt buộc phải nêu khi dùng số liệu trong đồ án.

## 6. Các phương pháp đã thử

### Popularity

Xếp theo tổng interaction strength đã biến đổi. Nhanh nhưng độ chính xác và độ đa dạng thấp.

### Content-Based

Cosine similarity trên vector khu vực, tiện nghi, giá, diện tích và sức chứa. Đây là phương pháp phù hợp nhất với dữ liệu thật ít và có khả năng giải thích.

### Collaborative Filtering

Implicit ALS Hu–Koren–Volinsky tự triển khai bằng NumPy/SciPy. Cấu hình validation tốt nhất: 64 factors, regularization 0,05, 15 iterations, alpha 20. ALS có coverage cao nhưng accuracy chưa vượt Content ổn định.

### Hybrid

Rank fusion theo percentile giữa Content, ALS và Popularity. Cấu hình validation tốt nhất: Content 0,25 + ALS 0,75 + Popularity 0. Hybrid có outer-test tốt nhưng không thắng validation và bootstrap CI chưa loại trừ khả năng không cải thiện.

## 7. Kết quả outer test độc lập

`content` trong bảng là cấu hình challenger được chọn trên validation. `content_incumbent` là cấu hình thực tế tiếp tục triển khai.

| Phương pháp | P@5 | P@10 | R@5 | R@10 | HR@5 | HR@10 | NDCG@5 | NDCG@10 | Avg ms | P95 ms | Coverage@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularity | 0,008219 | 0,010959 | 0,004186 | 0,010758 | 0,041096 | 0,109589 | 0,012223 | 0,013320 | 0,239 | 0,390 | 0,040380 |
| Content challenger | 0,030137 | 0,023288 | 0,014885 | 0,023333 | 0,150685 | 0,232877 | 0,030450 | 0,025873 | 2,743 | 4,409 | 0,163895 |
| **Content incumbent (triển khai)** | **0,030137** | **0,023288** | **0,015037** | **0,022447** | **0,150685** | **0,219178** | **0,032071** | **0,027076** | **2,592** | **4,917** | **0,125891** |
| Collaborative ALS | 0,027397 | 0,023288 | 0,013297 | 0,022637 | 0,136986 | 0,205479 | 0,028531 | 0,025566 | 1,557 | 2,372 | 0,577197 |
| Hybrid | 0,041096 | 0,034247 | 0,020430 | 0,033326 | 0,178082 | 0,287671 | 0,047457 | 0,040939 | 7,941 | 15,291 | 0,422803 |

Số tham chiếu cũ P@10 `0,03514`, R@10 `0,03531`, HR@10 `0,33784`, NDCG@10 `0,03827` được tái tạo từ quy trình holdout cũ nhưng không phải outer test độc lập. Số chính thức mới thấp hơn vì thêm validation, loại một user không đủ dữ liệu và không tune trên test.

### Kiểm tra độ tin cậy

Hybrid so với Content challenger:

| Metric | Mean delta | Bootstrap CI 95% |
|---|---:|---:|
| HitRate@10 | +0,054795 | [-0,068493; 0,178082] |
| NDCG@10 | +0,015066 | [-0,003726; 0,033536] |

Cả hai khoảng đều chứa 0. Không có cơ sở thống kê đủ mạnh để chuyển runtime sang Hybrid.

## 8. Thay đổi đã thực hiện

1. Tái xuất interaction snapshot từ SQL Server bằng truy vấn chỉ đọc.
2. Thêm benchmark train/validation/test chung cho bốn họ phương pháp, đủ P/R/HR/NDCG @5/@10, latency average/P95, coverage và overlap.
3. Bảo vệ state FastAPI bằng `RLock` khi sync/recommend/profile.
4. Sau `sync_user`, đồng bộ lại toàn bộ interaction view và rebuild fallback order.
5. Sort catalog theo room ID trước khi so signature, tránh rebuild giả do thứ tự payload.
6. Lọc interaction orphan khi catalog thay đổi và đồng bộ lại state liên quan.
7. Thay dirty flag bằng version counter; chỉ đánh dấu synced nếu version không đổi trong suốt lần sync.
8. Đa dạng hóa cold-start theo khu vực trong khi vẫn giữ thứ tự chất lượng/popularity.
9. Thêm fallback SQL tại ASP.NET khi FastAPI unavailable/empty; loại phòng ẩn và phòng user đã xem.
10. Bổ sung test cho cập nhật popularity, đa dạng cold-start và catalog order.
11. Sửa test AI Search cũ để kiểm tra số unsupported theo dữ liệu khai báo thay vì hard-code 3.

## 9. Đồng bộ SQL Server – ASP.NET – FastAPI

Luồng hiện tại:

1. Controller ghi interaction vào SQL Server và chỉ sau `SaveChangesAsync` mới tăng version dirty.
2. Khi trang cần recommendation, ASP.NET kiểm tra catalog/user version.
3. Nếu dirty, ASP.NET query dữ liệu mới nhất bằng `AsNoTracking` và POST `/sync/catalog` hoặc `/sync/user`.
4. FastAPI khóa state, cập nhật vector/profile/popularity rồi trả thành công.
5. ASP.NET chỉ ghi nhận version synced nếu không có thay đổi mới phát sinh trong lúc sync.
6. Sau đó ASP.NET gọi `/recommend/{userId}`.
7. Nếu FastAPI lỗi/timeout/JSON lỗi, ASP.NET dùng fallback SQL cục bộ; chức năng trang không bị hỏng.

Các sự kiện đã được nối dirty tracking: thêm/xóa yêu thích, lượt xem, tạo/đổi/hủy lịch, thêm/sửa/xóa đánh giá, tạo/sửa/ẩn/xóa phòng và thao tác admin liên quan.

## 10. Kết quả kiểm thử chức năng và tích hợp

| Nhóm kiểm thử | Kết quả thực chạy |
|---|---:|
| Recommendation unit tests | 34/34 đạt |
| Recommendation FastAPI tests | 7/7 đạt |
| Toàn bộ API/parser tests gồm AI Search | 33/33 đạt |
| Evaluation/demo regression | 7/7 đạt |
| ASP.NET `dotnet build --no-restore` | Đạt, 0 warning, 0 error |
| FastAPI `/health` | HTTP 200, status `ok` |
| FastAPI `/parse-search` | HTTP 200, đúng 2.000.000 + wifi |
| FastAPI `/recommend` | HTTP 200, 5/5 kết quả, không cold-start cho user đã biết |
| ASP.NET `/` | HTTP 200 |
| ASP.NET `/Phongtro` | HTTP 200, render SmartRental |
| SQL Server khi khởi động web | Kết nối thành công; seeder báo `updated=0` |

Các trường hợp được test bằng mã: user mới, user có lịch sử, exclude seen, hidden room, topN, score hữu hạn, deterministic ranking, profile refresh, xóa profile, catalog refresh, cold-start, API schema và AI Search không hồi quy.

Phần owner update/ẩn/xóa phòng và fallback SQL được xác nhận bằng rà soát call-site + build + tích hợp khởi động; không thực hiện thao tác ghi/xóa dữ liệu production chỉ để test.

## 11. Tệp thay đổi trong lượt nâng cấp này

- `AI/DATA/interactions.csv`
- `AI/DATA/interactions_report.md`
- `AI/evaluation/evaluate_recommendation_upgrade.py`
- `AI/evaluation/recommendation_upgrade_metrics.json`
- `AI/evaluation/recommendation_upgrade_benchmark.md`
- `AI/evaluation/test_search_demo.py`
- `AI/recommendation/recommendation_service.py`
- `AI/recommendation/test_recommendation_service.py`
- `Controllers/PhongtroController.cs`
- `Services/RecommendationChangeTracker.cs`
- `Services/RecommendationService.cs`
- `RECOMMENDATION_UPGRADE_REPORT.md`

Các thay đổi Recommendation/FastAPI/UI khác đã tồn tại trong worktree trước lượt kiểm tra được giữ nguyên, không hoàn tác. Backup trước chỉnh sửa: `D:\aspc#\git_projec\repo\SmartRental-recommendation-backup-20261214-032802.zip`.

## 12. Số liệu chính thức dùng trực tiếp trong báo cáo đồ án

### Thuật toán triển khai

Content-Based Filtering với cosine similarity, vector one-hot/multi-hot + numeric standardized, profile trung bình có trọng số hành vi, popularity-quality-diversity fallback cho cold-start.

### Dữ liệu và chia tập

- 450 phòng, 421 phòng hiển thị.
- 74 tenant có 3.750 interaction tổng hợp.
- 99,36% interaction demo; 0,64% không-demo.
- Sparsity 88,7387%.
- Train 2.435, validation 585, test 730; 73 user đánh giá.
- Seed 20261028; split per-user deterministic; leakage bằng 0.
- Không có timestamp nên chưa thể chronological split.

### Trọng số chính thức

- Feature: khu vực 1,3; tiện nghi 1,7; giá 1,4; diện tích 0,8; sức chứa 0,8.
- Behavior: `log1p(view) × 1`, favorite 3, booking 5, rating `[0, 0, 0, 0.5, 2, 4]` tương ứng 0–5 sao.

### Metric phiên bản triển khai trên outer test

| P@5 | P@10 | R@5 | R@10 | HR@5 | HR@10 | NDCG@5 | NDCG@10 | Avg ms | P95 ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,030137 | 0,023288 | 0,015037 | 0,022447 | 0,150685 | 0,219178 | 0,032071 | 0,027076 | 2,592 | 4,917 |

### Nhận xét chính thức

Content-Based là lựa chọn ổn định và phù hợp nhất với tình trạng dữ liệu hiện tại. Hybrid cho kết quả outer-test cao hơn và coverage tốt hơn nhưng chưa thắng trên validation, đồng thời CI bootstrap còn chứa 0; vì vậy chỉ được giữ ở mức challenger nghiên cứu. Chất lượng tuyệt đối còn thấp, nguyên nhân chính là dữ liệu gần như toàn bộ là mô phỏng, thiếu timestamp và chỉ có 24 interaction không-demo. Ưu tiên tiếp theo là thu thập interaction thật có thời gian, sau đó đánh giá chronological và kiểm tra lại Hybrid/multi-interest trên dữ liệu độc lập.

## 13. Hạn chế còn tồn tại

1. Chỉ 24 interaction không-demo, không đủ kết luận cho người dùng thật.
2. Không có timestamp trong dataset tổng hợp nên không đánh giá drift/thay đổi sở thích theo thời gian.
3. Profile một centroid có thể làm mờ nhiều nhóm sở thích.
4. ALS được huấn luyện trên dữ liệu demo chiếm ưu thế và chưa phù hợp để làm model chính.
5. Latency offline chỉ đo phần ranking trong cùng process, không gồm network, SQL sync và render giao diện.
6. Chưa có automated ASP.NET integration test project để giả lập đầy đủ race và FastAPI outage; fallback đã được build, rà soát và smoke-test ứng dụng.
7. Starlette phát cảnh báo deprecation cho lớp TestClient với phiên bản `httpx` mới, nhưng test vẫn đạt; nên pin dependency/lock file trong bước chuẩn hóa môi trường tiếp theo.
