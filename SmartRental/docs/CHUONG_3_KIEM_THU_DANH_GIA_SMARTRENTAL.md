# Báo cáo kiểm thử và đánh giá SmartRental

**Phạm vi:** phục vụ Chương 3 báo cáo đồ án tốt nghiệp  
**Ngày thực hiện:** 09/12/2026

## 1. Phạm vi và cách thực hiện

- Không thay đổi logic nghiệp vụ, không ghi vào cơ sở dữ liệu ứng dụng và không sửa các tệp dữ liệu/mô hình đang có.
- Các bộ unittest dùng dữ liệu CSV hoặc fixture tạm; các bài kiểm tra đồng bộ Recommendation API chỉ thay đổi trạng thái trong bộ nhớ của test client.
- Chạy lại `evaluate_search_models.py` trong bản sao tạm của script, `rooms.csv` và model khu vực. Thư mục tạm đã được xóa sau khi lấy metric; kết quả không ghi đè model, CSV hay báo cáo trong workspace.
- Chỉ dùng các lệnh GET và POST `/parse-search` không ghi dữ liệu khi kiểm tra API đang hoạt động. Không gửi các POST nghiệp vụ có thể thay đổi tài khoản, phòng, yêu thích, đánh giá, tin nhắn hoặc lịch hẹn.
- Web ASP.NET tại `http://127.0.0.1:5038` không chạy (kết nối bị từ chối). Không có project kiểm thử C# riêng và không có cơ sở dữ liệu kiểm thử cô lập được xác nhận. Vì vậy các luồng nghiệp vụ cần ghi dữ liệu được ghi là **Chưa kiểm thử**, không phải Pass.

## 2. Kết quả tổng quan

| Nhóm | Thực hiện | Kết quả |
|---|---|---|
| Python AI API/parser | `python -m unittest discover -s AI\api -p "test_*.py" -v` | 33/33 Pass |
| Recommendation models/service | `python -m unittest discover -s AI\recommendation -p "test_*.py" -v` | 32/32 Pass |
| Search/recommendation demo | `python -m unittest discover -s AI\evaluation -p "test_*.py" -v` | 5/5 Pass |
| Tổng unittest Python | Ba bộ trên | 70/70 Pass |
| Build ASP.NET | `dotnet build .\SmartRental.sln --no-restore` | Build succeeded, 0 warning, 0 error |
| AI API đang chạy | `/health`, `/parse-search`, `/recommend/{userId}` | Search và Recommendation ready; 450 phòng, 74 hồ sơ |
| Luồng ghi dữ liệu của web | Đăng ký, phòng, yêu thích, đánh giá, tin nhắn, lịch hẹn | Chưa kiểm thử; web không chạy và không có DB test an toàn |

## 3. Kiểm thử chức năng nghiệp vụ

| Mã test case | Dữ liệu đầu vào | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| BUS-REG-01 | Đăng ký tài khoản người thuê mới bằng form web | Tạo tài khoản hợp lệ, gán đúng vai trò người thuê | Không chạy được web; không thử ghi tài khoản vào DB | Chưa kiểm thử |
| BUS-LOGIN-01 | Đăng nhập bằng thông tin hợp lệ và không hợp lệ | Đăng nhập hợp lệ thành công; thông tin sai bị từ chối | Không chạy được web; không có kiểm thử tích hợp Identity/DB | Chưa kiểm thử |
| BUS-AUTH-01 | Truy cập các trang/chức năng với khách, người thuê, chủ trọ và admin | Chỉ vai trò được phép mới truy cập/thực hiện hành động | Chưa kiểm tra phản hồi HTTP/redirect trên ứng dụng đang chạy | Chưa kiểm thử |
| BUS-SEARCH-01 | Tìm phòng bằng form web và các bộ lọc AI | Danh sách phòng thực tế thỏa bộ lọc, phân trang đúng | Parser AI được kiểm tra riêng; không xác minh truy vấn/filter trên giao diện và DB | Chưa kiểm thử |
| BUS-ROOM-01 | Chủ trọ tạo, sửa, ẩn/hiện và xóa phòng | Phòng được lưu và chỉ chủ sở hữu/admin được quản lý | Các thao tác ghi/xóa không chạy do không có DB test cô lập | Chưa kiểm thử |
| BUS-FAV-01 | Thêm rồi bỏ yêu thích một phòng | Trạng thái yêu thích được lưu và danh sách yêu thích cập nhật | Không gửi POST nghiệp vụ; web không hoạt động | Chưa kiểm thử |
| BUS-REVIEW-01 | Tạo, sửa, xóa đánh giá/số sao | Nội dung, số sao và quyền sở hữu được lưu/kiểm soát | Không gửi POST nghiệp vụ; web không hoạt động | Chưa kiểm thử |
| BUS-MSG-01 | Bắt đầu hội thoại và gửi tin nhắn | Hội thoại đúng hai bên, tin nhắn được lưu và hiển thị | Không gửi POST nghiệp vụ; web không hoạt động | Chưa kiểm thử |
| BUS-BOOK-01 | Người thuê tạo lịch xem; chủ trọ phản hồi/hủy lịch | Lịch và trạng thái phản hồi được lưu, quyền truy cập đúng | Không gửi POST nghiệp vụ; web không hoạt động | Chưa kiểm thử |

