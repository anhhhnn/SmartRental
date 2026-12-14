using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using SmartRental.Data;
using SmartRental.Models;
using SmartRental.Security;
using SmartRental.Services;
using SmartRental.ViewModels;
using System.Globalization;
using System.Text;

namespace SmartRental.Controllers
{
    public class PhongtroController : Controller
    {
        private readonly ApplicationDbContext _context;
        private readonly UserManager<ApplicationUser> _userManager;
        private readonly AiSearchService _aiSearchService;
        private readonly RecommendationService _recommendationService;
        private readonly GeoDistanceService _geoDistanceService;
        private readonly RecommendationChangeTracker _recommendationChangeTracker;

        public PhongtroController(
            ApplicationDbContext context,
            UserManager<ApplicationUser> userManager,
            AiSearchService aiSearchService,
            RecommendationService recommendationService,
            GeoDistanceService geoDistanceService,
            RecommendationChangeTracker recommendationChangeTracker)
        {
            _context = context;
            _userManager = userManager;
            _aiSearchService = aiSearchService;
            _recommendationService = recommendationService;
            _geoDistanceService = geoDistanceService;
            _recommendationChangeTracker = recommendationChangeTracker;
        }

        public async Task<IActionResult> Index(
       string? search,
       string? khuVuc,
       decimal? minPrice,
       decimal? maxPrice,
       double? minArea,
       double? maxArea,
       int? soNguoi,
       bool? status,
       List<int>? tienNghiIds,
       string? sort,
       int page = 1,
       string? aiQuery = null,
       bool recommendations = false,
       CancellationToken cancellationToken = default)
        {
            var phongtros = _context.Phongtros
                .AsNoTracking()
                .Where(p => p.IsVisible)
                .Include(p => p.HinhAnhs)
                .Include(p => p.DanhGias)
                .Include(p => p.PhongTienNghis)
                    .ThenInclude(pt => pt.TienNghi)
                .AsSplitQuery()
                .AsQueryable();

            AiSearchResult? aiResult = null;
            DiaDiem? landmark = null;
            var landmarkRequested = false;
            if (!string.IsNullOrWhiteSpace(aiQuery))
            {
                aiQuery = aiQuery.Trim();
                aiResult = await _aiSearchService.ParseAsync(aiQuery, cancellationToken);
                if (aiResult is null)
                {
                    ViewBag.AiSearchError = "Dịch vụ tìm kiếm AI hiện chưa sẵn sàng. Bạn vẫn có thể sử dụng bộ lọc thông thường.";
                }
                else
                {
                    ViewBag.AiSearchResult = aiResult;
                    landmarkRequested = !string.IsNullOrWhiteSpace(aiResult.NearPlace);

                    if (aiResult.MinPrice.HasValue)
                    {
                        phongtros = phongtros.Where(p => p.Gia >= aiResult.MinPrice.Value);
                    }

                    if (aiResult.MaxPrice.HasValue)
                    {
                        phongtros = phongtros.Where(p => p.Gia <= aiResult.MaxPrice.Value);
                    }

                    if (aiResult.SoNguoi.HasValue && aiResult.SoNguoi.Value > 0)
                    {
                        phongtros = phongtros.Where(p => p.SoNguoiToiDa >= aiResult.SoNguoi.Value);
                    }

                    if (!string.IsNullOrWhiteSpace(aiResult.KhuVuc))
                    {
                        var aiArea = aiResult.KhuVuc.Trim();
                        var normalizedAiArea = ThaiNguyenAreas.Normalize(aiArea);
                        phongtros = normalizedAiArea is not null
                            ? phongtros.Where(p => p.KhuVuc == normalizedAiArea)
                            : phongtros.Where(p => p.KhuVuc.Contains(aiArea) || p.DiaChi.Contains(aiArea));
                    }

                    if (landmarkRequested)
                    {
                        var normalizedNearPlace = NormalizeSearchText(aiResult.NearPlace!);
                        var activeLandmarks = await _context.DiaDiems
                            .AsNoTracking()
                            .Where(d => d.IsActive)
                            .ToListAsync(cancellationToken);

                        landmark = activeLandmarks.FirstOrDefault(d =>
                            NormalizeSearchText(d.Ten) == normalizedNearPlace
                            || (d.Alias ?? string.Empty)
                                .Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
                                .Any(alias => NormalizeSearchText(alias) == normalizedNearPlace));

                        if (landmark is null)
                        {
                            ViewBag.LandmarkNotFound = true;
                        }
                    }

                    var requestedAmenities = aiResult.TienNghi
                        .Where(name => !string.IsNullOrWhiteSpace(name))
                        .Select(NormalizeSearchText)
                        .Distinct()
                        .ToList();

                    if (requestedAmenities.Count > 0)
                    {
                        var amenities = await _context.TienNghis
                            .AsNoTracking()
                            .Select(item => new { item.Id, item.TenTienNghi })
                            .ToListAsync(cancellationToken);
                        var amenityIds = requestedAmenities
                            .Select(name => amenities.FirstOrDefault(item =>
                                NormalizeSearchText(item.TenTienNghi) == name)?.Id)
                            .ToList();

                        if (amenityIds.Any(id => !id.HasValue))
                        {
                            phongtros = phongtros.Where(_ => false);
                        }
                        else
                        {
                            var resolvedAmenityIds = amenityIds.Select(id => id!.Value).ToList();
                            if (aiResult.AmenityMatchMode == "any")
                            {
                                phongtros = phongtros.Where(p =>
                                    p.PhongTienNghis.Any(pt => resolvedAmenityIds.Contains(pt.TienNghiId)));
                            }
                            else
                            {
                                foreach (var amenityId in resolvedAmenityIds)
                                {
                                    var id = amenityId;
                                    phongtros = phongtros.Where(p =>
                                        p.PhongTienNghis.Any(pt => pt.TienNghiId == id));
                                }
                            }
                        }
                    }

                    var excludedAmenities = aiResult.ExcludedAmenities
                        .Where(name => !string.IsNullOrWhiteSpace(name))
                        .Select(NormalizeSearchText)
                        .Distinct()
                        .ToList();

                    if (excludedAmenities.Count > 0)
                    {
                        var amenities = await _context.TienNghis
                            .AsNoTracking()
                            .Select(item => new { item.Id, item.TenTienNghi })
                            .ToListAsync(cancellationToken);
                        var excludedIds = amenities
                            .Where(item => excludedAmenities.Contains(NormalizeSearchText(item.TenTienNghi)))
                            .Select(item => item.Id)
                            .ToList();
                        foreach (var excludedId in excludedIds)
                        {
                            var id = excludedId;
                            phongtros = phongtros.Where(p =>
                                !p.PhongTienNghis.Any(pt => pt.TienNghiId == id));
                        }
                    }
                }
            }

            // Tìm theo tiêu đề / địa chỉ
            if (!string.IsNullOrWhiteSpace(search))
            {
                phongtros = phongtros.Where(p =>
                    p.TieuDe.Contains(search) ||
                    p.DiaChi.Contains(search));
            }

            var normalizedArea = ThaiNguyenAreas.Normalize(khuVuc);
            if (normalizedArea is not null)
            {
                phongtros = phongtros.Where(p => p.KhuVuc == normalizedArea);
            }

            // Giá
            if (minPrice.HasValue)
            {
                phongtros = phongtros.Where(p =>
                    p.Gia >= minPrice.Value);
            }

            if (maxPrice.HasValue)
            {
                phongtros = phongtros.Where(p =>
                    p.Gia <= maxPrice.Value);
            }

            // Diện tích
            if (minArea.HasValue)
            {
                phongtros = phongtros.Where(p =>
                    p.DienTich >= minArea.Value);
            }

            if (maxArea.HasValue)
            {
                phongtros = phongtros.Where(p =>
                    p.DienTich <= maxArea.Value);
            }

            if (soNguoi.HasValue && soNguoi.Value > 0)
            {
                phongtros = phongtros.Where(p => p.SoNguoiToiDa >= soNguoi.Value);
            }

            // Trạng thái
            if (status.HasValue)
            {
                phongtros = phongtros.Where(p =>
                    (p.SoLuongPhong > 0) == status.Value);
            }

            // LỌC THEO TIỆN NGHI
            if (tienNghiIds != null &&
                tienNghiIds.Count > 0)
            {
                foreach (var tienNghiId in tienNghiIds)
                {
                    int id = tienNghiId;

                    phongtros = phongtros.Where(p =>
                        p.PhongTienNghis.Any(pt =>
                            pt.TienNghiId == id));
                }
            }

            // Load danh sách tiện nghi cho View
            ViewBag.TienNghis =
                await _context.TienNghis
                    .OrderBy(t => t.TenTienNghi)
                    .ToListAsync(cancellationToken);

            ViewBag.SelectedTienNghiIds =
                tienNghiIds ?? new List<int>();

            const int pageSize = 9;
            int totalItems;
            List<PhongtroSearchItemViewModel> rooms;

            if (landmarkRequested)
            {
                if (landmark is null)
                {
                    totalItems = 0;
                    rooms = new List<PhongtroSearchItemViewModel>();
                }
                else
                {
                    // SQL performs all ordinary filters first. For the current prototype-sized
                    // dataset, Haversine is then calculated in memory because SQL Server spatial
                    // types are not configured in this project.
                    var candidates = await phongtros
                        .Where(p => p.Latitude.HasValue && p.Longitude.HasValue)
                        .ToListAsync(cancellationToken);

                    IEnumerable<PhongtroSearchItemViewModel> searchItems = candidates.Select(room =>
                        new PhongtroSearchItemViewModel
                        {
                            Phongtro = room,
                            NearPlaceName = landmark.Ten,
                            DistanceKm = _geoDistanceService.CalculateDistanceKm(
                                room.Latitude!.Value,
                                room.Longitude!.Value,
                                landmark.Latitude,
                                landmark.Longitude)
                        });

                    if (aiResult?.MaxDistanceKm is >= 0)
                    {
                        searchItems = searchItems.Where(item =>
                            item.DistanceKm <= aiResult.MaxDistanceKm.Value);
                    }

                    searchItems = sort switch
                    {
                        "price_asc" => searchItems
                            .OrderByDescending(item => item.Phongtro.SoLuongPhong > 0)
                            .ThenBy(item => item.Phongtro.Gia)
                            .ThenBy(item => item.DistanceKm),
                        "price_desc" => searchItems
                            .OrderByDescending(item => item.Phongtro.SoLuongPhong > 0)
                            .ThenByDescending(item => item.Phongtro.Gia)
                            .ThenBy(item => item.DistanceKm),
                        _ => searchItems
                            .OrderByDescending(item => item.Phongtro.SoLuongPhong > 0)
                            .ThenBy(item => item.DistanceKm)
                            .ThenByDescending(item => item.Phongtro.NgayDang)
                    };

                    var rankedRooms = searchItems.ToList();
                    totalItems = rankedRooms.Count;
                    var totalLandmarkPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
                    page = Math.Clamp(page, 1, totalLandmarkPages);
                    rooms = rankedRooms
                        .Skip((page - 1) * pageSize)
                        .Take(pageSize)
                        .ToList();
                }
            }
            else
            {
                totalItems = await phongtros.CountAsync(cancellationToken);
                var totalSqlPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
                page = Math.Clamp(page, 1, totalSqlPages);

                phongtros = sort switch
                {
                    "price_asc" => phongtros.OrderByDescending(p => p.SoLuongPhong > 0).ThenBy(p => p.Gia),
                    "price_desc" => phongtros.OrderByDescending(p => p.SoLuongPhong > 0).ThenByDescending(p => p.Gia),
                    _ => phongtros.OrderByDescending(p => p.SoLuongPhong > 0).ThenByDescending(p => p.NgayDang)
                };

                rooms = (await phongtros
                    .Skip((page - 1) * pageSize)
                    .Take(pageSize)
                    .ToListAsync(cancellationToken))
                    .Select(room => new PhongtroSearchItemViewModel { Phongtro = room })
                    .ToList();
            }

            ViewBag.AiNoExactMatch = aiResult is not null && totalItems == 0;
            ViewBag.Sort = sort is "price_asc" or "price_desc" ? sort : "default";
            await SetFavoriteRoomIdsAsync();

            var hasActiveSearchOrFilter =
                !recommendations
                && (!string.IsNullOrWhiteSpace(search)
                || !string.IsNullOrWhiteSpace(aiQuery)
                || !string.IsNullOrWhiteSpace(khuVuc)
                || minPrice.HasValue
                || maxPrice.HasValue
                || minArea.HasValue
                || maxArea.HasValue
                || soNguoi.HasValue
                || status.HasValue
                || tienNghiIds is { Count: > 0 }
                || page > 1);

            var (recommendedRooms, recommendation) = hasActiveSearchOrFilter
                ? (Array.Empty<Phongtro>(), null)
                : await LoadRecommendationsAsync(cancellationToken);

            SetPaginationViewData(page, pageSize, totalItems);
            return View(new PhongtroIndexViewModel
            {
                SearchResults = new PagedResult<PhongtroSearchItemViewModel>
                {
                    Items = rooms,
                    PageNumber = page,
                    PageSize = pageSize,
                    TotalItems = totalItems
                },
                RecommendedRooms = recommendedRooms,
                RecommendationByRoomId = recommendation?.Recommendations
                    .GroupBy(item => item.PhongtroId)
                    .ToDictionary(group => group.Key, group => group.First())
                    ?? new Dictionary<int, RecommendationItem>(),
                ShowRecommendations = !hasActiveSearchOrFilter && recommendedRooms.Count > 0,
                RecommendationColdStart = recommendation?.ColdStart ?? false,
                RecommendationModel = recommendation?.Model,
                RecommendationProfile = recommendation?.Profile
            });
        }

        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> AddYeuThich(int phongtroId, string? returnUrl)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null)
            {
                return Challenge();
            }

