using System.Text.Json.Serialization;
using SmartRental.Models;

namespace SmartRental.ViewModels;

public sealed class RecommendationResponse
{
    [JsonPropertyName("userId")]
    public string UserId { get; set; } = string.Empty;

    [JsonPropertyName("userKnown")]
    public bool UserKnown { get; set; }

    [JsonPropertyName("coldStart")]
    public bool ColdStart { get; set; }

    [JsonPropertyName("model")]
    public string Model { get; set; } = string.Empty;

    [JsonPropertyName("recommendations")]
    public List<RecommendationItem> Recommendations { get; set; } = new();

    [JsonPropertyName("profile")]
    public RecommendationProfile Profile { get; set; } = new();
}

public sealed class RecommendationProfile
{
    [JsonPropertyName("userKnown")]
    public bool UserKnown { get; set; }

    [JsonPropertyName("coldStart")]
    public bool ColdStart { get; set; }

    [JsonPropertyName("interactionCount")]
    public int InteractionCount { get; set; }

    [JsonPropertyName("topAreas")]
    public List<string> TopAreas { get; set; } = new();

    [JsonPropertyName("topAmenities")]
    public List<string> TopAmenities { get; set; } = new();

    [JsonPropertyName("averagePrice")]
    public double? AveragePrice { get; set; }

    [JsonPropertyName("averageSize")]
    public double? AverageSize { get; set; }

    [JsonPropertyName("averageCapacity")]
    public double? AverageCapacity { get; set; }
}

public sealed class RecommendationRoomSync
{
    [JsonPropertyName("roomId")]
    public int RoomId { get; set; }

    [JsonPropertyName("area")]
    public string Area { get; set; } = string.Empty;

    [JsonPropertyName("price")]
    public double Price { get; set; }

    [JsonPropertyName("size")]
    public double Size { get; set; }

    [JsonPropertyName("capacity")]
    public int Capacity { get; set; }

    [JsonPropertyName("amenities")]
    public List<string> Amenities { get; set; } = new();

    [JsonPropertyName("isVisible")]
    public bool IsVisible { get; set; }
}

public sealed class RecommendationUserSync
{
    [JsonPropertyName("userId")]
    public string UserId { get; set; } = string.Empty;

    [JsonPropertyName("interactions")]
    public List<RecommendationInteractionSync> Interactions { get; set; } = new();
}

public sealed class RecommendationInteractionSync
{
    [JsonPropertyName("roomId")]
    public int RoomId { get; set; }

    [JsonPropertyName("views")]
    public double Views { get; set; }

    [JsonPropertyName("favorite")]
    public bool Favorite { get; set; }

    [JsonPropertyName("booking")]
    public bool Booking { get; set; }

    [JsonPropertyName("rating")]
    public int Rating { get; set; }
}

public sealed class RecommendationItem
{
    [JsonPropertyName("phongtroId")]
    public int PhongtroId { get; set; }

    [JsonPropertyName("score")]
    public double Score { get; set; }

    [JsonPropertyName("rank")]
    public int Rank { get; set; }

    [JsonPropertyName("reasons")]
    public List<string> Reasons { get; set; } = new();
}

public sealed class PhongtroIndexViewModel
{
    public PagedResult<PhongtroSearchItemViewModel> SearchResults { get; init; } = new();

    public IReadOnlyList<Phongtro> RecommendedRooms { get; init; } = Array.Empty<Phongtro>();

    public IReadOnlyDictionary<int, RecommendationItem> RecommendationByRoomId { get; init; }
        = new Dictionary<int, RecommendationItem>();

    public bool ShowRecommendations { get; init; }

    public bool RecommendationColdStart { get; init; }

    public string? RecommendationModel { get; init; }

    public RecommendationProfile? RecommendationProfile { get; init; }
}
