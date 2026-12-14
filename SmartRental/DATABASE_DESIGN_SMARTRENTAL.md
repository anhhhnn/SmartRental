# THIẾT KẾ CƠ SỞ DỮ LIỆU SMARTRENTAL

## 1. Phạm vi và nguồn đối chiếu

Tài liệu này mô tả cấu trúc cơ sở dữ liệu hiện tại của dự án SmartRental tại thời điểm kiểm tra **13/12/2026**. Các nguồn đã được đọc và đối chiếu gồm:

- Toàn bộ lớp ánh xạ dữ liệu trong `Models` (không tính `ErrorViewModel` vì không phải entity).
- `Data/ApplicationDbContext.cs` và cấu hình đăng ký DbContext trong `Program.cs`.
- Toàn bộ file migration, file `*.Designer.cs` và `Migrations/ApplicationDbContextModelSnapshot.cs`.
- SQL script `ApplicationDbContext.sql` và sơ đồ `ApplicationDbContext.dgml` có sẵn trong repository (nguồn phụ).
- Catalog hệ thống của SQL Server `ADMIN-PC`, database `SmartRentalDB`, truy cập bằng Windows Authentication và chỉ thực hiện truy vấn đọc.

Kết quả kiểm tra EF Core:

- `dotnet ef migrations list --no-build`: nhận diện 12 migration.
- `dotnet ef migrations has-pending-model-changes --no-build`: **No changes have been made to the model since the last migration**.
- Database `SmartRentalDB` ở trạng thái `ONLINE`; 12 migration được EF nhận diện đều có trong `dbo.__EFMigrationsHistory`.
- Cấu trúc catalog thực tế khớp với ModelSnapshot về bảng, cột, kiểu dữ liệu, nullability, PK, FK và index.

### 1.1. Quy ước đọc tài liệu

- Tất cả bảng hiện nằm trong schema `dbo`; tên SQL đầy đủ có dạng `dbo.<TênBảng>`.
- `IDENTITY` nghĩa là cột tự tăng `IDENTITY(1,1)`.
- `DB: không có` nghĩa là SQL Server không có `DEFAULT constraint`. Giá trị khởi tạo trong C# chỉ được ghi rõ ở nơi có liên quan và **không phải** default của database.
- Các thuộc tính `[Required]`, `[StringLength]`, `[MaxLength]`, `[Range]` là validation/mapping ở tầng ứng dụng. Catalog thực tế **không có CHECK constraint**.
- `CASCADE`, `SET NULL`, `NO ACTION` là hành vi xóa thực tế của FK trong SQL Server. `DeleteBehavior.Restrict` của EF Core được SQL Server hiện thực bằng `NO ACTION`.

## 2. Tổng quan các bảng

Database thực tế có **20 bảng**:

| STT | Tên bảng SQL Server | Phân loại | Vai trò |
|---:|---|---|---|
| 1 | `dbo.Phongtros` | Nghiệp vụ | Tin đăng/phòng trọ |
| 2 | `dbo.TienNghis` | Nghiệp vụ | Danh mục tiện nghi |
| 3 | `dbo.PhongTienNghis` | Nghiệp vụ, trung gian | Gắn phòng trọ với tiện nghi |
| 4 | `dbo.YeuThichs` | Nghiệp vụ, trung gian | Phòng trọ người dùng yêu thích |
| 5 | `dbo.LichSuXems` | Nghiệp vụ, trung gian | Lịch sử xem phòng theo người dùng |
| 6 | `dbo.DanhGias` | Nghiệp vụ, trung gian | Đánh giá phòng theo người dùng |
| 7 | `dbo.PhongtroHinhAnhs` | Nghiệp vụ | Bộ ảnh của phòng trọ |
| 8 | `dbo.CuocTroChuyens` | Nghiệp vụ | Cuộc trò chuyện người thuê–chủ trọ |
| 9 | `dbo.TinNhans` | Nghiệp vụ | Tin nhắn trong cuộc trò chuyện |
| 10 | `dbo.ThongBaos` | Nghiệp vụ | Thông báo của người dùng |
| 11 | `dbo.LichXemPhongs` | Nghiệp vụ | Lịch hẹn xem phòng |
| 12 | `dbo.DiaDiems` | Nghiệp vụ | Danh mục địa điểm/mốc địa lý |
| 13 | `dbo.AspNetUsers` | ASP.NET Core Identity + mở rộng | Tài khoản; bổ sung `HoTen`, `DiaChi` |
| 14 | `dbo.AspNetRoles` | ASP.NET Core Identity | Vai trò |
| 15 | `dbo.AspNetRoleClaims` | ASP.NET Core Identity | Claim của vai trò |
| 16 | `dbo.AspNetUserClaims` | ASP.NET Core Identity | Claim của người dùng |
| 17 | `dbo.AspNetUserLogins` | ASP.NET Core Identity | Đăng nhập ngoài |
| 18 | `dbo.AspNetUserRoles` | ASP.NET Core Identity, trung gian | Gán vai trò cho người dùng |
| 19 | `dbo.AspNetUserTokens` | ASP.NET Core Identity | Token của người dùng |
| 20 | `dbo.__EFMigrationsHistory` | Hạ tầng EF Core | Lịch sử migration đã áp dụng |

## 3. Thiết kế chi tiết các bảng nghiệp vụ

### 3.1. `dbo.Phongtros`

