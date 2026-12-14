using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using SmartRental.Data;
using SmartRental.Models;
using SmartRental.ViewModels;

namespace SmartRental.Services;

public sealed class RecommendationService
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<RecommendationService> _logger;

    public RecommendationService(HttpClient httpClient, ILogger<RecommendationService> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    public async Task SyncLatestAsync(
        ApplicationDbContext context,
        RecommendationChangeTracker tracker,
        string userId,
        CancellationToken cancellationToken = default)
    {
        if (string.IsNullOrWhiteSpace(userId))
        {
            return;
        }

        if (tracker.IsCatalogDirty())
        {
            var catalogVersion = tracker.GetCatalogVersion();
            var rooms = await context.Phongtros
                .AsNoTracking()
                .Include(room => room.PhongTienNghis)
                    .ThenInclude(roomAmenity => roomAmenity.TienNghi)
                .ToListAsync(cancellationToken);

            var payload = rooms.Select(room => new RecommendationRoomSync
            {
                RoomId = room.Id,
                Area = room.KhuVuc ?? string.Empty,
                Price = (double)room.Gia,
                Size = room.DienTich,
                Capacity = room.SoNguoiToiDa,
                Amenities = room.PhongTienNghis
                    .Select(item => item.TienNghi?.TenTienNghi ?? string.Empty)
                    .Where(name => !string.IsNullOrWhiteSpace(name))
                    .Distinct(StringComparer.OrdinalIgnoreCase)
                    .ToList(),
                IsVisible = room.IsVisible
            }).ToList();

            if (await PostJsonAsync("sync/catalog", new { rooms = payload }, cancellationToken))
            {
                tracker.TryMarkCatalogSynced(catalogVersion);
            }
        }

        if (tracker.IsUserDirty(userId))
        {
            await SyncUserAsync(context, tracker, userId, cancellationToken);
        }
    }

    private async Task SyncUserAsync(
        ApplicationDbContext context,
        RecommendationChangeTracker tracker,
        string userId,
        CancellationToken cancellationToken)
    {
        var userVersion = tracker.GetUserVersion(userId);
        var views = await context.LichSuXems
            .AsNoTracking()
            .Where(item => item.UserId == userId)
            .GroupBy(item => item.PhongtroId)
            .Select(group => new { RoomId = group.Key, Views = (double)group.Sum(item => item.SoLanXem) })
            .ToListAsync(cancellationToken);

        var favorites = await context.YeuThichs
            .AsNoTracking()
            .Where(item => item.UserId == userId)
            .Select(item => item.PhongtroId)
            .ToListAsync(cancellationToken);

        var bookings = await context.LichXemPhongs
            .AsNoTracking()
            .Where(item => item.NguoiThueId == userId &&
                (item.TrangThai == TrangThaiLich.ChoXacNhan ||
                 item.TrangThai == TrangThaiLich.DaDongY))
            .Select(item => item.PhongtroId)
            .Distinct()
            .ToListAsync(cancellationToken);

        var ratings = await context.DanhGias
            .AsNoTracking()
            .Where(item => item.UserId == userId)
            .Select(item => new { item.PhongtroId, item.SoSao })
            .ToListAsync(cancellationToken);

        var roomIds = views.Select(item => item.RoomId)
            .Concat(favorites)
            .Concat(bookings)
            .Concat(ratings.Select(item => item.PhongtroId))
            .Distinct()
            .ToList();

        var interactions = roomIds.Select(roomId => new RecommendationInteractionSync
        {
            RoomId = roomId,
            Views = views.FirstOrDefault(item => item.RoomId == roomId)?.Views ?? 0,
            Favorite = favorites.Contains(roomId),
            Booking = bookings.Contains(roomId),
            Rating = ratings.FirstOrDefault(item => item.PhongtroId == roomId)?.SoSao ?? 0
        })
        .Where(item => item.Views > 0 || item.Favorite || item.Booking || item.Rating > 0)
        .ToList();

        var payload = new RecommendationUserSync
        {
            UserId = userId,
            Interactions = interactions
        };

        if (await PostJsonAsync("sync/user", payload, cancellationToken))
        {
            tracker.TryMarkUserSynced(userId, userVersion);
        }
    }

    private async Task<bool> PostJsonAsync<T>(
        string requestUri,
        T payload,
        CancellationToken cancellationToken)
    {
        try
        {
            using var response = await _httpClient.PostAsJsonAsync(requestUri, payload, cancellationToken);
            if (!response.IsSuccessStatusCode)
            {
                _logger.LogWarning(
                    "Recommendation sync returned HTTP {StatusCode} for {Endpoint}.",
                    (int)response.StatusCode,
                    requestUri);
                return false;
            }
            return true;
        }
        catch (HttpRequestException exception)
        {
            _logger.LogWarning(exception, "Recommendation sync is unavailable for {Endpoint}.", requestUri);
            return false;
        }
        catch (TaskCanceledException exception)
        {
            _logger.LogWarning(exception, "Recommendation sync timed out for {Endpoint}.", requestUri);
            return false;
        }
    }

    public async Task<RecommendationResponse?> GetRecommendationsAsync(
        string userId,
        int topN = 8,
        bool excludeSeen = true,
        CancellationToken cancellationToken = default)
    {
        if (string.IsNullOrWhiteSpace(userId))
        {
            return null;
        }

        var encodedUserId = Uri.EscapeDataString(userId);
        var requestUri = $"recommend/{encodedUserId}?top_n={topN}&exclude_seen={excludeSeen.ToString().ToLowerInvariant()}";

        try
        {
            using var response = await _httpClient.GetAsync(requestUri, cancellationToken);
            if (!response.IsSuccessStatusCode)
            {
                var logLevel = response.StatusCode == HttpStatusCode.ServiceUnavailable
                    ? LogLevel.Warning
                    : LogLevel.Error;
                _logger.Log(
                    logLevel,
                    "Recommendation service returned HTTP {StatusCode} for user {UserId}.",
                    (int)response.StatusCode,
                    userId);
                return null;
            }

            var result = await response.Content.ReadFromJsonAsync<RecommendationResponse>(
                cancellationToken: cancellationToken);
            if (result is null)
            {
                _logger.LogWarning(
                    "Recommendation service returned an empty payload for user {UserId}.",
                    userId);
                return null;
            }

            result.Recommendations ??= new List<RecommendationItem>();
            foreach (var item in result.Recommendations)
            {
                item.Reasons ??= new List<string>();
            }
            return result;
        }
        catch (TaskCanceledException exception)
        {
            _logger.LogWarning(
                exception,
                "Recommendation service timed out or the request was cancelled for user {UserId}.",
                userId);
            return null;
        }
        catch (HttpRequestException exception)
        {
            _logger.LogWarning(
                exception,
                "Recommendation service is unavailable for user {UserId}.",
                userId);
            return null;
        }
        catch (JsonException exception)
        {
            _logger.LogWarning(
                exception,
                "Recommendation service returned invalid JSON for user {UserId}.",
                userId);
            return null;
        }
        catch (NotSupportedException exception)
        {
            _logger.LogWarning(
                exception,
                "Recommendation service returned an unsupported payload for user {UserId}.",
                userId);
            return null;
        }
    }
}