**Nguyên nhân chung:** hệ thống web không lắng nghe ở cổng cấu hình của script E2E; build thành công chỉ xác nhận biên dịch, không thay thế kiểm thử nghiệp vụ. Không thể dùng DB thật để thử các thao tác có side effect theo yêu cầu của người dùng.

## 4. AI Search

### 4.1 Bộ câu truy vấn chính thức

Chạy `AI/evaluation/run_search_demo.py` trên parser của workspace. Script ghi nhận **23 Pass, 0 Fail, 3 unsupported** theo các trường kỳ vọng đã khai báo. Đọc toàn bộ output cũng phát hiện hai dự đoán tiện nghi thừa. Vì harness chỉ kiểm tra trường kỳ vọng, nó vẫn tính hai truy vấn đó là Pass; bảng dưới đánh dấu Fail theo tiêu chí chặt hơn: truy vấn không yêu cầu tiện nghi thì không được tự thêm tiện nghi.

| Mã test case | Dữ liệu đầu vào | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| price-01 | `tìm phòng dưới 2 triệu` | `maxPrice=2.000.000`, không tự thêm bộ lọc | `maxPrice=2.000.000`; các bộ lọc khác rỗng | Pass |
| price-02 | `phòng từ 1 triệu đến 1,8 triệu` | `minPrice=1.000.000`, `maxPrice=1.800.000` | Đúng hai cận giá; trường khác rỗng | Pass |
| price-03 | `tìm phòng trên 1 triệu dưới 2 triệu` | `minPrice=1.000.000`, `maxPrice=2.000.000` | Đúng hai cận giá | Pass |
| price-04 | `phòng khoảng 1,5 triệu` | `maxPrice=1.500.000` | `maxPrice=1.500.000` | Pass |
| people-01 | `phòng cho 2 người` | `soNguoi=2` | `soNguoi=2` | Pass |
| people-02 | `phòng cho 3 người` | `soNguoi=3` | `soNguoi=3` | Pass |
| people-03 | `tìm chỗ ở cho 4 người` | `soNguoi=4` | `soNguoi=4` | Pass |
| area-01 | `phòng ở Tân Thịnh` | `khuVuc=Tân Thịnh`, không có landmark/tiện nghi | `khuVuc=Tân Thịnh`; tiện nghi rỗng | Pass |
| area-02 | `phòng khu Đồng Quang` | `khuVuc=Đồng Quang`, không có tiện nghi được yêu cầu | `khuVuc=Đồng Quang` nhưng trả thêm `tienNghi=["bếp"]` | **Fail** |
| area-03 | `tìm phòng tại Quang Trung` | `khuVuc=Quang Trung` | `khuVuc=Quang Trung`; tiện nghi rỗng | Pass |
| amenity-01 | `phòng có wifi điều hòa` | Nhận diện `wifi`, `điều hòa` | Trả `["wifi","điều hòa"]` | Pass |
| amenity-02 | `phòng khép kín có giường` | Nhận diện `khép kín`, `giường` | Trả `["giường","khép kín"]` | Pass |
| amenity-03 | `phòng có nóng lạnh và chỗ để xe` | Nhận diện `nóng lạnh`, `chỗ để xe` | Trả đúng hai tiện nghi | Pass |
| amenity-04 | `cần phòng có bếp và tủ lạnh` | Nhận diện `bếp`, `tủ lạnh` | Trả `["tủ lạnh","bếp"]` | Pass |
| landmark-01 | `phòng gần ICTU` | Landmark ICTU; không suy ra khu vực | Nhận diện đúng Đại học Công nghệ Thông tin và Truyền thông | Pass |
| landmark-02 | `phòng gần trường ngoại ngữ trong 2km` | Landmark Trường Ngoại ngữ, bán kính 2 km | Nhận diện đúng landmark và `2 km` | Pass |
| landmark-03 | `tìm trọ gần Đại học Nông Lâm bán kính 3 km` | Landmark Đại học Nông Lâm, bán kính 3 km | Nhận diện đúng landmark và `3 km` | Pass |
| landmark-04 | `phòng quanh trường Sư phạm` | Landmark Đại học Sư phạm | Nhận diện đúng Đại học Sư phạm | Pass |
| combined-01 | `tìm phòng từ 1 đến 2 triệu cho 2 người có wifi gần ICTU trong 3km` | Giá 1–2 triệu, 2 người, wifi, ICTU, 3 km | Trả đúng toàn bộ bộ lọc; API đang chạy cũng trả đúng khi gửi payload Unicode hợp lệ | Pass |
| combined-02 | `phòng dưới 1,8 triệu cho 3 người có giường ở Tân Thịnh` | Giá tối đa 1,8 triệu, 3 người, giường, Tân Thịnh | Trả đúng toàn bộ bộ lọc | Pass |
| combined-03 | `phòng trên 1 triệu có wifi điều hòa khu Đồng Quang` | Truy vấn được ghi nhận là chưa hỗ trợ ổn định khu vực trong tổ hợp này | Giá và tiện nghi được nhận diện; `khuVuc=null` | Unsupported |
| combined-04 | `tìm phòng 2 triệu cho 2 người gần ngoại ngữ 2km` | Giá tối đa 2 triệu, 2 người, landmark và 2 km | Trả đúng toàn bộ bộ lọc | Pass |
| natural-01 | `tim tro gan ngoai ngu 2km` | Nhận diện Trường Ngoại ngữ và 2 km; không thêm tiện nghi | Nhận diện đúng landmark/bán kính nhưng thêm `tienNghi=["giường"]` | **Fail** |
| natural-02 | `phong co wifi va dieu hoa` | Nhận diện wifi và điều hòa không dấu | Trả `["wifi","điều hòa"]` | Pass |
| natural-03 | `phong tam 1tr5 co dieu hoa` | Cú pháp giá `1tr5` đã được ghi nhận là chưa hỗ trợ | Không nhận diện giá; nhận diện điều hòa | Unsupported |
| natural-04 | `phong cho 2 nguoi` | Cú pháp số người không dấu đã được ghi nhận là chưa hỗ trợ | `soNguoi=null`; mô hình còn trả thừa `chỗ để xe`, `khép kín` | Unsupported |

