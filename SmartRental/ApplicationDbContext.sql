IF OBJECT_ID(N'[__EFMigrationsHistory]') IS NULL
BEGIN
    CREATE TABLE [__EFMigrationsHistory] (
        [MigrationId] nvarchar(150) NOT NULL,
        [ProductVersion] nvarchar(32) NOT NULL,
        CONSTRAINT [PK___EFMigrationsHistory] PRIMARY KEY ([MigrationId])
    );
END;
GO

BEGIN TRANSACTION;
IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002024055_InitialCreate'
)
BEGIN
    CREATE TABLE [Phongtros] (
        [Id] int NOT NULL IDENTITY,
        [TieuDe] nvarchar(200) NOT NULL,
        [DiaChi] nvarchar(max) NOT NULL,
        [Gia] decimal(18,2) NOT NULL,
        [DienTich] float NOT NULL,
        [MoTa] nvarchar(max) NULL,
        [HinhAnh] nvarchar(max) NULL,
        [NgayDang] datetime2 NOT NULL,
        [TrangThai] bit NOT NULL,
        CONSTRAINT [PK_Phongtros] PRIMARY KEY ([Id])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002024055_InitialCreate'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261002024055_InitialCreate', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002033820_AddTienNghi'
)
BEGIN
    CREATE TABLE [TienNghis] (
        [Id] int NOT NULL IDENTITY,
        [TenTienNghi] nvarchar(100) NOT NULL,
        CONSTRAINT [PK_TienNghis] PRIMARY KEY ([Id])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002033820_AddTienNghi'
)
BEGIN
    CREATE TABLE [PhongTienNghis] (
        [PhongtroId] int NOT NULL,
        [TienNghiId] int NOT NULL,
        CONSTRAINT [PK_PhongTienNghis] PRIMARY KEY ([PhongtroId], [TienNghiId]),
        CONSTRAINT [FK_PhongTienNghis_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE CASCADE,
        CONSTRAINT [FK_PhongTienNghis_TienNghis_TienNghiId] FOREIGN KEY ([TienNghiId]) REFERENCES [TienNghis] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002033820_AddTienNghi'
)
BEGIN
    CREATE INDEX [IX_PhongTienNghis_TienNghiId] ON [PhongTienNghis] ([TienNghiId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002033820_AddTienNghi'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261002033820_AddTienNghi', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetRoles] (
        [Id] nvarchar(450) NOT NULL,
        [Name] nvarchar(256) NULL,
        [NormalizedName] nvarchar(256) NULL,
        [ConcurrencyStamp] nvarchar(max) NULL,
        CONSTRAINT [PK_AspNetRoles] PRIMARY KEY ([Id])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetUsers] (
        [Id] nvarchar(450) NOT NULL,
        [HoTen] nvarchar(max) NULL,
        [DiaChi] nvarchar(max) NULL,
        [UserName] nvarchar(256) NULL,
        [NormalizedUserName] nvarchar(256) NULL,
        [Email] nvarchar(256) NULL,
        [NormalizedEmail] nvarchar(256) NULL,
        [EmailConfirmed] bit NOT NULL,
        [PasswordHash] nvarchar(max) NULL,
        [SecurityStamp] nvarchar(max) NULL,
        [ConcurrencyStamp] nvarchar(max) NULL,
        [PhoneNumber] nvarchar(max) NULL,
        [PhoneNumberConfirmed] bit NOT NULL,
        [TwoFactorEnabled] bit NOT NULL,
        [LockoutEnd] datetimeoffset NULL,
        [LockoutEnabled] bit NOT NULL,
        [AccessFailedCount] int NOT NULL,
        CONSTRAINT [PK_AspNetUsers] PRIMARY KEY ([Id])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetRoleClaims] (
        [Id] int NOT NULL IDENTITY,
        [RoleId] nvarchar(450) NOT NULL,
        [ClaimType] nvarchar(max) NULL,
        [ClaimValue] nvarchar(max) NULL,
        CONSTRAINT [PK_AspNetRoleClaims] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_AspNetRoleClaims_AspNetRoles_RoleId] FOREIGN KEY ([RoleId]) REFERENCES [AspNetRoles] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetUserClaims] (
        [Id] int NOT NULL IDENTITY,
        [UserId] nvarchar(450) NOT NULL,
        [ClaimType] nvarchar(max) NULL,
        [ClaimValue] nvarchar(max) NULL,
        CONSTRAINT [PK_AspNetUserClaims] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_AspNetUserClaims_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetUserLogins] (
        [LoginProvider] nvarchar(450) NOT NULL,
        [ProviderKey] nvarchar(450) NOT NULL,
        [ProviderDisplayName] nvarchar(max) NULL,
        [UserId] nvarchar(450) NOT NULL,
        CONSTRAINT [PK_AspNetUserLogins] PRIMARY KEY ([LoginProvider], [ProviderKey]),
        CONSTRAINT [FK_AspNetUserLogins_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetUserRoles] (
        [UserId] nvarchar(450) NOT NULL,
        [RoleId] nvarchar(450) NOT NULL,
        CONSTRAINT [PK_AspNetUserRoles] PRIMARY KEY ([UserId], [RoleId]),
        CONSTRAINT [FK_AspNetUserRoles_AspNetRoles_RoleId] FOREIGN KEY ([RoleId]) REFERENCES [AspNetRoles] ([Id]) ON DELETE CASCADE,
        CONSTRAINT [FK_AspNetUserRoles_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE TABLE [AspNetUserTokens] (
        [UserId] nvarchar(450) NOT NULL,
        [LoginProvider] nvarchar(450) NOT NULL,
        [Name] nvarchar(450) NOT NULL,
        [Value] nvarchar(max) NULL,
        CONSTRAINT [PK_AspNetUserTokens] PRIMARY KEY ([UserId], [LoginProvider], [Name]),
        CONSTRAINT [FK_AspNetUserTokens_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE INDEX [IX_AspNetRoleClaims_RoleId] ON [AspNetRoleClaims] ([RoleId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    EXEC(N'CREATE UNIQUE INDEX [RoleNameIndex] ON [AspNetRoles] ([NormalizedName]) WHERE [NormalizedName] IS NOT NULL');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE INDEX [IX_AspNetUserClaims_UserId] ON [AspNetUserClaims] ([UserId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE INDEX [IX_AspNetUserLogins_UserId] ON [AspNetUserLogins] ([UserId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE INDEX [IX_AspNetUserRoles_RoleId] ON [AspNetUserRoles] ([RoleId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    CREATE INDEX [EmailIndex] ON [AspNetUsers] ([NormalizedEmail]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    EXEC(N'CREATE UNIQUE INDEX [UserNameIndex] ON [AspNetUsers] ([NormalizedUserName]) WHERE [NormalizedUserName] IS NOT NULL');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002120125_AddIdentity'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261002120125_AddIdentity', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002134110_AddPhongtroOwner'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [OwnerId] nvarchar(450) NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002134110_AddPhongtroOwner'
)
BEGIN
    CREATE INDEX [IX_Phongtros_OwnerId] ON [Phongtros] ([OwnerId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002134110_AddPhongtroOwner'
)
BEGIN
    ALTER TABLE [Phongtros] ADD CONSTRAINT [FK_Phongtros_AspNetUsers_OwnerId] FOREIGN KEY ([OwnerId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261002134110_AddPhongtroOwner'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261002134110_AddPhongtroOwner', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003043329_CreateYeuThichTable'
)
BEGIN
    IF OBJECT_ID(N'[dbo].[YeuThichs]', N'U') IS NULL
    BEGIN
        CREATE TABLE [dbo].[YeuThichs] (
            [UserId] nvarchar(450) NOT NULL,
            [PhongtroId] int NOT NULL,
            [NgayThem] datetime2 NOT NULL,
            CONSTRAINT [PK_YeuThichs] PRIMARY KEY ([UserId], [PhongtroId]),
            CONSTRAINT [FK_YeuThichs_AspNetUsers_UserId]
                FOREIGN KEY ([UserId]) REFERENCES [dbo].[AspNetUsers] ([Id]) ON DELETE CASCADE,
            CONSTRAINT [FK_YeuThichs_Phongtros_PhongtroId]
                FOREIGN KEY ([PhongtroId]) REFERENCES [dbo].[Phongtros] ([Id]) ON DELETE CASCADE
        );

        CREATE INDEX [IX_YeuThichs_PhongtroId]
            ON [dbo].[YeuThichs] ([PhongtroId]);
    END;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003043329_CreateYeuThichTable'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261003043329_CreateYeuThichTable', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003061350_AddLichSuXem'
)
BEGIN
    CREATE TABLE [LichSuXems] (
        [UserId] nvarchar(450) NOT NULL,
        [PhongtroId] int NOT NULL,
        [LanXemCuoi] datetime2 NOT NULL,
        [SoLanXem] int NOT NULL,
        CONSTRAINT [PK_LichSuXems] PRIMARY KEY ([UserId], [PhongtroId]),
        CONSTRAINT [FK_LichSuXems_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE,
        CONSTRAINT [FK_LichSuXems_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003061350_AddLichSuXem'
)
BEGIN
    CREATE INDEX [IX_LichSuXems_LanXemCuoi] ON [LichSuXems] ([LanXemCuoi]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003061350_AddLichSuXem'
)
BEGIN
    CREATE INDEX [IX_LichSuXems_PhongtroId] ON [LichSuXems] ([PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003061350_AddLichSuXem'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261003061350_AddLichSuXem', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003120000_AddDanhGia'
)
BEGIN
    CREATE TABLE [DanhGias] (
        [UserId] nvarchar(450) NOT NULL,
        [PhongtroId] int NOT NULL,
        [SoSao] int NOT NULL,
        [NoiDung] nvarchar(1000) NULL,
        [NgayDanhGia] datetime2 NOT NULL,
        [NgayCapNhat] datetime2 NULL,
        CONSTRAINT [PK_DanhGias] PRIMARY KEY ([UserId], [PhongtroId]),
        CONSTRAINT [FK_DanhGias_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE,
        CONSTRAINT [FK_DanhGias_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003120000_AddDanhGia'
)
BEGIN
    CREATE INDEX [IX_DanhGias_PhongtroId] ON [DanhGias] ([PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003120000_AddDanhGia'
)
BEGIN
    CREATE INDEX [IX_DanhGias_NgayDanhGia] ON [DanhGias] ([NgayDanhGia]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261003120000_AddDanhGia'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261003120000_AddDanhGia', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [IsVisible] bit NOT NULL DEFAULT CAST(0 AS bit);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [SoLuongPhong] int NOT NULL DEFAULT 0;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE TABLE [CuocTroChuyens] (
        [Id] int NOT NULL IDENTITY,
        [PhongtroId] int NULL,
        [NguoiThueId] nvarchar(450) NOT NULL,
        [ChuTroId] nvarchar(450) NOT NULL,
        [NgayTao] datetime2 NOT NULL,
        [LanCapNhatCuoi] datetime2 NOT NULL,
        CONSTRAINT [PK_CuocTroChuyens] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_CuocTroChuyens_AspNetUsers_ChuTroId] FOREIGN KEY ([ChuTroId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION,
        CONSTRAINT [FK_CuocTroChuyens_AspNetUsers_NguoiThueId] FOREIGN KEY ([NguoiThueId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION,
        CONSTRAINT [FK_CuocTroChuyens_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE SET NULL
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE TABLE [LichXemPhongs] (
        [Id] int NOT NULL IDENTITY,
        [PhongtroId] int NOT NULL,
        [NguoiThueId] nvarchar(450) NOT NULL,
        [ChuTroId] nvarchar(450) NOT NULL,
        [HoTen] nvarchar(150) NOT NULL,
        [SoDienThoai] nvarchar(30) NULL,
        [ThoiGianXem] datetime2 NOT NULL,
        [GhiChu] nvarchar(1000) NULL,
        [TrangThai] nvarchar(30) NOT NULL,
        [NgayTao] datetime2 NOT NULL,
        [LyDoHuy] nvarchar(500) NULL,
        CONSTRAINT [PK_LichXemPhongs] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_LichXemPhongs_AspNetUsers_ChuTroId] FOREIGN KEY ([ChuTroId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION,
        CONSTRAINT [FK_LichXemPhongs_AspNetUsers_NguoiThueId] FOREIGN KEY ([NguoiThueId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION,
        CONSTRAINT [FK_LichXemPhongs_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE TABLE [PhongtroHinhAnhs] (
        [Id] int NOT NULL IDENTITY,
        [PhongtroId] int NOT NULL,
        [DuongDan] nvarchar(500) NOT NULL,
        [ThuTu] int NOT NULL,
        [IsAnhChinh] bit NOT NULL,
        CONSTRAINT [PK_PhongtroHinhAnhs] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_PhongtroHinhAnhs_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE TABLE [ThongBaos] (
        [Id] int NOT NULL IDENTITY,
        [UserId] nvarchar(450) NOT NULL,
        [TieuDe] nvarchar(200) NOT NULL,
        [NoiDung] nvarchar(1000) NOT NULL,
        [Loai] nvarchar(50) NOT NULL,
        [DaDoc] bit NOT NULL,
        [NgayTao] datetime2 NOT NULL,
        [Link] nvarchar(500) NULL,
        CONSTRAINT [PK_ThongBaos] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_ThongBaos_AspNetUsers_UserId] FOREIGN KEY ([UserId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE TABLE [TinNhans] (
        [Id] int NOT NULL IDENTITY,
        [CuocTroChuyenId] int NOT NULL,
        [NguoiGuiId] nvarchar(450) NOT NULL,
        [NoiDung] nvarchar(2000) NOT NULL,
        [NgayGui] datetime2 NOT NULL,
        [DaDoc] bit NOT NULL,
        [LoaiTinNhan] nvarchar(30) NOT NULL,
        CONSTRAINT [PK_TinNhans] PRIMARY KEY ([Id]),
        CONSTRAINT [FK_TinNhans_AspNetUsers_NguoiGuiId] FOREIGN KEY ([NguoiGuiId]) REFERENCES [AspNetUsers] ([Id]) ON DELETE NO ACTION,
        CONSTRAINT [FK_TinNhans_CuocTroChuyens_CuocTroChuyenId] FOREIGN KEY ([CuocTroChuyenId]) REFERENCES [CuocTroChuyens] ([Id]) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_CuocTroChuyens_ChuTroId] ON [CuocTroChuyens] ([ChuTroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_CuocTroChuyens_NguoiThueId_ChuTroId_PhongtroId] ON [CuocTroChuyens] ([NguoiThueId], [ChuTroId], [PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_CuocTroChuyens_PhongtroId] ON [CuocTroChuyens] ([PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_LichXemPhongs_ChuTroId_TrangThai_ThoiGianXem] ON [LichXemPhongs] ([ChuTroId], [TrangThai], [ThoiGianXem]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_LichXemPhongs_NguoiThueId] ON [LichXemPhongs] ([NguoiThueId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_LichXemPhongs_PhongtroId] ON [LichXemPhongs] ([PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_PhongtroHinhAnhs_PhongtroId_ThuTu] ON [PhongtroHinhAnhs] ([PhongtroId], [ThuTu]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_ThongBaos_UserId_DaDoc_NgayTao] ON [ThongBaos] ([UserId], [DaDoc], [NgayTao]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_TinNhans_CuocTroChuyenId_NgayGui] ON [TinNhans] ([CuocTroChuyenId], [NgayGui]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    CREATE INDEX [IX_TinNhans_NguoiGuiId] ON [TinNhans] ([NguoiGuiId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004015616_AddRentalMessagingBookingAndImages'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261004015616_AddRentalMessagingBookingAndImages', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    DROP INDEX [IX_CuocTroChuyens_NguoiThueId_ChuTroId_PhongtroId] ON [CuocTroChuyens];
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    ALTER TABLE [TinNhans] ADD [PhongtroId] int NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN

    UPDATE m SET PhongtroId = c.PhongtroId
    FROM TinNhans m INNER JOIN CuocTroChuyens c ON c.Id = m.CuocTroChuyenId
    WHERE m.PhongtroId IS NULL;

    ;WITH ConversationGroups AS (
        SELECT Id, MIN(Id) OVER (PARTITION BY NguoiThueId, ChuTroId) AS MainId
        FROM CuocTroChuyens
    )
    UPDATE m SET CuocTroChuyenId = g.MainId
    FROM TinNhans m INNER JOIN ConversationGroups g ON g.Id = m.CuocTroChuyenId
    WHERE g.Id <> g.MainId;

    ;WITH ConversationGroups AS (
        SELECT Id, MIN(Id) OVER (PARTITION BY NguoiThueId, ChuTroId) AS MainId
        FROM CuocTroChuyens
    )
    DELETE c FROM CuocTroChuyens c INNER JOIN ConversationGroups g ON g.Id = c.Id
    WHERE g.Id <> g.MainId;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    CREATE INDEX [IX_TinNhans_PhongtroId] ON [TinNhans] ([PhongtroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    CREATE UNIQUE INDEX [IX_CuocTroChuyens_NguoiThueId_ChuTroId] ON [CuocTroChuyens] ([NguoiThueId], [ChuTroId]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    ALTER TABLE [TinNhans] ADD CONSTRAINT [FK_TinNhans_Phongtros_PhongtroId] FOREIGN KEY ([PhongtroId]) REFERENCES [Phongtros] ([Id]) ON DELETE SET NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261004035027_ConsolidateConversationsByParticipants'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261004035027_ConsolidateConversationsByParticipants', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010340_AddSoNguoiToiDa'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [SoNguoiToiDa] int NOT NULL DEFAULT 2;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010340_AddSoNguoiToiDa'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261009010340_AddSoNguoiToiDa', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010517_AddPhongtroKhuVuc'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [KhuVuc] nvarchar(100) NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010517_AddPhongtroKhuVuc'
)
BEGIN
    UPDATE [Phongtros]
    SET [KhuVuc] = CASE
        WHEN [DiaChi] LIKE N'%Đồng Quang%' THEN N'Đồng Quang'
        WHEN [DiaChi] LIKE N'%Túc Duyên%' THEN N'Túc Duyên'
        WHEN [DiaChi] LIKE N'%Phan Đình Phùng%' THEN N'Phan Đình Phùng'
        WHEN [DiaChi] LIKE N'%Trưng Vương%' THEN N'Trưng Vương'
        WHEN [DiaChi] LIKE N'%Hoàng Văn Thụ%' THEN N'Hoàng Văn Thụ'
        WHEN [DiaChi] LIKE N'%Quang Trung%' THEN N'Quang Trung'
        WHEN [DiaChi] LIKE N'%Tân Thịnh%' THEN N'Tân Thịnh'
        WHEN [DiaChi] LIKE N'%Tích Lương%' THEN N'Tích Lương'
        WHEN [DiaChi] LIKE N'%Trung Thành%' THEN N'Trung Thành'
        WHEN [DiaChi] LIKE N'%Gia Sàng%' THEN N'Gia Sàng'
        WHEN [DiaChi] LIKE N'%Phú Xá%' THEN N'Phú Xá'
        WHEN [DiaChi] LIKE N'%Cam Giá%' THEN N'Cam Giá'
        WHEN [DiaChi] LIKE N'%Hương Sơn%' THEN N'Hương Sơn'
        WHEN [DiaChi] LIKE N'%Quan Triều%' THEN N'Quan Triều'
        WHEN [DiaChi] LIKE N'%Quang Vinh%' THEN N'Quang Vinh'
        WHEN [DiaChi] LIKE N'%Đồng Bẩm%' THEN N'Đồng Bẩm'
        WHEN [DiaChi] LIKE N'%Chùa Hang%' THEN N'Chùa Hang'
        WHEN [DiaChi] LIKE N'%Thịnh Đán%' THEN N'Thịnh Đán'
        WHEN [DiaChi] LIKE N'%Quyết Thắng%' THEN N'Quyết Thắng'
        WHEN [DiaChi] LIKE N'%Sơn Cẩm%' THEN N'Sơn Cẩm'
        WHEN [DiaChi] LIKE N'%Tân Long%' THEN N'Tân Long'
        ELSE N'Đồng Quang'
    END;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010517_AddPhongtroKhuVuc'
)
BEGIN
    DECLARE @var sysname;
    SELECT @var = [d].[name]
    FROM [sys].[default_constraints] [d]
    INNER JOIN [sys].[columns] [c] ON [d].[parent_column_id] = [c].[column_id] AND [d].[parent_object_id] = [c].[object_id]
    WHERE ([d].[parent_object_id] = OBJECT_ID(N'[Phongtros]') AND [c].[name] = N'KhuVuc');
    IF @var IS NOT NULL EXEC(N'ALTER TABLE [Phongtros] DROP CONSTRAINT [' + @var + '];');
    ALTER TABLE [Phongtros] ALTER COLUMN [KhuVuc] nvarchar(100) NOT NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261009010517_AddPhongtroKhuVuc'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261009010517_AddPhongtroKhuVuc', N'9.0.20');
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261023094804_AddRoomCoordinatesAndLandmarks'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [Latitude] float NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261023094804_AddRoomCoordinatesAndLandmarks'
)
BEGIN
    ALTER TABLE [Phongtros] ADD [Longitude] float NULL;
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261023094804_AddRoomCoordinatesAndLandmarks'
)
BEGIN
    CREATE TABLE [DiaDiems] (
        [Id] int NOT NULL IDENTITY,
        [Ten] nvarchar(200) NOT NULL,
        [Loai] nvarchar(50) NULL,
        [DiaChi] nvarchar(300) NULL,
        [Latitude] float NOT NULL,
        [Longitude] float NOT NULL,
        [Alias] nvarchar(500) NULL,
        [IsActive] bit NOT NULL,
        CONSTRAINT [PK_DiaDiems] PRIMARY KEY ([Id])
    );
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261023094804_AddRoomCoordinatesAndLandmarks'
)
BEGIN
    CREATE UNIQUE INDEX [IX_DiaDiems_Ten] ON [DiaDiems] ([Ten]);
END;

IF NOT EXISTS (
    SELECT * FROM [__EFMigrationsHistory]
    WHERE [MigrationId] = N'20261023094804_AddRoomCoordinatesAndLandmarks'
)
BEGIN
    INSERT INTO [__EFMigrationsHistory] ([MigrationId], [ProductVersion])
    VALUES (N'20261023094804_AddRoomCoordinatesAndLandmarks', N'9.0.20');
END;

COMMIT;
GO