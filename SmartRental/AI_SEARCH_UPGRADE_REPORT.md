# BÁO CÁO NÂNG CẤP AI SEARCH – SMARTRENTAL

Ngày đánh giá: 13/12/2026  
Phạm vi: `D:\aspc#\git_projec\repo\SmartRental`

## 1. Tóm tắt kết quả

AI Search đã được nâng cấp trực tiếp trên dự án chính, không dùng LLM/API trả phí và không thay đổi dữ liệu nghiệp vụ SQL Server. Ba trường cũ về tiện nghi vẫn tương thích; API bổ sung hai trường tùy chọn `excludedAmenities` và `amenityMatchMode` để biểu diễn phủ định và OR mà không diễn giải sai thành điều kiện bắt buộc.

| Chỉ số | Trước nâng cấp | Sau nâng cấp |
|---|---:|---:|
| Bộ 26 truy vấn – đạt | 21 | 26 |
| Bộ 26 truy vấn – không đạt | 2 | 0 |
| Bộ 26 truy vấn – chưa hỗ trợ | 3 | 0 |
| Tỷ lệ đạt toàn bộ | 80,77% | 100% |
| Bộ mở rộng độc lập | Chưa có | 127/127 đạt |
| API FastAPI trên bộ mở rộng | Chưa có | 127/127 đạt |
| False positive tiện nghi trên test mô hình | Không được báo cáo | 1 |
| Accuracy mô hình khu vực tham chiếu | 93,33% | 93,33% |

Số liệu “trước” 21/2/3 là baseline được giao trong yêu cầu. Khi chạy runner cũ trên worktree trước khi sửa, runner báo 23/26 đạt và 3 chưa hỗ trợ vì nó chỉ kiểm tra `tienNghiContains`, không xem tiện nghi thừa là lỗi. Runner mới so sánh nghiêm ngặt toàn bộ payload nên không còn lỗ hổng đánh giá này.

## 2. Nguyên nhân từng lỗi

### 2.1. Nhận diện thừa tiện nghi

- Ngưỡng chung 0,25 quá thấp. Trước nâng cấp, “phòng khu Đồng Quang” cho xác suất `bếp=0,4369`; “tim tro gan ngoai ngu 2km” cho `giường=0,9318`; “phong cho 2 nguoi” cho `chỗ để xe=0,4261` và `khép kín=0,3622`.
- Corpus cũ có 1.812 mẫu nhưng chỉ 24 mẫu không có tiện nghi (1,32%). Phần lớn mẫu được sinh từ cùng sáu khuôn câu và các tổ hợp 1–3 nhãn, làm mô hình học thiên lệch rằng gần như câu nào cũng phải có tiện nghi.
- TF-IDF unigram/bigram học tương quan giả giữa các từ phổ biến trong câu và nhãn. Với truy vấn ngoài phân phối, Logistic Regression vẫn trả xác suất dương dù không có bằng chứng từ vựng trực tiếp.
- Test cũ chỉ yêu cầu danh sách “có chứa” nhãn đúng, nên một kết quả vừa có nhãn đúng vừa có nhãn thừa vẫn được đánh dấu đạt.

Khắc phục: chuẩn hóa chung, bổ sung hard negatives và câu đa điều kiện, chọn ngưỡng theo validation là 0,50 và dùng cổng bằng chứng từ điển. Một nhãn chỉ được trả về khi câu có alias hợp lệ **và** xác suất ML đạt ngưỡng.

### 2.2. Mất khu vực trong câu phức tạp

Classifier cũ nhận `Đồng Quang` với xác suất 0,3926, thấp hơn ngưỡng khu vực 0,55, vì giá và nhiều tiện nghi làm loãng đặc trưng. Khắc phục bằng cách ưu tiên đối sánh rõ ràng toàn bộ 21 khu vực (có/không dấu), sau đó mới dùng classifier làm fallback có kiểm soát. Khu vực rõ ràng vẫn được giữ khi câu đồng thời có địa điểm tham chiếu.

### 2.3. Không hiểu giá viết tắt