Kết quả theo tiêu chí đầy đủ của bảng: **21 Pass, 2 Fail do tiện nghi dự đoán thừa, 3 Unsupported đã công bố**. Hai Fail là false positive ngoài yêu cầu của câu, không phải lỗi về trường được harness kiểm tra.

### 4.2 API đang chạy và truy vấn đơn giản/phức tạp

`GET /health` trả `status=ok`, `search=ready`, `recommendation=ready`, `rooms=450`, `userProfiles=74`. Gửi POST chỉ đọc đến `/parse-search` với câu kết hợp giá, số người, tiện nghi, landmark và bán kính cho kết quả: `minPrice=1.000.000`, `maxPrice=2.000.000`, `soNguoi=2`, `tienNghi=["wifi"]`, ICTU, `maxDistanceKm=3`. Các truy vấn riêng lẻ về giá, số người, tiện nghi, khu vực và landmark/bán kính cũng được kiểm tra trực tiếp qua API.

Kiểm thử này xác nhận phân tích ngôn ngữ thành bộ lọc. **Chưa xác nhận** kết quả truy vấn phòng thực tế, tính khoảng cách giữa tọa độ phòng và landmark, hoặc lọc/phân trang trên ASP.NET/SQL do web không chạy.

### 4.3 Đánh giá mô hình Search