            if (!await _context.Phongtros.AnyAsync(p => p.Id == phongtroId))
            {
                return NotFound();
            }

            var alreadyFavorite = await _context.YeuThichs.AnyAsync(yt =>
                yt.UserId == currentUserId && yt.PhongtroId == phongtroId);

            if (!alreadyFavorite)
            {
                _context.YeuThichs.Add(new YeuThich
                {
                    UserId = currentUserId,
                    PhongtroId = phongtroId,
                    NgayThem = DateTime.UtcNow
                });
                await _context.SaveChangesAsync();
            }

            return RedirectToLocalOrAction(returnUrl, nameof(Details), new { id = phongtroId });
        }

        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> RemoveYeuThich(int phongtroId, string? returnUrl)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null)
            {
                return Challenge();
            }

            var yeuThich = await _context.YeuThichs.FindAsync(currentUserId, phongtroId);
            if (yeuThich != null)
            {
                _context.YeuThichs.Remove(yeuThich);
                await _context.SaveChangesAsync();
                _recommendationChangeTracker.MarkUserDirty(currentUserId);
            }

            return RedirectToLocalOrAction(returnUrl, nameof(YeuThichCuaToi), null);
        }

        [Authorize]
        public async Task<IActionResult> YeuThichCuaToi(int page = 1)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null)
            {
                return Challenge();
            }

            const int pageSize = 9;
            var favoritesQuery = _context.YeuThichs
                .AsNoTracking()
                .Where(yt => yt.UserId == currentUserId)
                .Include(yt => yt.Phongtro)
                .OrderByDescending(yt => yt.NgayThem);
            var totalItems = await favoritesQuery.CountAsync();
            var totalPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
            page = Math.Clamp(page, 1, totalPages);
            var favorites = await favoritesQuery
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            SetPaginationViewData(page, pageSize, totalItems);
            return View(new PagedResult<YeuThich>
            {
                Items = favorites,
                PageNumber = page,
                PageSize = pageSize,
                TotalItems = totalItems
            });
        }

        // =========================
        // PHÒNG CỦA TÔI
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        public async Task<IActionResult> MyRooms(int page = 1)
        {
            var currentUserId = _userManager.GetUserId(User);

            if (currentUserId == null)
            {
                return Challenge();
            }

            const int pageSize = 9;
            var ownerRooms = _context.Phongtros
                .AsNoTracking()
                .Where(p => p.OwnerId == currentUserId);
            ViewBag.TotalRoomListings = await ownerRooms.CountAsync();
            ViewBag.VisibleRoomListings = await ownerRooms.CountAsync(p => p.IsVisible);
            ViewBag.AvailableRoomUnits = await ownerRooms.SumAsync(p => (int?)p.SoLuongPhong) ?? 0;

            var phongtrosQuery = ownerRooms
                .Include(p => p.PhongTienNghis)
                    .ThenInclude(pt => pt.TienNghi)
                .OrderByDescending(p => p.NgayDang);
            var totalItems = await phongtrosQuery.CountAsync();
            var totalPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
            page = Math.Clamp(page, 1, totalPages);
            var phongtros = await phongtrosQuery
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            SetPaginationViewData(page, pageSize, totalItems);
            return View(new PagedResult<Phongtro>
            {
                Items = phongtros,
                PageNumber = page,
                PageSize = pageSize,
                TotalItems = totalItems
            });
        }

        // =========================
        // DETAILS
        // =========================
        public async Task<IActionResult> Details(int? id, int reviewPage = 1)
        {
            if (id == null)
            {
                return NotFound();
            }

            var phongtro = await _context.Phongtros
                .Include(p => p.Owner)
                .Include(p => p.HinhAnhs)
                .Include(p => p.PhongTienNghis)
                    .ThenInclude(pt => pt.TienNghi)
                .FirstOrDefaultAsync(p => p.Id == id);

            if (phongtro == null)
            {
                return NotFound();
            }

            if (!phongtro.IsVisible && !CanManageRoom(phongtro))
            {
                return NotFound();
            }

            await RecordViewAsync(phongtro.Id);

            await SetFavoriteRoomIdsAsync();

            const int reviewPageSize = 5;
            var reviewsQuery = _context.DanhGias
                .AsNoTracking()
                .Where(dg => dg.PhongtroId == phongtro.Id)
                .Include(dg => dg.User)
                .OrderByDescending(dg => dg.NgayDanhGia);
            var reviewCount = await reviewsQuery.CountAsync();
            var reviewTotalPages = Math.Max(1, (int)Math.Ceiling(reviewCount / (double)reviewPageSize));
            reviewPage = Math.Clamp(reviewPage, 1, reviewTotalPages);
            ViewBag.Reviews = await reviewsQuery
                .Skip((reviewPage - 1) * reviewPageSize)
                .Take(reviewPageSize)
                .ToListAsync();
            ViewBag.ReviewPage = reviewPage;
            ViewBag.ReviewTotalPages = reviewTotalPages;
            ViewBag.ReviewCount = reviewCount;
            ViewBag.AverageRating = reviewCount == 0 ? 0 : await _context.DanhGias
                .Where(dg => dg.PhongtroId == phongtro.Id)
                .AverageAsync(dg => (double)dg.SoSao);
            ViewBag.RatingDistribution = await _context.DanhGias
                .Where(dg => dg.PhongtroId == phongtro.Id)
                .GroupBy(dg => dg.SoSao)
                .ToDictionaryAsync(g => g.Key, g => g.Count());

            ViewBag.ViewCount = await _context.LichSuXems
                .Where(ls => ls.PhongtroId == phongtro.Id)
                .SumAsync(ls => (int?)ls.SoLanXem) ?? 0;
            ViewBag.FavoriteCount = await _context.YeuThichs
                .CountAsync(yt => yt.PhongtroId == phongtro.Id);
            ViewBag.OwnerActiveRoomCount = string.IsNullOrEmpty(phongtro.OwnerId)
                ? 0
                : await _context.Phongtros.CountAsync(p =>
                    p.OwnerId == phongtro.OwnerId && p.IsVisible && p.SoLuongPhong > 0);

            if (!string.IsNullOrEmpty(phongtro.OwnerId))
            {
                var ownerBookings = _context.LichXemPhongs
                    .AsNoTracking()
                    .Where(booking => booking.ChuTroId == phongtro.OwnerId);
                var totalOwnerBookings = await ownerBookings.CountAsync();
                var respondedOwnerBookings = await ownerBookings.CountAsync(booking =>
                    booking.TrangThai == TrangThaiLich.DaDongY ||
                    booking.TrangThai == TrangThaiLich.BaoBan);

                ViewBag.OwnerResponseRate = totalOwnerBookings == 0
                    ? null
                    : (int?)Math.Round(respondedOwnerBookings * 100d / totalOwnerBookings);
            }
            else
            {
                ViewBag.OwnerResponseRate = null;
            }

            var priceRange = Math.Max(phongtro.Gia * 0.25m, 500000m);
            var minimumSimilarPrice = Math.Max(0, phongtro.Gia - priceRange);
            var maximumSimilarPrice = phongtro.Gia + priceRange;
            ViewBag.SimilarRooms = await _context.Phongtros
                .AsNoTracking()
                .Where(p => p.Id != phongtro.Id && p.IsVisible &&
                    (p.KhuVuc == phongtro.KhuVuc ||
                     (p.Gia >= minimumSimilarPrice && p.Gia <= maximumSimilarPrice)))
                .Include(p => p.HinhAnhs)
                .OrderByDescending(p => p.KhuVuc == phongtro.KhuVuc)
                .ThenBy(p => Math.Abs(p.Gia - phongtro.Gia))
                .ThenByDescending(p => p.NgayDang)
                .Take(3)
                .ToListAsync();

            var currentUser = User.Identity?.IsAuthenticated == true
                ? await _userManager.GetUserAsync(User)
                : null;
            var currentUserId = currentUser?.Id;
            ViewBag.BookingHoTen = currentUser?.HoTen ?? string.Empty;
            ViewBag.BookingPhone = currentUser?.PhoneNumber ?? string.Empty;
            ViewBag.MyReview = currentUserId == null
                ? null
                : await _context.DanhGias.FindAsync(currentUserId, phongtro.Id);

            const int maximumNearbyLandmarks = 5;
            const double nearbyLandmarkRadiusKm = 5d;
            var nearbyLandmarks = new List<NearbyLandmarkViewModel>();

            if (phongtro.Latitude.HasValue && phongtro.Longitude.HasValue)
            {
                var activeLandmarks = await _context.DiaDiems
                    .AsNoTracking()
                    .Where(d => d.IsActive
                        && d.Latitude >= -90 && d.Latitude <= 90
                        && d.Longitude >= -180 && d.Longitude <= 180)
                    .Select(d => new
                    {
                        d.Id,
                        d.Ten,
                        d.Latitude,
                        d.Longitude
                    })
                    .ToListAsync();

                nearbyLandmarks = activeLandmarks
                    .Select(landmark => new NearbyLandmarkViewModel
                    {
                        Id = landmark.Id,
                        Ten = landmark.Ten,
                        Latitude = landmark.Latitude,
                        Longitude = landmark.Longitude,
                        DistanceKm = _geoDistanceService.CalculateDistanceKm(
                            phongtro.Latitude.Value,
                            phongtro.Longitude.Value,
                            landmark.Latitude,
                            landmark.Longitude)
                    })
                    .Where(landmark => landmark.DistanceKm <= nearbyLandmarkRadiusKm)
                    .OrderBy(landmark => landmark.DistanceKm)
                    .Take(maximumNearbyLandmarks)
                    .ToList();
            }

            return View(new PhongtroDetailsViewModel
            {
                Phongtro = phongtro,
                NearbyLandmarks = nearbyLandmarks
            });
        }

        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> AddDanhGia(int phongtroId, int soSao, string? noiDung)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null) return Challenge();
            if (!await _context.Phongtros.AnyAsync(p => p.Id == phongtroId)) return NotFound();
            if (soSao < 1 || soSao > 5)
            {
                TempData["Error"] = "Số sao phải từ 1 đến 5.";
                return RedirectToAction(nameof(Details), new { id = phongtroId });
            }
            if (noiDung?.Length > 1000)
            {
                TempData["Error"] = "Bình luận không được vượt quá 1000 ký tự.";
                return RedirectToAction(nameof(Details), new { id = phongtroId });
            }
            if (await _context.DanhGias.AnyAsync(dg => dg.UserId == currentUserId && dg.PhongtroId == phongtroId))
            {
                TempData["Error"] = "Bạn đã đánh giá phòng này. Hãy dùng chức năng chỉnh sửa.";
                return RedirectToAction(nameof(Details), new { id = phongtroId });
            }

            _context.DanhGias.Add(new DanhGia
            {
                UserId = currentUserId,
                PhongtroId = phongtroId,
                SoSao = soSao,
                NoiDung = string.IsNullOrWhiteSpace(noiDung) ? null : noiDung.Trim(),
                NgayDanhGia = DateTime.UtcNow
            });
            await _context.SaveChangesAsync();
            _recommendationChangeTracker.MarkUserDirty(currentUserId);
            TempData["Success"] = "Đã gửi đánh giá.";
            return RedirectToAction(nameof(Details), new { id = phongtroId });
        }

        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> EditDanhGia(int phongtroId, int soSao, string? noiDung)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null) return Challenge();
            var review = await _context.DanhGias.FindAsync(currentUserId, phongtroId);
            if (review == null) return NotFound();
            if (soSao < 1 || soSao > 5 || noiDung?.Length > 1000)
            {
                TempData["Error"] = soSao < 1 || soSao > 5 ? "Số sao phải từ 1 đến 5." : "Bình luận không được vượt quá 1000 ký tự.";
                return RedirectToAction(nameof(Details), new { id = phongtroId });
            }
            review.SoSao = soSao;
            review.NoiDung = string.IsNullOrWhiteSpace(noiDung) ? null : noiDung.Trim();
            review.NgayCapNhat = DateTime.UtcNow;
            await _context.SaveChangesAsync();
            _recommendationChangeTracker.MarkUserDirty(currentUserId);
            TempData["Success"] = "Đã cập nhật đánh giá.";
            return RedirectToAction(nameof(Details), new { id = phongtroId });
        }

        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> DeleteDanhGia(int phongtroId, string? userId = null)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null) return Challenge();
            var targetUserId = User.IsInRole(AppRoles.Admin) && !string.IsNullOrWhiteSpace(userId) ? userId : currentUserId;
            var review = await _context.DanhGias.FindAsync(targetUserId, phongtroId);
            if (review == null) return NotFound();
            if (targetUserId != currentUserId && !User.IsInRole(AppRoles.Admin)) return Forbid();
            _context.DanhGias.Remove(review);
            await _context.SaveChangesAsync();
            _recommendationChangeTracker.MarkUserDirty(targetUserId);
            TempData["Success"] = "Đã xóa đánh giá.";
            return RedirectToAction(nameof(Details), new { id = phongtroId });
        }

        [Authorize]
        public async Task<IActionResult> DaXemGanDay(int page = 1)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null) return Challenge();

            const int pageSize = 9;
            var historyQuery = _context.LichSuXems
                .AsNoTracking()
                .Where(ls => ls.UserId == currentUserId)
                .Include(ls => ls.Phongtro)
                .OrderByDescending(ls => ls.LanXemCuoi);
            var totalItems = await historyQuery.CountAsync();
            var totalPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
            page = Math.Clamp(page, 1, totalPages);
            var history = await historyQuery
                .Skip((page - 1) * pageSize)
                .Take(pageSize)
                .ToListAsync();

            SetPaginationViewData(page, pageSize, totalItems);
            return View(new PagedResult<LichSuXem>
            {
                Items = history,
                PageNumber = page,
                PageSize = pageSize,
                TotalItems = totalItems
            });
        }

        // =========================
        // CREATE - GET
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        public async Task<IActionResult> Create()
        {
            ViewBag.TienNghis =
                await _context.TienNghis.ToListAsync();

            return View();
        }

       


        // =========================
        // CREATE - POST
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> Create(
            [Bind("Id,TieuDe,DiaChi,KhuVuc,Gia,DienTich,MoTa,NgayDang,SoLuongPhong,SoNguoiToiDa")]
    Phongtro phongtro,
            List<IFormFile>? imageFiles,
            bool conPhong,
            List<int>? tienNghiIds)
        {
            imageFiles ??= new List<IFormFile>();
            phongtro.KhuVuc = ThaiNguyenAreas.Normalize(phongtro.KhuVuc) ?? string.Empty;
            if (string.IsNullOrEmpty(phongtro.KhuVuc))
                ModelState.AddModelError(nameof(phongtro.KhuVuc), "Vui lòng chọn khu vực hợp lệ.");
            if (!imageFiles.Any(image => image.Length > 0))
                ModelState.AddModelError("imageFiles", "Phòng mới phải có ít nhất 1 ảnh.");
            if (imageFiles.Count > 10) ModelState.AddModelError("imageFiles", "Chỉ được tải lên tối đa 10 ảnh.");
            ValidateImageFiles(imageFiles);
            if (conPhong && phongtro.SoLuongPhong < 1) ModelState.AddModelError(nameof(phongtro.SoLuongPhong), "Phòng còn trống phải có số lượng ít nhất 1.");
            if (!conPhong) phongtro.SoLuongPhong = 0;
            var imageFile = imageFiles.FirstOrDefault();
            // Nếu validation của Model bị lỗi
            if (!ModelState.IsValid)
            {
                ViewBag.TienNghis =
                    await _context.TienNghis
                        .OrderBy(t => t.TenTienNghi)
                        .ToListAsync();

                ViewBag.SelectedTienNghiIds =
                    tienNghiIds ?? new List<int>();

                return View(phongtro);
            }


            // =========================
            // XỬ LÝ ẢNH
            // =========================
            if (imageFile != null && imageFile.Length > 0)
            {
                var allowedExtensions = new[]
                {
            ".jpg",
            ".jpeg",
            ".png",
            ".webp"
        };

                var extension =
                    Path.GetExtension(imageFile.FileName)
                        .ToLowerInvariant();


                // Kiểm tra định dạng ảnh
                if (!allowedExtensions.Contains(extension))
                {
                    ModelState.AddModelError(
                        "HinhAnh",
                        "Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP."
                    );

                    ViewBag.TienNghis =
                        await _context.TienNghis
                            .OrderBy(t => t.TenTienNghi)
                            .ToListAsync();

                    ViewBag.SelectedTienNghiIds =
                        tienNghiIds ?? new List<int>();

                    return View(phongtro);
                }


                // Giới hạn dung lượng 5MB
                if (imageFile.Length > 5 * 1024 * 1024)
                {
                    ModelState.AddModelError(
                        "HinhAnh",
                        "Ảnh không được lớn hơn 5MB."
                    );

                    ViewBag.TienNghis =
                        await _context.TienNghis
                            .OrderBy(t => t.TenTienNghi)
                            .ToListAsync();

                    ViewBag.SelectedTienNghiIds =
                        tienNghiIds ?? new List<int>();

                    return View(phongtro);
                }


                // Tạo thư mục uploads
                var uploadsFolder = GetUploadsFolder();

                if (!Directory.Exists(uploadsFolder))
                {
                    Directory.CreateDirectory(uploadsFolder);
                }


                // Tạo tên file ngẫu nhiên
                var fileName =
                    Guid.NewGuid().ToString() + extension;


                var filePath =
                    Path.Combine(
                        uploadsFolder,
                        fileName
                    );


                // Lưu file ảnh
                using (var stream =
                       new FileStream(
                           filePath,
                           FileMode.Create))
                {
                    await imageFile.CopyToAsync(stream);
                }


                // Lưu đường dẫn vào database
                phongtro.HinhAnh =
                    "/uploads/" + fileName;
            }


            // =========================
            // THÔNG TIN MẶC ĐỊNH
            // =========================
            var currentUserId = _userManager.GetUserId(User);

            if (currentUserId == null)
            {
                return Challenge();
            }

            phongtro.OwnerId = currentUserId;
            phongtro.IsVisible = true;
            phongtro.NgayDang =
                DateTime.Now;


            // =========================
            // LƯU PHÒNG TRỌ
            // =========================
            _context.Phongtros.Add(phongtro);

            await _context.SaveChangesAsync();
            if (!string.IsNullOrWhiteSpace(phongtro.HinhAnh))
            {
                _context.PhongtroHinhAnhs.Add(new PhongtroHinhAnh { PhongtroId = phongtro.Id, DuongDan = phongtro.HinhAnh, IsAnhChinh = true, ThuTu = 0 });
                await _context.SaveChangesAsync();
            }
            var imageOrder = 1;
            foreach (var extraImage in imageFiles.Skip(1))
            {
                var path = await SaveImage(extraImage);
                if (path is not null) _context.PhongtroHinhAnhs.Add(new PhongtroHinhAnh { PhongtroId = phongtro.Id, DuongDan = path, ThuTu = imageOrder++ });
            }
            if (imageOrder > 1) await _context.SaveChangesAsync();


            // =========================
            // LƯU TIỆN NGHI
            // =========================
            if (tienNghiIds != null &&
                tienNghiIds.Count > 0)
            {
                // Loại bỏ ID trùng
                var uniqueIds =
                    tienNghiIds.Distinct();


                foreach (var tienNghiId in uniqueIds)
                {
                    // Kiểm tra tiện nghi tồn tại
                    var exists =
                        await _context.TienNghis.AnyAsync(
                            t => t.Id == tienNghiId
                        );

                    if (exists)
                    {
                        var phongTienNghi =
                            new PhongTienNghi
                            {
                                PhongtroId =
                                    phongtro.Id,

                                TienNghiId =
                                    tienNghiId
                            };

                        _context.PhongTienNghis
                            .Add(phongTienNghi);
                    }
                }

                await _context.SaveChangesAsync();
            }


            _recommendationChangeTracker.MarkCatalogDirty();
            return RedirectToAction(
                nameof(Index)
            );
        }
        // =========================
        // EDIT - GET
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        public async Task<IActionResult> Edit(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var phongtro = await _context.Phongtros
                .Include(p => p.PhongTienNghis).Include(p => p.HinhAnhs)
                .FirstOrDefaultAsync(p => p.Id == id);

            if (phongtro == null)
            {
                return NotFound();
            }

            if (!CanManageRoom(phongtro))
            {
                return Forbid();
            }

            ViewBag.TienNghis =
                await _context.TienNghis
                    .OrderBy(t => t.TenTienNghi)
                    .ToListAsync();

            ViewBag.SelectedTienNghiIds =
                phongtro.PhongTienNghis
                    .Select(pt => pt.TienNghiId)
                    .ToList();

            return View(phongtro);
        }


        // =========================
        // EDIT - POST
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> Edit(
            int? id,
            [Bind("Id,TieuDe,DiaChi,KhuVuc,Gia,DienTich,MoTa,SoLuongPhong,SoNguoiToiDa")]
    Phongtro phongtro,
            List<IFormFile>? imageFiles,
            bool conPhong,
            List<int>? tienNghiIds)
        {
            if (id != phongtro.Id)
            {
                return NotFound();
            }

            var phongtroCu = await _context.Phongtros
                .FirstOrDefaultAsync(p => p.Id == id);

            if (phongtroCu == null)
            {
                return NotFound();
            }

            if (!CanManageRoom(phongtroCu))
            {
                return Forbid();
            }

            // Các giá trị này luôn lấy từ dữ liệu hiện có, không tin dữ liệu form.
            phongtro.HinhAnh = phongtroCu.HinhAnh;
            phongtro.NgayDang = phongtroCu.NgayDang;
            phongtro.OwnerId = phongtroCu.OwnerId;
            phongtro.KhuVuc = ThaiNguyenAreas.Normalize(phongtro.KhuVuc) ?? string.Empty;
            if (string.IsNullOrEmpty(phongtro.KhuVuc))
                ModelState.AddModelError(nameof(phongtro.KhuVuc), "Vui lòng chọn khu vực hợp lệ.");
            imageFiles ??= new List<IFormFile>();
            var existingImageCount = await _context.PhongtroHinhAnhs.CountAsync(image => image.PhongtroId == phongtroCu.Id);
            if (existingImageCount == 0 && !string.IsNullOrWhiteSpace(phongtroCu.HinhAnh)) existingImageCount = 1;
            if (existingImageCount + imageFiles.Count > 10)
                ModelState.AddModelError("imageFiles", $"Phòng chỉ được có tối đa 10 ảnh; hiện có {existingImageCount} ảnh.");
            ValidateImageFiles(imageFiles);
            if (conPhong && phongtro.SoLuongPhong < 1) ModelState.AddModelError(nameof(phongtro.SoLuongPhong), "Phòng còn trống phải có số lượng ít nhất 1.");
            if (!conPhong) phongtro.SoLuongPhong = 0;
            if (!ModelState.IsValid)
            {
                ViewBag.TienNghis = await _context.TienNghis
                    .OrderBy(t => t.TenTienNghi)
                    .ToListAsync();

                ViewBag.SelectedTienNghiIds =
                    tienNghiIds ?? new List<int>();
                phongtro.HinhAnhs = await _context.PhongtroHinhAnhs
                    .Where(image => image.PhongtroId == phongtroCu.Id).OrderBy(image => image.ThuTu).ToListAsync();

                return View(phongtro);
            }

            try
            {
                // =========================
                // CẬP NHẬT PHÒNG
                // =========================
                phongtroCu.TieuDe = phongtro.TieuDe;
                phongtroCu.DiaChi = phongtro.DiaChi;
                phongtroCu.KhuVuc = phongtro.KhuVuc;
                phongtroCu.Gia = phongtro.Gia;
                phongtroCu.DienTich = phongtro.DienTich;
                phongtroCu.MoTa = phongtro.MoTa;
                phongtroCu.SoLuongPhong = phongtro.SoLuongPhong;
                phongtroCu.SoNguoiToiDa = phongtro.SoNguoiToiDa;

                await _context.SaveChangesAsync();

                var imageOrder = await _context.PhongtroHinhAnhs
                    .Where(x => x.PhongtroId == phongtroCu.Id).Select(x => (int?)x.ThuTu).MaxAsync() ?? -1;
                var hasPrimaryImage = await _context.PhongtroHinhAnhs
                    .AnyAsync(x => x.PhongtroId == phongtroCu.Id && x.IsAnhChinh);
                foreach (var uploadedImage in imageFiles.Where(file => file.Length > 0))
                {
                    var path = await SaveImage(uploadedImage);
                    if (path is null) continue;
                    var isPrimary = !hasPrimaryImage;
                    _context.PhongtroHinhAnhs.Add(new PhongtroHinhAnh
                    {
                        PhongtroId = phongtroCu.Id,
                        DuongDan = path,
                        ThuTu = ++imageOrder,
                        IsAnhChinh = isPrimary
                    });
                    if (isPrimary)
                    {
                        phongtroCu.HinhAnh = PreserveDemoMarker(phongtroCu.HinhAnh, path);
                        hasPrimaryImage = true;
                    }
                }
                if (imageFiles.Count > 0) await _context.SaveChangesAsync();


                // =========================
                // XÓA TIỆN NGHI CŨ
                // =========================
                var tienNghiCu =
                    await _context.PhongTienNghis
                        .Where(pt =>
                            pt.PhongtroId == phongtro.Id)
                        .ToListAsync();

                _context.PhongTienNghis
                    .RemoveRange(tienNghiCu);

                await _context.SaveChangesAsync();


                // =========================
                // THÊM TIỆN NGHI MỚI
                // =========================
                if (tienNghiIds != null &&
                    tienNghiIds.Count > 0)
                {
                    var uniqueIds =
                        tienNghiIds.Distinct();

                    foreach (var tienNghiId in uniqueIds)
                    {
                        var exists =
                            await _context.TienNghis
                                .AnyAsync(t =>
                                    t.Id == tienNghiId);

                        if (exists)
                        {
                            _context.PhongTienNghis.Add(
                                new PhongTienNghi
                                {
                                    PhongtroId =
                                        phongtroCu.Id,

                                    TienNghiId =
                                        tienNghiId
                                }
                            );
                        }
                    }

                    await _context.SaveChangesAsync();
                }

            }
            catch (DbUpdateConcurrencyException)
            {
                if (!PhongtroExists(phongtroCu.Id))
                {
                    return NotFound();
                }

                throw;
            }

            _recommendationChangeTracker.MarkCatalogDirty();
            return RedirectToAction(nameof(Index));
        }

        [Authorize(Roles = AppRoles.CanManageRooms)]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> SetPrimaryImage(int imageId)
        {
            var image = await _context.PhongtroHinhAnhs.Include(item => item.Phongtro)
                .FirstOrDefaultAsync(item => item.Id == imageId);
            if (image is null) return NotFound();
            if (!CanManageRoom(image.Phongtro)) return Forbid();

            var roomImages = await _context.PhongtroHinhAnhs
                .Where(item => item.PhongtroId == image.PhongtroId).ToListAsync();
            foreach (var roomImage in roomImages) roomImage.IsAnhChinh = roomImage.Id == image.Id;
            image.Phongtro.HinhAnh = PreserveDemoMarker(image.Phongtro.HinhAnh, image.DuongDan);
            await _context.SaveChangesAsync();
            TempData["Success"] = "Đã chọn ảnh chính cho phòng.";
            return RedirectToAction(nameof(Edit), new { id = image.PhongtroId });
        }

        [Authorize(Roles = AppRoles.CanManageRooms)]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> DeleteImage(int imageId)
        {
            var image = await _context.PhongtroHinhAnhs.Include(item => item.Phongtro)
                .FirstOrDefaultAsync(item => item.Id == imageId);
            if (image is null) return NotFound();
            if (!CanManageRoom(image.Phongtro)) return Forbid();

            var roomImages = await _context.PhongtroHinhAnhs
                .Where(item => item.PhongtroId == image.PhongtroId).OrderBy(item => item.ThuTu).ToListAsync();
            if (roomImages.Count <= 1)
            {
                TempData["Error"] = "Phòng phải giữ lại ít nhất một ảnh.";
                return RedirectToAction(nameof(Edit), new { id = image.PhongtroId });
            }

            var deletedPath = image.DuongDan;
            var wasPrimary = image.IsAnhChinh;
            _context.PhongtroHinhAnhs.Remove(image);
            if (wasPrimary)
            {
                var replacement = roomImages.First(item => item.Id != image.Id);
                replacement.IsAnhChinh = true;
                image.Phongtro.HinhAnh = PreserveDemoMarker(image.Phongtro.HinhAnh, replacement.DuongDan);
            }
            await _context.SaveChangesAsync();
            await DeleteImageFileIfUnreferencedAsync(deletedPath);
            TempData["Success"] = "Đã xóa ảnh phòng.";
            return RedirectToAction(nameof(Edit), new { id = image.PhongtroId });
        }

        // =========================
        // DELETE - GET
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        public async Task<IActionResult> Delete(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var phongtro = await _context.Phongtros
                .FirstOrDefaultAsync(p => p.Id == id);

            if (phongtro == null)
            {
                return NotFound();
            }

            if (!CanManageRoom(phongtro))
            {
                return Forbid();
            }

            return View(phongtro);
        }


        // =========================
        // DELETE - POST
        // =========================
        [Authorize(Roles = AppRoles.CanManageRooms)]
        [HttpPost, ActionName("Delete")]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> DeleteConfirmed(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var phongtro = await _context.Phongtros.FindAsync(id);

            if (phongtro == null)
            {
                return NotFound();
            }

            if (!CanManageRoom(phongtro))
            {
                return Forbid();
            }

            // Xóa ảnh khỏi wwwroot/uploads
            DeleteImageFile(phongtro.HinhAnh);

            _context.Phongtros.Remove(phongtro);

            await _context.SaveChangesAsync();
            _recommendationChangeTracker.MarkCatalogDirty();

            return RedirectToAction(nameof(Index));
        }


        // =========================
        // KIỂM TRA PHÒNG CÓ TỒN TẠI
        // =========================
        private bool PhongtroExists(int id)
        {
            return _context.Phongtros.Any(p => p.Id == id);
        }

        private static string NormalizeSearchText(string value)
        {
            var normalized = value.Trim().Normalize(NormalizationForm.FormD);
            var builder = new StringBuilder(normalized.Length);
            foreach (var character in normalized)
            {
                if (CharUnicodeInfo.GetUnicodeCategory(character) != UnicodeCategory.NonSpacingMark)
                {
                    builder.Append(character is 'đ' or 'Đ'
                        ? 'd'
                        : char.ToLowerInvariant(character));
                }
            }

            return string.Join(' ', builder.ToString().Normalize(NormalizationForm.FormC)
                .Split(' ', StringSplitOptions.RemoveEmptyEntries));
        }

        private async Task SetFavoriteRoomIdsAsync()
        {
            var currentUserId = _userManager.GetUserId(User);
            ViewBag.FavoriteRoomIds = currentUserId == null
                ? new HashSet<int>()
                : await _context.YeuThichs
                    .Where(yt => yt.UserId == currentUserId)
                    .Select(yt => yt.PhongtroId)
                    .ToHashSetAsync();
        }

        private async Task<(IReadOnlyList<Phongtro> Rooms, RecommendationResponse? Response)>
            LoadRecommendationsAsync(CancellationToken cancellationToken)
        {
            if (User.Identity?.IsAuthenticated != true)
            {
                return (Array.Empty<Phongtro>(), null);
            }

            var userId = _userManager.GetUserId(User);
            if (string.IsNullOrWhiteSpace(userId))
            {
                return (Array.Empty<Phongtro>(), null);
            }

            const int topN = 8;
            await _recommendationService.SyncLatestAsync(
                _context,
                _recommendationChangeTracker,
                userId,
                cancellationToken);
            var recommendation = await _recommendationService.GetRecommendationsAsync(
                userId,
                topN,
                excludeSeen: true,
                cancellationToken);

            var orderedIds = recommendation?.Recommendations
                .OrderBy(item => item.Rank)
                .Select(item => item.PhongtroId)
                .Distinct()
                .ToList() ?? new List<int>();

            if (orderedIds.Count == 0)
            {
                // Graceful local fallback when FastAPI is unavailable or has no
                // candidates. Keep hidden and previously viewed rooms excluded.
                var seenRoomIds = await _context.LichSuXems
                    .AsNoTracking()
                    .Where(item => item.UserId == userId)
                    .Select(item => item.PhongtroId)
                    .ToListAsync(cancellationToken);

                orderedIds = await _context.Phongtros
                    .AsNoTracking()
                    .Where(room => room.IsVisible && !seenRoomIds.Contains(room.Id))
                    .OrderByDescending(room => room.YeuThichs.Count)
                    .ThenByDescending(room => room.DanhGias
                        .Select(review => (double?)review.SoSao)
                        .Average() ?? 0)
                    .ThenByDescending(room => room.LichSuXems
                        .Select(history => (long?)history.SoLanXem)
                        .Sum() ?? 0)
                    .ThenBy(room => room.Id)
                    .Select(room => room.Id)
                    .Take(topN)
                    .ToListAsync(cancellationToken);

                if (orderedIds.Count == 0)
                {
                    return (Array.Empty<Phongtro>(), recommendation);
                }
            }

            var rooms = await _context.Phongtros
                .AsNoTracking()
                .Where(room => orderedIds.Contains(room.Id) && room.IsVisible)
                .Include(room => room.HinhAnhs)
                .Include(room => room.DanhGias)
                .Include(room => room.PhongTienNghis)
                    .ThenInclude(roomAmenity => roomAmenity.TienNghi)
                .AsSplitQuery()
                .ToListAsync(cancellationToken);

            var roomById = rooms.ToDictionary(room => room.Id);
            var orderedRooms = orderedIds
                .Where(roomById.ContainsKey)
                .Select(id => roomById[id])
                .ToList();

            return (orderedRooms, recommendation);
        }

        private void SetPaginationViewData(int pageNumber, int pageSize, int totalItems)
        {
            var totalPages = Math.Max(1, (int)Math.Ceiling(totalItems / (double)pageSize));
            ViewBag.PageNumber = pageNumber;
            ViewBag.TotalPages = totalPages;
            ViewBag.HasPreviousPage = pageNumber > 1;
            ViewBag.HasNextPage = pageNumber < totalPages;
        }

        private async Task RecordViewAsync(int phongtroId)
        {
            var currentUserId = _userManager.GetUserId(User);
            if (currentUserId == null)
            {
                return;
            }

            var history = await _context.LichSuXems.FindAsync(currentUserId, phongtroId);
            if (history == null)
            {
                _context.LichSuXems.Add(new LichSuXem
                {
                    UserId = currentUserId,
                    PhongtroId = phongtroId,
                    LanXemCuoi = DateTime.UtcNow,
                    SoLanXem = 1
                });
            }
            else
            {
                history.LanXemCuoi = DateTime.UtcNow;
                history.SoLanXem++;
            }

            await _context.SaveChangesAsync();
            _recommendationChangeTracker.MarkUserDirty(currentUserId);
        }

        private IActionResult RedirectToLocalOrAction(
            string? returnUrl,
            string action,
            object? routeValues)
        {
            return !string.IsNullOrWhiteSpace(returnUrl) && Url.IsLocalUrl(returnUrl)
                ? LocalRedirect(returnUrl)
                : RedirectToAction(action, routeValues)!;
        }

        private bool CanManageRoom(Phongtro phongtro)
        {
            if (User.IsInRole(AppRoles.Admin))
            {
                return true;
            }

            var currentUserId = _userManager.GetUserId(User);

            return currentUserId != null &&
                phongtro.OwnerId == currentUserId;
        }

        private void ValidateImageFiles(IEnumerable<IFormFile> imageFiles)
        {
            var allowedExtensions = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
            {
                ".jpg", ".jpeg", ".png", ".webp"
            };

            foreach (var file in imageFiles.Where(file => file.Length > 0))
            {
                if (!allowedExtensions.Contains(Path.GetExtension(file.FileName)))
                    ModelState.AddModelError("imageFiles", $"Ảnh '{file.FileName}' không đúng định dạng JPG, JPEG, PNG hoặc WEBP.");
                if (file.Length > 5 * 1024 * 1024)
                    ModelState.AddModelError("imageFiles", $"Ảnh '{file.FileName}' vượt quá dung lượng 5MB.");
            }
        }


        // =========================
        // LƯU ẢNH
        // =========================
        private async Task<string?> SaveImage(IFormFile imageFile)
        {
            var allowedExtensions = new[]
            {
                ".jpg",
                ".jpeg",
                ".png",
                ".webp"
            };

            var extension = Path
                .GetExtension(imageFile.FileName)
                .ToLowerInvariant();

            // Kiểm tra đuôi ảnh
            if (!allowedExtensions.Contains(extension))
            {
                ModelState.AddModelError(
                    "HinhAnh",
                    "Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP."
                );

                return null;
            }

            // Giới hạn 5MB
            if (imageFile.Length > 5 * 1024 * 1024)
            {
                ModelState.AddModelError(
                    "HinhAnh",
                    "Ảnh không được lớn hơn 5MB."
                );

                return null;
            }

            var uploadsFolder = GetUploadsFolder();

            if (!Directory.Exists(uploadsFolder))
            {
                Directory.CreateDirectory(uploadsFolder);
            }

            var fileName =
                Guid.NewGuid().ToString() + extension;

            var filePath =
                Path.Combine(uploadsFolder, fileName);

            using (var stream =
                   new FileStream(filePath, FileMode.Create))
            {
                await imageFile.CopyToAsync(stream);
            }

            return "/uploads/" + fileName;
        }


        // =========================
        // XÓA FILE ẢNH
        // =========================
        private void DeleteImageFile(string? imagePath)
        {
            if (string.IsNullOrWhiteSpace(imagePath))
            {
                return;
            }

            var fileName = Path.GetFileName(imagePath);

            if (string.IsNullOrWhiteSpace(fileName))
            {
                return;
            }

            var fullPath = Path.Combine(GetUploadsFolder(), fileName);

            if (System.IO.File.Exists(fullPath))
            {
                System.IO.File.Delete(fullPath);
            }
        }

        private async Task DeleteImageFileIfUnreferencedAsync(string imagePath)
        {
            var isReferenced = await _context.PhongtroHinhAnhs.AnyAsync(image => image.DuongDan == imagePath)
                || await _context.Phongtros.AnyAsync(room => room.HinhAnh != null && room.HinhAnh.StartsWith(imagePath));
            if (!isReferenced) DeleteImageFile(imagePath);
        }

        private static string PreserveDemoMarker(string? currentPath, string newPath)
        {
            if (string.IsNullOrWhiteSpace(currentPath)) return newPath;
            var markerIndex = currentPath.IndexOf("#sr-demo-", StringComparison.Ordinal);
            return markerIndex < 0 ? newPath : newPath + currentPath[markerIndex..];
        }

        private static string GetUploadsFolder()
        {
            return Path.Combine(
                Directory.GetCurrentDirectory(),
                "wwwroot",
                "uploads"
            );
        }
    }
}