Regex cũ chỉ nhận số nguyên/thập phân đứng trước `tr` hoặc `triệu`; không có parser đơn vị và không hiểu phần sau `tr`. Parser mới nhận `1tr5`, `1tr500`, `1,5tr`, `1.5tr`, `1500k`, `800k`, `2 củ`, `1 triệu rưỡi`, khoảng giá, cận dưới và cận trên. `km`, `m` và số người được tách bằng pattern riêng nên không bị xem là tiền.

### 2.4. Không hiểu số người không dấu

Regex cũ tìm đúng chuỗi Unicode `người`. Parser mới chạy sau chuẩn hóa và nhận cả chữ số lẫn số bằng chữ từ một đến mười, ví dụ `2 nguoi` và `hai người`.

### 2.5. Khoảng cách, phủ định và OR

Khoảng cách cũ chỉ nhận km. Parser mới nhận km, m, mét và đổi m sang km. API cũ không biểu diễn phủ định/OR; hai trường mở rộng tương thích ngược được thêm:

- `excludedAmenities`: tiện nghi phải loại trừ.
- `amenityMatchMode`: `all` hoặc `any`.

“không cần tủ lạnh” được xem là không bắt buộc và không tạo bộ lọc; “không có điều hòa” tạo bộ lọc loại trừ; “wifi hoặc điều hòa” dùng chế độ `any`.

## 3. Quy trình trước và sau nâng cấp

### Trước

`Query thô → regex giá/người/km rời rạc → area classifier → amenity classifier ngưỡng 0,25 → FastAPI → MVC áp dụng tất cả tiện nghi theo AND → EF Core/SQL Server → Haversine trong bộ nhớ → phân trang`

### Sau

`Query thô → chuẩn hóa tiếng Việt dùng chung → parser tiền/người/khoảng cách → từ điển khu vực và địa danh ưu tiên đề cập rõ ràng → phân tích ý định tiện nghi (bắt buộc/không bắt buộc/loại trừ/OR) → cổng alias + TF-IDF/Logistic Regression ngưỡng validation 0,50 → FastAPI payload tương thích ngược → MVC áp dụng AND/OR/NOT → EF Core/SQL Server → Haversine → sắp xếp và phân trang`

## 4. Dữ liệu huấn luyện

| Thuộc tính | Trước | Sau |
|---|---:|---:|
| Tổng mẫu | 1.812 | 3.944 |
| Train | 1.264 | 2.753 |
| Validation | 261 | 569 |
| Test | 287 | 622 |
| Mẫu không tiện nghi | 24 | 70 |
| Mẫu 1 / 2 / 3 tiện nghi | 72 / 396 / 1.320 | 156 / 858 / 2.860 |
| Số nhãn | 12 | 12 |
| Support mỗi nhãn | Không đồng đều trong test cũ | 871 trong toàn corpus |
| Trùng query sau chuẩn hóa | Chưa kiểm soát | 0 |
| Giao nhau query giữa split | Chưa báo cáo | 0 |

Hard negatives gồm truy vấn chỉ có khu vực, giá, người, địa danh/khoảng cách, câu không dấu và câu không yêu cầu tiện nghi. Split theo group tổ hợp và kiểm tra lại chuỗi chuẩn hóa để ngăn cùng query xuất hiện ở hai split.

## 5. Thực nghiệm ngưỡng trên validation

| Ngưỡng | Precision micro | Recall micro | F1 micro | F1 macro | FP | FN |
|---:|---:|---:|---:|---:|---:|---:|
| 0,25 | 0,998048 | 1,000000 | 0,999023 | 0,998965 | 3 | 0 |
| 0,35 | 0,998698 | 1,000000 | 0,999349 | 0,999282 | 2 | 0 |
| 0,45 | 0,998698 | 1,000000 | 0,999349 | 0,999282 | 2 | 0 |
| **0,50** | **0,998698** | **1,000000** | **0,999349** | **0,999282** | **2** | **0** |
| 0,60 | 0,998697 | 0,999348 | 0,999022 | 0,998990 | 2 | 1 |
| 0,70 | 0,999346 | 0,996741 | 0,998042 | 0,997994 | 1 | 5 |