Chạy script `AI/evaluation/evaluate_search_models.py` trong bản sao tạm; scikit-learn `1.6.1`. Precision/Recall/F1 của mô hình khu vực dùng macro-average để phản ánh các lớp khu vực; báo thêm weighted-average để đối chiếu. Amenity là phân loại đa nhãn nên dùng micro/macro Precision, Recall, F1; Accuracy không được script báo cáo.

| Mô hình | Dữ liệu train | Validation | Dữ liệu test | Accuracy | Precision | Recall | F1-score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Khu vực (area classifier) | 178 phòng | — | 60 phòng | 0,9333 | Macro 0,9545; weighted 1,0000 | Macro 0,8939; weighted 0,9333 | Macro 0,9173; weighted 0,9598 |
| Tiện nghi (multi-label) | 1.264 câu tổng hợp | 261 | 287 | Không được script báo cáo | Micro 1,0000 | Micro 1,0000 | Micro 1,0000; macro 1,0000 |

Corpus tiện nghi gồm **1.812 câu tổng hợp** với 12 nhãn, chia nhóm tổ hợp tiện nghi riêng giữa train/validation/test. Điểm 1,0 chỉ phản ánh corpus nhân tạo này, không đại diện truy vấn người dùng thật; hai tiện nghi dự đoán thừa trong demo là bằng chứng cần thận trọng. Đánh giá khu vực dùng split tham chiếu 25%; mức trùng lặp giữa dữ liệu huấn luyện model đã lưu và nguồn phòng không xác định, nên Accuracy không phải benchmark độc lập chắc chắn.

## 5. Recommendation System

### 5.1 Kiểm thử chức năng và xếp hạng

| Mã test case | Dữ liệu đầu vào | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|
| REC-NEW-01 | GET `/recommend/new-user?top_n=3` | Người dùng không có tương tác nhận cold-start fallback; không gắn nhãn cá nhân hóa | API trả `coldStart=true`, `model=popular_fallback`, 3 đề xuất | Pass |
| REC-KNOWN-01 | GET recommendation cho người dùng có lịch sử | Dùng profile và trả danh sách cá nhân hóa | API trả 10 phòng; top 3: phòng 97 (0,914834), 304 (0,912413), 347 (0,903087) | Pass |
| REC-RANK-01 | Kiểm tra điểm và `rank` từ API cho người dùng có lịch sử | Điểm cosine giảm dần, rank liên tục từ 1 | Điểm giảm dần; rank 1–10 liên tục | Pass |
| REC-UPDATE-01 | Fixture tạm: đổi tương tác từ phòng 1 sang phòng 4 | Hồ sơ và thứ tự gợi ý phản ánh sở thích mới | Top 3 đổi từ `[2,5,4]` thành `[2,1,5]`; không sử dụng/ghi DB thật | Pass |
| REC-SEEN-01 | Recommendation mặc định `exclude_seen=true` | Không trả phòng người dùng đã tương tác | So sánh response với interactions snapshot: không có phòng đã xem trong danh sách | Pass |
| REC-UNIT-01 | Unit tests: cold-start, visible-only, top-N, finite score, deterministic order, sync/clear profile | Các invariant Recommendation được giữ | Các bộ test liên quan đều đạt; 32/32 Recommendation tests Pass | Pass |

`REC-UPDATE-01` dùng fixture kiểm thử trong bộ nhớ, không phải kết quả thay đổi tài khoản thật. API recommendation đang hoạt động dùng snapshot CSV/model; không chứng minh dữ liệu hồ sơ được cập nhật theo DB production.

### 5.2 Metric benchmark Recommendation