Entity: `Phongtro`. PK: `PK_Phongtros (Id)`. Đây là bảng trung tâm của nghiệp vụ phòng trọ.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh phòng/tin đăng. |
| `TieuDe` | `nvarchar(200)` | NOT NULL | DB: không có | Tiêu đề; `[Required]`, tối đa 200 ký tự. |
| `DiaChi` | `nvarchar(max)` | NOT NULL | DB: không có | Địa chỉ; `[Required]`. |
| `Gia` | `decimal(18,2)` | NOT NULL | DB: không có | Giá phòng; `[Range]` ở ứng dụng yêu cầu từ 400.000, không có CHECK tại DB. |
| `DienTich` | `float(53)` | NOT NULL | DB: không có | Diện tích; `[Range]` ở ứng dụng yêu cầu từ 10, không có CHECK tại DB. |
| `MoTa` | `nvarchar(max)` | NULL | DB: không có | Mô tả phòng. |
| `HinhAnh` | `nvarchar(max)` | NULL | DB: không có | Đường dẫn ảnh theo thiết kế ban đầu; bộ ảnh mới nằm ở `PhongtroHinhAnhs`. |
| `NgayDang` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.Now` | Thời điểm đăng. |
| `TrangThai` | `bit` | NOT NULL | DB: không có; C#: `true` | Trạng thái khả dụng theo model. |
| `OwnerId` | `nvarchar(450)` | NULL | FK → `AspNetUsers.Id`; DB: không có | Chủ sở hữu tin; cho phép tin chưa gắn chủ. Xóa user: `NO ACTION`. |
| `IsVisible` | `bit` | NOT NULL | DB default `0`; C#: `true` | Điều khiển hiển thị độc lập với trạng thái khả dụng. Lưu ý default DB và C# khác nhau. |
| `SoLuongPhong` | `int` | NOT NULL | DB default `0`; C#: `1` | Số lượng phòng; `[Range(0, int.MaxValue)]` chỉ ở ứng dụng. Default DB và C# khác nhau. |
| `SoNguoiToiDa` | `int` | NOT NULL | DB default `2`; C#: `2` | Số người tối đa; `[Range(1, int.MaxValue)]` chỉ ở ứng dụng. |
| `KhuVuc` | `nvarchar(100)` | NOT NULL | DB: không có | Khu vực; `[Required]`, tối đa 100 ký tự. Migration đã backfill trước khi đổi sang NOT NULL. |
| `Latitude` | `float(53)` | NULL | DB: không có | Vĩ độ của phòng. |
| `Longitude` | `float(53)` | NULL | DB: không có | Kinh độ của phòng. |

Index: `IX_Phongtros_OwnerId (OwnerId)` không unique.

### 3.2. `dbo.TienNghis`

Entity: `TienNghi`. PK: `PK_TienNghis (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh tiện nghi. |
| `TenTienNghi` | `nvarchar(100)` | NOT NULL | DB: không có | Tên tiện nghi; `[Required]`, tối đa 100 ký tự. Không có unique index. |

### 3.3. `dbo.PhongTienNghis`

Entity: `PhongTienNghi`. Bảng nối N–N giữa phòng và tiện nghi.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `PhongtroId` | `int` | NOT NULL | PK(1), FK → `Phongtros.Id` | Phòng được gắn tiện nghi; xóa phòng: `CASCADE`. |
| `TienNghiId` | `int` | NOT NULL | PK(2), FK → `TienNghis.Id` | Tiện nghi được gắn; xóa tiện nghi: `CASCADE`. |

PK kết hợp: `PK_PhongTienNghis (PhongtroId, TienNghiId)`, bảo đảm một cặp phòng–tiện nghi không bị lặp. Index bổ sung: `IX_PhongTienNghis_TienNghiId`.

### 3.4. `dbo.YeuThichs`

Entity: `YeuThich`. Bảng liên kết người dùng–phòng có thuộc tính nghiệp vụ `NgayThem`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `UserId` | `nvarchar(450)` | NOT NULL | PK(1), FK → `AspNetUsers.Id` | Người dùng yêu thích; xóa user: `CASCADE`. |
| `PhongtroId` | `int` | NOT NULL | PK(2), FK → `Phongtros.Id` | Phòng được yêu thích; xóa phòng: `CASCADE`. |
| `NgayThem` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Thời điểm thêm yêu thích. |

PK kết hợp: `PK_YeuThichs (UserId, PhongtroId)`, nên một người chỉ có tối đa một bản ghi yêu thích cho mỗi phòng. Index: `IX_YeuThichs_PhongtroId`.

### 3.5. `dbo.LichSuXems`

Entity: `LichSuXem`. Bảng liên kết người dùng–phòng, lưu thống kê xem.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `UserId` | `nvarchar(450)` | NOT NULL | PK(1), FK → `AspNetUsers.Id` | Người xem; xóa user: `CASCADE`. |
| `PhongtroId` | `int` | NOT NULL | PK(2), FK → `Phongtros.Id` | Phòng được xem; xóa phòng: `CASCADE`. |
| `LanXemCuoi` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Lần xem gần nhất. |
| `SoLanXem` | `int` | NOT NULL | DB: không có; C#: `1` | Số lượt xem của cặp user–phòng; không có CHECK. |

PK kết hợp: `PK_LichSuXems (UserId, PhongtroId)`. Index: `IX_LichSuXems_PhongtroId`, `IX_LichSuXems_LanXemCuoi`.

### 3.6. `dbo.DanhGias`

Entity: `DanhGia`. Bảng liên kết người dùng–phòng, chứa nội dung đánh giá.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `UserId` | `nvarchar(450)` | NOT NULL | PK(1), FK → `AspNetUsers.Id` | Người đánh giá; xóa user: `CASCADE`. |
| `PhongtroId` | `int` | NOT NULL | PK(2), FK → `Phongtros.Id` | Phòng được đánh giá; xóa phòng: `CASCADE`. |
| `SoSao` | `int` | NOT NULL | DB: không có | Số sao; `[Range(1,5)]` chỉ ở ứng dụng, DB không có CHECK. |
| `NoiDung` | `nvarchar(1000)` | NULL | DB: không có | Nội dung đánh giá, tối đa 1.000 ký tự. |
| `NgayDanhGia` | `datetime2(7)` | NOT NULL | DB: không có | Thời điểm đánh giá. |
| `NgayCapNhat` | `datetime2(7)` | NULL | DB: không có | Thời điểm cập nhật đánh giá. |

PK kết hợp: `PK_DanhGias (UserId, PhongtroId)`, nên một người chỉ có tối đa một đánh giá cho mỗi phòng. Index: `IX_DanhGias_PhongtroId`, `IX_DanhGias_NgayDanhGia`.

### 3.7. `dbo.PhongtroHinhAnhs`

Entity: `PhongtroHinhAnh`. PK: `PK_PhongtroHinhAnhs (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh ảnh. |
| `PhongtroId` | `int` | NOT NULL | FK → `Phongtros.Id` | Phòng sở hữu ảnh; xóa phòng: `CASCADE`. |
| `DuongDan` | `nvarchar(500)` | NOT NULL | DB: không có | Đường dẫn ảnh; `[Required]`, tối đa 500 ký tự. |
| `ThuTu` | `int` | NOT NULL | DB: không có | Thứ tự hiển thị; không có CHECK. |
| `IsAnhChinh` | `bit` | NOT NULL | DB: không có; CLR mặc định `false` | Cờ ảnh chính. DB không có unique/filter index để bắt buộc chỉ một ảnh chính/phòng. |

Index không unique: `IX_PhongtroHinhAnhs_PhongtroId_ThuTu (PhongtroId, ThuTu)`.

### 3.8. `dbo.CuocTroChuyens`

Entity: `CuocTroChuyen`. PK: `PK_CuocTroChuyens (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh cuộc trò chuyện. |
| `PhongtroId` | `int` | NULL | FK → `Phongtros.Id` | Ngữ cảnh phòng; xóa phòng: `SET NULL`. |
| `NguoiThueId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người thuê tham gia; xóa user: `NO ACTION`. |
| `ChuTroId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Chủ trọ tham gia; xóa user: `NO ACTION`. |
| `NgayTao` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Thời điểm tạo. |
| `LanCapNhatCuoi` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Lần cập nhật cuối. |

Ràng buộc quan trọng: unique index `IX_CuocTroChuyens_NguoiThueId_ChuTroId (NguoiThueId, ChuTroId)` bảo đảm chỉ một cuộc trò chuyện cho mỗi cặp người thuê–chủ trọ, không phân biệt phòng. Index khác: `IX_CuocTroChuyens_ChuTroId`, `IX_CuocTroChuyens_PhongtroId`.

### 3.9. `dbo.TinNhans`

Entity: `TinNhan`. PK: `PK_TinNhans (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh tin nhắn. |
| `CuocTroChuyenId` | `int` | NOT NULL | FK → `CuocTroChuyens.Id` | Cuộc trò chuyện chứa tin; xóa cuộc trò chuyện: `CASCADE`. |
| `NguoiGuiId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người gửi; xóa user: `NO ACTION`. |
| `NoiDung` | `nvarchar(2000)` | NOT NULL | DB: không có | Nội dung; `[Required]`, tối đa 2.000 ký tự. |
| `NgayGui` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Thời điểm gửi. |
| `DaDoc` | `bit` | NOT NULL | DB: không có; CLR mặc định `false` | Trạng thái đã đọc. |
| `LoaiTinNhan` | `nvarchar(30)` | NOT NULL | DB: không có; C#: `"Thuong"` | Loại tin nhắn; tối đa 30 ký tự, không có CHECK/danh mục FK. |
| `PhongtroId` | `int` | NULL | FK → `Phongtros.Id` | Ngữ cảnh phòng của riêng tin nhắn; xóa phòng: `SET NULL`. |

Index: `IX_TinNhans_CuocTroChuyenId_NgayGui`, `IX_TinNhans_NguoiGuiId`, `IX_TinNhans_PhongtroId`; đều không unique.

### 3.10. `dbo.ThongBaos`

Entity: `ThongBao`. PK: `PK_ThongBaos (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh thông báo. |
| `UserId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người nhận; xóa user: `CASCADE`. |
| `TieuDe` | `nvarchar(200)` | NOT NULL | DB: không có | Tiêu đề; `[Required]`, tối đa 200 ký tự. |
| `NoiDung` | `nvarchar(1000)` | NOT NULL | DB: không có | Nội dung; `[Required]`, tối đa 1.000 ký tự. |
| `Loai` | `nvarchar(50)` | NOT NULL | DB: không có; C#: chuỗi rỗng | Loại thông báo; tối đa 50 ký tự, không có CHECK/danh mục FK. |
| `DaDoc` | `bit` | NOT NULL | DB: không có; CLR mặc định `false` | Trạng thái đã đọc. |
| `NgayTao` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Thời điểm tạo. |
| `Link` | `nvarchar(500)` | NULL | DB: không có | Liên kết điều hướng, tối đa 500 ký tự. |

Index không unique: `IX_ThongBaos_UserId_DaDoc_NgayTao (UserId, DaDoc, NgayTao)`.

### 3.11. `dbo.LichXemPhongs`

Entity: `LichXemPhong`. PK: `PK_LichXemPhongs (Id)`.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh lịch xem. |
| `PhongtroId` | `int` | NOT NULL | FK → `Phongtros.Id` | Phòng hẹn xem; xóa phòng: `CASCADE`. |
| `NguoiThueId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người thuê đặt lịch; xóa user: `NO ACTION`. |
| `ChuTroId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Chủ trọ nhận lịch; xóa user: `NO ACTION`. |
| `HoTen` | `nvarchar(150)` | NOT NULL | DB: không có | Họ tên liên hệ; `[Required]`, tối đa 150 ký tự. |
| `SoDienThoai` | `nvarchar(30)` | NULL | DB: không có | Số điện thoại liên hệ, tối đa 30 ký tự. |
| `ThoiGianXem` | `datetime2(7)` | NOT NULL | DB: không có | Thời gian hẹn xem. |
| `GhiChu` | `nvarchar(1000)` | NULL | DB: không có | Ghi chú, tối đa 1.000 ký tự. |
| `TrangThai` | `nvarchar(30)` | NOT NULL | DB: không có; C#: `ChoXacNhan` | Trạng thái. Hằng C# hiện có: `ChoXacNhan`, `DaDongY`, `BaoBan`, `DaHuy`; DB không có CHECK. |
| `NgayTao` | `datetime2(7)` | NOT NULL | DB: không có; C#: `DateTime.UtcNow` | Thời điểm tạo lịch. |
| `LyDoHuy` | `nvarchar(500)` | NULL | DB: không có | Lý do hủy, tối đa 500 ký tự. |

Index: `IX_LichXemPhongs_ChuTroId_TrangThai_ThoiGianXem`, `IX_LichXemPhongs_NguoiThueId`, `IX_LichXemPhongs_PhongtroId`; đều không unique.

### 3.12. `dbo.DiaDiems`

Entity: `DiaDiem`. PK: `PK_DiaDiems (Id)`. Bảng này độc lập, không có FK trong mô hình hiện tại.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc và ý nghĩa đã xác minh |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh địa điểm. |
| `Ten` | `nvarchar(200)` | NOT NULL | DB: không có | Tên địa điểm; `[Required]`, tối đa 200 ký tự. |
| `Loai` | `nvarchar(50)` | NULL | DB: không có | Loại địa điểm, tối đa 50 ký tự. |
| `DiaChi` | `nvarchar(300)` | NULL | DB: không có | Địa chỉ, tối đa 300 ký tự. |
| `Latitude` | `float(53)` | NOT NULL | DB: không có | Vĩ độ. |
| `Longitude` | `float(53)` | NOT NULL | DB: không có | Kinh độ. |
| `Alias` | `nvarchar(500)` | NULL | DB: không có | Bí danh/từ khóa, tối đa 500 ký tự. |
| `IsActive` | `bit` | NOT NULL | DB: không có; C#: `true` | Cờ hoạt động. |

Unique index: `IX_DiaDiems_Ten (Ten)`, bảo đảm tên địa điểm không trùng.

## 4. Các bảng ASP.NET Core Identity

### 4.1. `dbo.AspNetUsers`

Entity: `ApplicationUser : IdentityUser`. PK: `PK_AspNetUsers (Id)`. Hai trường `HoTen`, `DiaChi` là phần mở rộng của SmartRental; các trường còn lại thuộc Identity.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `Id` | `nvarchar(450)` | NOT NULL | PK | Định danh người dùng. |
| `HoTen` | `nvarchar(max)` | NULL | DB: không có | Họ tên mở rộng bởi SmartRental. |
| `DiaChi` | `nvarchar(max)` | NULL | DB: không có | Địa chỉ mở rộng bởi SmartRental. |
| `UserName` | `nvarchar(256)` | NULL | DB: không có | Tên đăng nhập. |
| `NormalizedUserName` | `nvarchar(256)` | NULL | DB: không có | Tên đăng nhập chuẩn hóa. Unique khi khác NULL. |
| `Email` | `nvarchar(256)` | NULL | DB: không có | Email. |
| `NormalizedEmail` | `nvarchar(256)` | NULL | DB: không có | Email chuẩn hóa; có index không unique. |
| `EmailConfirmed` | `bit` | NOT NULL | DB: không có | Cờ xác nhận email. |
| `PasswordHash` | `nvarchar(max)` | NULL | DB: không có | Mã băm mật khẩu. |
| `SecurityStamp` | `nvarchar(max)` | NULL | DB: không có | Security stamp. |
| `ConcurrencyStamp` | `nvarchar(max)` | NULL | DB: không có | Token kiểm soát đồng thời. |
| `PhoneNumber` | `nvarchar(max)` | NULL | DB: không có | Số điện thoại. |
| `PhoneNumberConfirmed` | `bit` | NOT NULL | DB: không có | Cờ xác nhận số điện thoại. |
| `TwoFactorEnabled` | `bit` | NOT NULL | DB: không có | Cờ bật xác thực hai yếu tố. |
| `LockoutEnd` | `datetimeoffset(7)` | NULL | DB: không có | Thời điểm kết thúc khóa tài khoản. |
| `LockoutEnabled` | `bit` | NOT NULL | DB: không có | Cờ cho phép khóa tài khoản. |
| `AccessFailedCount` | `int` | NOT NULL | DB: không có | Số lần truy cập thất bại. |

Index: `UserNameIndex` unique có filter `[NormalizedUserName] IS NOT NULL`; `EmailIndex` không unique trên `NormalizedEmail`.

### 4.2. `dbo.AspNetRoles`

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `Id` | `nvarchar(450)` | NOT NULL | PK | Định danh vai trò. |
| `Name` | `nvarchar(256)` | NULL | DB: không có | Tên vai trò. |
| `NormalizedName` | `nvarchar(256)` | NULL | DB: không có | Tên chuẩn hóa. |
| `ConcurrencyStamp` | `nvarchar(max)` | NULL | DB: không có | Token kiểm soát đồng thời. |

PK: `PK_AspNetRoles (Id)`. `RoleNameIndex` unique có filter `[NormalizedName] IS NOT NULL`.

### 4.3. `dbo.AspNetRoleClaims`

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh claim. |
| `RoleId` | `nvarchar(450)` | NOT NULL | FK → `AspNetRoles.Id` | Vai trò sở hữu claim; xóa role: `CASCADE`. |
| `ClaimType` | `nvarchar(max)` | NULL | DB: không có | Loại claim. |
| `ClaimValue` | `nvarchar(max)` | NULL | DB: không có | Giá trị claim. |

PK: `PK_AspNetRoleClaims (Id)`. Index: `IX_AspNetRoleClaims_RoleId`.

### 4.4. `dbo.AspNetUserClaims`

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `Id` | `int IDENTITY(1,1)` | NOT NULL | PK | Định danh claim. |
| `UserId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người dùng sở hữu claim; xóa user: `CASCADE`. |
| `ClaimType` | `nvarchar(max)` | NULL | DB: không có | Loại claim. |
| `ClaimValue` | `nvarchar(max)` | NULL | DB: không có | Giá trị claim. |

PK: `PK_AspNetUserClaims (Id)`. Index: `IX_AspNetUserClaims_UserId`.

### 4.5. `dbo.AspNetUserLogins`

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `LoginProvider` | `nvarchar(450)` | NOT NULL | PK(1) | Nhà cung cấp đăng nhập ngoài. |
| `ProviderKey` | `nvarchar(450)` | NOT NULL | PK(2) | Khóa tài khoản tại nhà cung cấp. |
| `ProviderDisplayName` | `nvarchar(max)` | NULL | DB: không có | Tên hiển thị nhà cung cấp. |
| `UserId` | `nvarchar(450)` | NOT NULL | FK → `AspNetUsers.Id` | Người dùng liên quan; xóa user: `CASCADE`. |

PK kết hợp: `PK_AspNetUserLogins (LoginProvider, ProviderKey)`. Index: `IX_AspNetUserLogins_UserId`.

### 4.6. `dbo.AspNetUserRoles`

Đây là bảng nối N–N giữa người dùng và vai trò.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `UserId` | `nvarchar(450)` | NOT NULL | PK(1), FK → `AspNetUsers.Id` | Người dùng; xóa user: `CASCADE`. |
| `RoleId` | `nvarchar(450)` | NOT NULL | PK(2), FK → `AspNetRoles.Id` | Vai trò; xóa role: `CASCADE`. |

PK kết hợp: `PK_AspNetUserRoles (UserId, RoleId)`. Index: `IX_AspNetUserRoles_RoleId`.

### 4.7. `dbo.AspNetUserTokens`

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ràng buộc/ý nghĩa |
|---|---|---|---|---|
| `UserId` | `nvarchar(450)` | NOT NULL | PK(1), FK → `AspNetUsers.Id` | Người dùng; xóa user: `CASCADE`. |
| `LoginProvider` | `nvarchar(450)` | NOT NULL | PK(2) | Nhà cung cấp token. |
| `Name` | `nvarchar(450)` | NOT NULL | PK(3) | Tên token. |
| `Value` | `nvarchar(max)` | NULL | DB: không có | Giá trị token. |

PK kết hợp: `PK_AspNetUserTokens (UserId, LoginProvider, Name)`.

## 5. Bảng hạ tầng EF Core

### 5.1. `dbo.__EFMigrationsHistory`

Bảng này do EF Core tạo và không phải entity nghiệp vụ/Identity trong ModelSnapshot.

| Trường | Kiểu SQL Server | NULL | Khóa/default | Ý nghĩa |
|---|---|---|---|---|
| `MigrationId` | `nvarchar(150)` | NOT NULL | PK | Mã migration đã áp dụng. |
| `ProductVersion` | `nvarchar(32)` | NOT NULL | DB: không có | Phiên bản EF Core tạo migration. |

PK: `PK___EFMigrationsHistory (MigrationId)`.

## 6. Quan hệ giữa các bảng

### 6.1. Quan hệ 1–1

**Không có quan hệ 1–1 nào được cấu hình hoặc được xác nhận trong ModelSnapshot/catalog hiện tại.**

### 6.2. Quan hệ 1–N

| Bảng cha | Bảng con/FK | Bắt buộc ở phía con | Khi xóa cha |
|---|---|---|---|
| `AspNetUsers` | `Phongtros.OwnerId` | Không | `NO ACTION` |
| `AspNetUsers` | `YeuThichs.UserId` | Có | `CASCADE` |
| `Phongtros` | `YeuThichs.PhongtroId` | Có | `CASCADE` |
| `AspNetUsers` | `LichSuXems.UserId` | Có | `CASCADE` |
| `Phongtros` | `LichSuXems.PhongtroId` | Có | `CASCADE` |
| `AspNetUsers` | `DanhGias.UserId` | Có | `CASCADE` |
| `Phongtros` | `DanhGias.PhongtroId` | Có | `CASCADE` |
| `Phongtros` | `PhongtroHinhAnhs.PhongtroId` | Có | `CASCADE` |
| `Phongtros` | `CuocTroChuyens.PhongtroId` | Không | `SET NULL` |
| `AspNetUsers` | `CuocTroChuyens.NguoiThueId` | Có | `NO ACTION` |
| `AspNetUsers` | `CuocTroChuyens.ChuTroId` | Có | `NO ACTION` |
| `CuocTroChuyens` | `TinNhans.CuocTroChuyenId` | Có | `CASCADE` |
| `AspNetUsers` | `TinNhans.NguoiGuiId` | Có | `NO ACTION` |
| `Phongtros` | `TinNhans.PhongtroId` | Không | `SET NULL` |
| `AspNetUsers` | `ThongBaos.UserId` | Có | `CASCADE` |
| `Phongtros` | `LichXemPhongs.PhongtroId` | Có | `CASCADE` |
| `AspNetUsers` | `LichXemPhongs.NguoiThueId` | Có | `NO ACTION` |
| `AspNetUsers` | `LichXemPhongs.ChuTroId` | Có | `NO ACTION` |
| `AspNetRoles` | `AspNetRoleClaims.RoleId` | Có | `CASCADE` |
| `AspNetUsers` | `AspNetUserClaims.UserId` | Có | `CASCADE` |
| `AspNetUsers` | `AspNetUserLogins.UserId` | Có | `CASCADE` |
| `AspNetUsers` | `AspNetUserTokens.UserId` | Có | `CASCADE` |

### 6.3. Quan hệ N–N và bảng trung gian

| Quan hệ logic N–N | Bảng trung gian | PK kết hợp | Thuộc tính bổ sung |
|---|---|---|---|
| `Phongtros` ↔ `TienNghis` | `PhongTienNghis` | (`PhongtroId`, `TienNghiId`) | Không |
| `AspNetUsers` ↔ `Phongtros` (yêu thích) | `YeuThichs` | (`UserId`, `PhongtroId`) | `NgayThem` |
| `AspNetUsers` ↔ `Phongtros` (lịch sử xem) | `LichSuXems` | (`UserId`, `PhongtroId`) | `LanXemCuoi`, `SoLanXem` |
| `AspNetUsers` ↔ `Phongtros` (đánh giá) | `DanhGias` | (`UserId`, `PhongtroId`) | `SoSao`, `NoiDung`, `NgayDanhGia`, `NgayCapNhat` |
| `AspNetUsers` ↔ `AspNetRoles` | `AspNetUserRoles` | (`UserId`, `RoleId`) | Không |

Các bảng có PK kết hợp khác: `AspNetUserLogins (LoginProvider, ProviderKey)` và `AspNetUserTokens (UserId, LoginProvider, Name)`. Chúng không phải bảng nối hai entity nghiệp vụ theo cùng cách với năm bảng trên.

## 7. Default, validation và ràng buộc cần phân biệt

### 7.1. Default vật lý trong SQL Server

Chỉ ba cột có `DEFAULT constraint` trong database thực tế:

| Bảng.cột | Default SQL Server |
|---|---|
| `Phongtros.IsVisible` | `0` (`false`) |
| `Phongtros.SoLuongPhong` | `0` |
| `Phongtros.SoNguoiToiDa` | `2` |

Các giá trị như `DateTime.UtcNow`, `DateTime.Now`, `true`, `1`, `"Thuong"`, `"ChoXacNhan"` trong model là initializer của C#. Chúng không xuất hiện dưới dạng `DEFAULT constraint`; câu INSERT trực tiếp bỏ qua các cột NOT NULL tương ứng sẽ không tự nhận các giá trị C# này.

### 7.2. Validation không phải CHECK constraint

Catalog xác nhận không có CHECK constraint. Vì vậy các quy tắc sau chỉ được model/application kiểm tra:

- `Phongtros.Gia >= 400000`.
- `Phongtros.DienTich >= 10`.
- `Phongtros.SoLuongPhong >= 0`.
- `Phongtros.SoNguoiToiDa >= 1`.
- `DanhGias.SoSao` trong khoảng 1–5.
- `LichXemPhongs.TrangThai` thuộc tập hằng trạng thái hiện có.
- `TinNhans.LoaiTinNhan`, `ThongBaos.Loai`, `PhongtroHinhAnhs.ThuTu` và số lượng ảnh chính không có CHECK/unique constraint riêng.

### 7.3. Unique constraint/index đã xác nhận

- `DiaDiems.Ten` là unique.
- Cặp `CuocTroChuyens (NguoiThueId, ChuTroId)` là unique.
- `AspNetUsers.NormalizedUserName` unique khi khác NULL.
- `AspNetRoles.NormalizedName` unique khi khác NULL.
- Các PK, bao gồm PK kết hợp, đương nhiên unique.

## 8. Đối chiếu migration và database thực tế

### 8.1. Migration EF nhận diện và đã áp dụng

| Thứ tự | Migration | Nội dung chính |
|---:|---|---|
| 1 | `20261002024055_InitialCreate` | Tạo `Phongtros` |
| 2 | `20261002033820_AddTienNghi` | Tạo `TienNghis`, `PhongTienNghis` |
| 3 | `20261002120125_AddIdentity` | Tạo 7 bảng Identity |
| 4 | `20261002134110_AddPhongtroOwner` | Thêm chủ sở hữu phòng |
| 5 | `20261003043329_CreateYeuThichTable` | Tạo/sửa chữa bảng `YeuThichs` theo cách idempotent |
| 6 | `20261003061350_AddLichSuXem` | Tạo `LichSuXems` |
| 7 | `20261003120000_AddDanhGia` | Tạo `DanhGias` |
| 8 | `20261004015616_AddRentalMessagingBookingAndImages` | Thêm ảnh, hội thoại, tin nhắn, thông báo, lịch xem và hai cột phòng |
| 9 | `20261004035027_ConsolidateConversationsByParticipants` | Gộp hội thoại theo cặp người tham gia, chuyển ngữ cảnh phòng sang tin nhắn |
| 10 | `20261009010340_AddSoNguoiToiDa` | Thêm số người tối đa |
| 11 | `20261009010517_AddPhongtroKhuVuc` | Thêm/backfill khu vực rồi đổi sang NOT NULL |
| 12 | `20261023094804_AddRoomCoordinatesAndLandmarks` | Thêm tọa độ phòng và bảng `DiaDiems` |

### 8.2. Bất thường lịch sử đã xác minh

1. File `20261002142810_AddYeuThich.cs` tồn tại nhưng không có file designer/metadata tương ứng, nên `dotnet ef migrations list` không nhận diện và database không ghi migration này trong `__EFMigrationsHistory`. Migration `20261003043329_CreateYeuThichTable` được viết để sửa tình huống đó và là migration thực tế đã áp dụng. Không cộng file `20261002142810` thành migration thứ 13.
2. `20261003120000_AddDanhGia.Designer.cs` chỉ chứa metadata tối thiểu và `BuildTargetModel` rỗng. Migration vẫn được nhận diện/đã áp dụng; ModelSnapshot cuối cùng và catalog thực tế đều chứa đầy đủ `DanhGias`.

### 8.3. Kết luận đối chiếu

- Không phát hiện bảng/cột/FK/index nghiệp vụ nào có trong ModelSnapshot nhưng thiếu ở `SmartRentalDB`.
- Không phát hiện bảng ứng dụng ngoài 19 bảng của model; bảng thêm duy nhất là `__EFMigrationsHistory` đúng theo cơ chế EF Core.
- Các default vật lý còn tồn tại đúng theo lịch sử migration, dù ModelSnapshot không cấu hình `HasDefaultValue` cho chúng.
- Không có model change đang chờ migration tại thời điểm kiểm tra.

## 9. ERD tổng thể bằng Mermaid

Đoạn mã dưới đây có thể dán vào Mermaid Live Editor hoặc trình render Markdown hỗ trợ Mermaid. `__EFMigrationsHistory` được đưa vào như một bảng độc lập vì không có FK với mô hình ứng dụng.

```mermaid
erDiagram
    AspNetUsers {
        nvarchar_450 Id PK
        nvarchar_max HoTen "NULL"
        nvarchar_max DiaChi "NULL"
        nvarchar_256 UserName "NULL"
        nvarchar_256 NormalizedUserName "NULL, UNIQUE"
        nvarchar_256 Email "NULL"
        nvarchar_256 NormalizedEmail "NULL"
        bit EmailConfirmed
        nvarchar_max PasswordHash "NULL"
        nvarchar_max SecurityStamp "NULL"
        nvarchar_max ConcurrencyStamp "NULL"
        nvarchar_max PhoneNumber "NULL"
        bit PhoneNumberConfirmed
        bit TwoFactorEnabled
        datetimeoffset_7 LockoutEnd "NULL"
        bit LockoutEnabled
        int AccessFailedCount
    }
    AspNetRoles {
        nvarchar_450 Id PK
        nvarchar_256 Name "NULL"
        nvarchar_256 NormalizedName "NULL, UNIQUE"
        nvarchar_max ConcurrencyStamp "NULL"
    }
    AspNetRoleClaims {
        int Id PK "IDENTITY"
        nvarchar_450 RoleId FK
        nvarchar_max ClaimType "NULL"
        nvarchar_max ClaimValue "NULL"
    }
    AspNetUserClaims {
        int Id PK "IDENTITY"
        nvarchar_450 UserId FK
        nvarchar_max ClaimType "NULL"
        nvarchar_max ClaimValue "NULL"
    }
    AspNetUserLogins {
        nvarchar_450 LoginProvider PK
        nvarchar_450 ProviderKey PK
        nvarchar_max ProviderDisplayName "NULL"
        nvarchar_450 UserId FK
    }
    AspNetUserRoles {
        nvarchar_450 UserId PK,FK
        nvarchar_450 RoleId PK,FK
    }
    AspNetUserTokens {
        nvarchar_450 UserId PK,FK
        nvarchar_450 LoginProvider PK
        nvarchar_450 Name PK
        nvarchar_max Value "NULL"
    }
    Phongtros {
        int Id PK "IDENTITY"
        nvarchar_200 TieuDe
        nvarchar_max DiaChi
        decimal_18_2 Gia
        float_53 DienTich
        nvarchar_max MoTa "NULL"
        nvarchar_max HinhAnh "NULL"
        datetime2_7 NgayDang
        bit TrangThai
        nvarchar_450 OwnerId FK "NULL"
        bit IsVisible "DEFAULT 0"
        int SoLuongPhong "DEFAULT 0"
        int SoNguoiToiDa "DEFAULT 2"
        nvarchar_100 KhuVuc
        float_53 Latitude "NULL"
        float_53 Longitude "NULL"
    }
    TienNghis {
        int Id PK "IDENTITY"
        nvarchar_100 TenTienNghi
    }
    PhongTienNghis {
        int PhongtroId PK,FK
        int TienNghiId PK,FK
    }
    YeuThichs {
        nvarchar_450 UserId PK,FK
        int PhongtroId PK,FK
        datetime2_7 NgayThem
    }
    LichSuXems {
        nvarchar_450 UserId PK,FK
        int PhongtroId PK,FK
        datetime2_7 LanXemCuoi
        int SoLanXem
    }
    DanhGias {
        nvarchar_450 UserId PK,FK
        int PhongtroId PK,FK
        int SoSao
        nvarchar_1000 NoiDung "NULL"
        datetime2_7 NgayDanhGia
        datetime2_7 NgayCapNhat "NULL"
    }
    PhongtroHinhAnhs {
        int Id PK "IDENTITY"
        int PhongtroId FK
        nvarchar_500 DuongDan
        int ThuTu
        bit IsAnhChinh
    }
    CuocTroChuyens {
        int Id PK "IDENTITY"
        int PhongtroId FK "NULL"
        nvarchar_450 NguoiThueId FK
        nvarchar_450 ChuTroId FK
        datetime2_7 NgayTao
        datetime2_7 LanCapNhatCuoi
    }
    TinNhans {
        int Id PK "IDENTITY"
        int CuocTroChuyenId FK
        int PhongtroId FK "NULL"
        nvarchar_450 NguoiGuiId FK
        nvarchar_2000 NoiDung
        datetime2_7 NgayGui
        bit DaDoc
        nvarchar_30 LoaiTinNhan
    }
    ThongBaos {
        int Id PK "IDENTITY"
        nvarchar_450 UserId FK
        nvarchar_200 TieuDe
        nvarchar_1000 NoiDung
        nvarchar_50 Loai
        bit DaDoc
        datetime2_7 NgayTao
        nvarchar_500 Link "NULL"
    }
    LichXemPhongs {
        int Id PK "IDENTITY"
        int PhongtroId FK
        nvarchar_450 NguoiThueId FK
        nvarchar_450 ChuTroId FK
        nvarchar_150 HoTen
        nvarchar_30 SoDienThoai "NULL"
        datetime2_7 ThoiGianXem
        nvarchar_1000 GhiChu "NULL"
        nvarchar_30 TrangThai
        datetime2_7 NgayTao
        nvarchar_500 LyDoHuy "NULL"
    }
    DiaDiems {
        int Id PK "IDENTITY"
        nvarchar_200 Ten "UNIQUE"
        nvarchar_50 Loai "NULL"
        nvarchar_300 DiaChi "NULL"
        float_53 Latitude
        float_53 Longitude
        nvarchar_500 Alias "NULL"
        bit IsActive
    }
    __EFMigrationsHistory {
        nvarchar_150 MigrationId PK
        nvarchar_32 ProductVersion
    }

    AspNetRoles ||--o{ AspNetRoleClaims : "RoleId (CASCADE)"
    AspNetUsers ||--o{ AspNetUserClaims : "UserId (CASCADE)"
    AspNetUsers ||--o{ AspNetUserLogins : "UserId (CASCADE)"
    AspNetUsers ||--o{ AspNetUserRoles : "UserId (CASCADE)"
    AspNetRoles ||--o{ AspNetUserRoles : "RoleId (CASCADE)"
    AspNetUsers ||--o{ AspNetUserTokens : "UserId (CASCADE)"

    AspNetUsers o|--o{ Phongtros : "OwnerId (NO ACTION)"
    Phongtros ||--o{ PhongTienNghis : "PhongtroId (CASCADE)"
    TienNghis ||--o{ PhongTienNghis : "TienNghiId (CASCADE)"
    AspNetUsers ||--o{ YeuThichs : "UserId (CASCADE)"
    Phongtros ||--o{ YeuThichs : "PhongtroId (CASCADE)"
    AspNetUsers ||--o{ LichSuXems : "UserId (CASCADE)"
    Phongtros ||--o{ LichSuXems : "PhongtroId (CASCADE)"
    AspNetUsers ||--o{ DanhGias : "UserId (CASCADE)"
    Phongtros ||--o{ DanhGias : "PhongtroId (CASCADE)"
    Phongtros ||--o{ PhongtroHinhAnhs : "PhongtroId (CASCADE)"
    Phongtros o|--o{ CuocTroChuyens : "PhongtroId (SET NULL)"
    AspNetUsers ||--o{ CuocTroChuyens : "NguoiThueId (NO ACTION)"
    AspNetUsers ||--o{ CuocTroChuyens : "ChuTroId (NO ACTION)"
    CuocTroChuyens ||--o{ TinNhans : "CuocTroChuyenId (CASCADE)"
    AspNetUsers ||--o{ TinNhans : "NguoiGuiId (NO ACTION)"
    Phongtros o|--o{ TinNhans : "PhongtroId (SET NULL)"
    AspNetUsers ||--o{ ThongBaos : "UserId (CASCADE)"
    Phongtros ||--o{ LichXemPhongs : "PhongtroId (CASCADE)"
    AspNetUsers ||--o{ LichXemPhongs : "NguoiThueId (NO ACTION)"
    AspNetUsers ||--o{ LichXemPhongs : "ChuTroId (NO ACTION)"
```

## 10. Kết luận dùng cho báo cáo

Thiết kế hiện tại dùng SQL Server và EF Core Code First. `Phongtros` là thực thể trung tâm; các chức năng tiện nghi, yêu thích, lịch sử xem và đánh giá được chuẩn hóa bằng bảng liên kết. Nhóm nhắn tin tách `CuocTroChuyens` và `TinNhans`; ảnh, thông báo, lịch xem phòng và địa điểm là các thực thể riêng. Xác thực/phân quyền sử dụng bảy bảng chuẩn của ASP.NET Core Identity, trong đó `AspNetUsers` được mở rộng hai thuộc tính hồ sơ. Cấu trúc thực tế khớp ModelSnapshot, không có model change chưa migration; tuy nhiên các validation `[Range]` và nhiều giá trị khởi tạo chỉ tồn tại ở tầng ứng dụng, không phải ràng buộc/default của SQL Server.