Chọn 0,50 vì đồng hạng F1 tốt nhất với 0,35/0,45, giữ Recall 1,00 và có biên cao nhất trong nhóm đồng hạng; từ 0,60 bắt đầu phát sinh false negative. Ngưỡng được chọn hoàn toàn từ validation, không dùng 26 truy vấn hay bộ mở rộng.

Trên test giữ riêng: Precision micro = 0,999380; Recall micro = 1,00; Micro F1 = 0,999690; Macro F1 = 0,999754; FP = 1; FN = 0. Nhãn `ban công` có precision 0,994118 và F1 0,997050; 11 nhãn còn lại đạt precision/recall/F1 = 1,00 trong artifact metrics. Đây là corpus tổng hợp có cấu trúc, vì vậy không được diễn giải thành độ chính xác 100% trên mọi truy vấn thực tế.

## 6. Kết quả kiểm thử

### 6.1. Bộ 26 truy vấn ban đầu

- Đạt: 26.
- Không đạt: 0.
- Chưa hỗ trợ: 0.
- Runner kiểm tra chính xác cả 9 trường, kể cả danh sách rỗng và giá trị `null`.
- Ba ca trước đây chưa hỗ trợ (`combined-03`, `natural-03`, `natural-04`) đều đã chuyển thành ca hỗ trợ và đạt.

### 6.2. Bộ mở rộng

- 127 truy vấn độc lập với CSV huấn luyện.
- 127/127 parser đạt; 127/127 gọi qua FastAPI `TestClient` đạt.
- Bao phủ giá, người, 12 tiện nghi, 21 khu vực, 5 trường/địa danh, m/km, không dấu, viết tắt, nhiều điều kiện, không tiện nghi, phủ định, OR, mơ hồ và ngoài phạm vi.
- Mỗi ca so sánh toàn bộ payload, không dùng phép kiểm tra “contains”.

### 6.3. Thời gian phản hồi

Trên máy kiểm thử hiện tại, 127 truy vấn:

- Parser trực tiếp: mean khoảng 3,0 ms; median khoảng 2,2 ms; p95 khoảng 6,4 ms.
- FastAPI `TestClient` round-trip: mean khoảng 7,9 ms; median khoảng 7,0 ms; p95 khoảng 11,2 ms.

Đây là phép đo trong tiến trình, không bao gồm độ trễ mạng thật hoặc tải đồng thời production.

### 6.4. Tích hợp website

- ASP.NET model nhận đúng toàn bộ trường cũ và hai trường mới.
- Giá dùng `>=`/`<=`; sức chứa dùng `SoNguoiToiDa >= yêu cầu`.
- Khu vực được chuẩn hóa qua `ThaiNguyenAreas`.
- Tiện nghi bắt buộc hỗ trợ AND/OR; tiện nghi loại trừ dùng NOT.
- Landmark được đối chiếu tên/alias đang active; khi thiếu landmark, hệ thống trả danh sách rỗng an toàn.
- Các filter SQL chạy trước; Haversine chuẩn với bán kính Trái Đất 6.371 km chạy trên ứng viên có tọa độ; lọc bán kính, sắp xếp rồi mới phân trang.
- `AiSearchService` giữ timeout 5 giây và trả `null` an toàn khi timeout, HTTP lỗi hoặc JSON lỗi; giao diện chuyển sang bộ lọc thường.
- `dotnet build --no-restore`: thành công, 0 warning, 0 error.

Không chạy mutation hay seed lên SQL Server trong đợt đánh giá này. Recommendation System không bị thay đổi bởi phần nâng cấp AI Search.

## 7. Danh sách file AI Search đã chỉnh sửa/tạo mới