Các số bên dưới được đọc từ artifact benchmark hiện có, không chạy lại các evaluator Content-Based/Collaborative vì chúng truy vấn danh sách tenant từ SQL và ghi output/model. Đây là kết quả offline trên snapshot interaction; không được diễn giải là đánh giá online hay dữ liệu người thuê thật.

| Mô hình | Train interactions | Test interactions | User đánh giá | Accuracy/F1 | Precision@10 | Recall@10 | HitRate@10 | NDCG@10 |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| Content-Based optimized (cosine) | 2.963 | 777 | 74 | Không phải metric ranking được script sử dụng | 0,03514 | 0,03531 | 0,33784 | 0,03827 |
| Collaborative implicit ALS | 2.964 | 776 | 73 | Không phải metric ranking được script sử dụng | 0,02603 | 0,02418 | 0,24658 | 0,02656 |

Không có Accuracy/F1 cho hai mô hình trong các evaluator này; không tự suy diễn các metric đó từ Precision@10/Recall@10. Snapshot có 3.740 interactions, 74 user; báo cáo hiện có cho biết **72/74 user và 3.726/3.740 interactions là demo data**. Không có timestamp nên split ngẫu nhiên có seed, không mô phỏng thứ tự thời gian. Kết quả Collaborative là challenger; metric xếp hạng thấp hơn Content-Based ở P@10, R@10, HitRate@10 và NDCG@10 trong benchmark được lưu.

## 6. Kết luận và giới hạn

1. Build ASP.NET và toàn bộ 70 unittest Python hiện có đều đạt; AI Search parser, API và Recommendation API có kiểm thử tự động.
2. Search API thực tế nhận đúng giá, số người, tiện nghi, khu vực, landmark và khoảng cách ở các truy vấn đã gửi. Bộ demo kiểm tra 23 trường hợp hỗ trợ theo assertion hiện có; rà soát output đầy đủ phát hiện **2 tiện nghi dương tính giả** (`bếp` cho câu chỉ nêu khu vực, `giường` cho câu chỉ nêu landmark).
3. Recommendation cold-start, cá nhân hóa, thứ tự điểm, cập nhật profile bằng fixture và loại phòng đã tương tác đã được kiểm tra; benchmark chỉ là offline trên snapshot chủ yếu gồm dữ liệu demo.
4. Đăng ký/đăng nhập, phân quyền HTTP, thao tác quản lý phòng, yêu thích, đánh giá, nhắn tin, đặt lịch và tìm phòng end-to-end trên web **chưa kiểm thử**. Nguyên nhân là web không chạy và không có DB test cô lập; thực hiện các POST lên DB thật sẽ vi phạm yêu cầu không làm thay đổi dữ liệu.
5. Để hoàn tất kiểm thử nghiệp vụ cho báo cáo, cần môi trường staging/test DB được phép ghi và tài khoản theo từng vai trò; sau đó có thể chạy E2E, xác minh DB trước/sau và dọn dữ liệu test theo quy trình được duyệt.

## 7. Nguồn kiểm thử và số liệu

- Bộ câu Search: [search_demo_queries.json](../AI/evaluation/search_demo_queries.json), [run_search_demo.py](../AI/evaluation/run_search_demo.py), [test_search_demo.py](../AI/evaluation/test_search_demo.py).
- Đánh giá Search: [evaluate_search_models.py](../AI/evaluation/evaluate_search_models.py); kết quả chạy lần này được lưu tạm ngoài workspace và đã dọn.
- Parser/API: [test_search_parser.py](../AI/api/test_search_parser.py), [test_recommendation_api.py](../AI/api/test_recommendation_api.py).
- Recommendation: [test_recommendation_service.py](../AI/recommendation/test_recommendation_service.py), [test_content_based.py](../AI/recommendation/test_content_based.py), [recommendation_demo.py](../AI/evaluation/recommendation_demo.py).
- Benchmark Recommendation đã lưu: [content_based_optimized_metrics.json](../AI/evaluation/content_based_optimized_metrics.json), [collaborative_metrics.json](../AI/evaluation/collaborative_metrics.json), [recommendation_final_report.md](../AI/evaluation/recommendation_final_report.md).