- `AI/search_nlp.py` – chuẩn hóa dùng chung, từ điển khu vực/tiện nghi, phân tích intent.
- `AI/api/main.py` – parser giá/người/khoảng cách, hybrid khu vực/tiện nghi, payload mở rộng.
- `AI/evaluation/evaluate_search_models.py` – corpus mới, chống leakage, thực nghiệm ngưỡng và metrics FP/FN.
- `AI/DATA/amenity_search_queries.csv` – 3.944 mẫu sau tái tạo.
- `AI/models/amenity_model.pkl`, `AI/models/model_metadata.json` – mô hình và metadata mới.
- `AI/evaluation/search_model_metrics.json` – số liệu đầy đủ theo nhãn/micro/macro.
- `AI/evaluation/run_search_demo.py`, `AI/evaluation/search_demo_queries.json` – strict regression 26 ca.
- `AI/evaluation/test_search_extended.py` – 127 truy vấn mở rộng.
- `AI/evaluation/evaluate_search_upgrade.py`, `AI/evaluation/search_upgrade_results.json` – runner tổng hợp và benchmark API.
- `ViewModels/AiSearchModels.cs`, `Services/AiSearchService.cs` – contract .NET tương thích ngược.
- `Controllers/PhongtroController.cs` – áp dụng AND/OR/NOT đúng ý định.
- `Views/Phongtro/Index.cshtml` – hiển thị tiêu chí OR và loại trừ.
- `run-dev.ps1` – chọn Python tương thích, tránh lỗi đường dẫn có `#` và ghi log startup FastAPI.
- `AI_SEARCH_UPGRADE_REPORT.md` – báo cáo này.

Các file recommendation và quản trị đã có thay đổi chưa commit từ trước; chúng được bảo toàn. Các artifact trước huấn luyện được sao lưu tại `AI/models/backups/pre_ai_search_upgrade_20261213/` (thư mục model backup bị Git ignore).

## 8. Hạn chế còn lại

- “Giá rẻ” không được tự đổi thành một mức tiền tùy ý vì không có chính sách ngân sách rõ ràng.
- Từ điển hiện tập trung vào 21 khu vực, 5 địa danh và 12 tiện nghi có trong hệ thống; tên mới cần cập nhật từ điển/seed và dữ liệu huấn luyện.
- Phủ định/OR hỗ trợ các cấu trúc phổ biến, chưa phải parser logic lồng nhau tổng quát.
- Accuracy khu vực 93,33% là đánh giá tham chiếu trên `rooms.csv`; nguồn huấn luyện ban đầu của `area_model.pkl` không được lưu nên chưa thể loại trừ hoàn toàn overlap. Đối sánh khu vực rõ ràng giảm phụ thuộc vào hạn chế này trong production.
- Metric tiện nghi 1,00 trên test tổng hợp không thay thế giám sát truy vấn người dùng thật. Nên thu thập log đã ẩn danh, gán nhãn thủ công và xây dựng một test set thực tế độc lập.
- Chưa có test project .NET riêng để chạy integration với SQL Server thật; phần EF/Haversine được rà soát tĩnh và xác nhận bằng build. Không truy cập/chỉnh sửa dữ liệu nghiệp vụ để tạo số liệu giả.

## 9. Hướng dẫn chạy lại

Yêu cầu Python có các package trong `AI/api/requirements.txt` (môi trường đã dùng: Python 3.13.7, scikit-learn 1.6.1).

```powershell
# Huấn luyện lại, chọn ngưỡng từ validation và sinh metrics
python AI/evaluation/evaluate_search_models.py

# Hồi quy 26 truy vấn
python AI/evaluation/run_search_demo.py

# Bộ mở rộng strict
python AI/evaluation/test_search_extended.py

# API + benchmark + artifact tổng hợp
python AI/evaluation/evaluate_search_upgrade.py

# Toàn bộ unit test FastAPI/recommendation hiện có
python -m unittest discover -s AI/api -p "test_*.py" -v
python -m unittest discover -s AI/recommendation -p "test_*.py" -v

# Kiểm tra ASP.NET Core
dotnet build --no-restore
dotnet test --no-restore
```

Nguồn số liệu máy đọc được:

- `AI/evaluation/search_model_metrics.json`
- `AI/evaluation/search_upgrade_results.json`
