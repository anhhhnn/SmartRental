using System.Collections.Concurrent;

namespace SmartRental.Services;

public sealed class RecommendationChangeTracker
{
    private readonly object _sync = new();
    private long _catalogVersion = 1;
    private long _catalogSyncedVersion;
    private readonly ConcurrentDictionary<string, long> _userVersions = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, long> _syncedUserVersions = new(StringComparer.Ordinal);

    public void MarkCatalogDirty()
    {
        lock (_sync)
        {
            _catalogVersion++;
        }
    }

    public long GetCatalogVersion()
    {
        lock (_sync)
        {
            return _catalogVersion;
        }
    }

    public bool TryMarkCatalogSynced(long synchronizedVersion)
    {
        lock (_sync)
        {
            if (_catalogVersion != synchronizedVersion)
            {
                return false;
            }

            _catalogSyncedVersion = synchronizedVersion;
            return true;
        }
    }

    public bool IsCatalogDirty()
    {
        lock (_sync)
        {
            return _catalogSyncedVersion < _catalogVersion;
        }
    }

    public void MarkUserDirty(string userId)
    {
        if (!string.IsNullOrWhiteSpace(userId))
        {
            _userVersions.AddOrUpdate(userId, 1, static (_, version) => version + 1);
        }
    }

    public long GetUserVersion(string userId)
    {
        return _userVersions.TryGetValue(userId, out var version) ? version : 0;
    }

    public bool IsUserDirty(string userId)
    {
        var current = GetUserVersion(userId);
        return !_syncedUserVersions.TryGetValue(userId, out var synchronized) || synchronized < current;
    }

    public bool TryMarkUserSynced(string userId, long synchronizedVersion)
    {
        if (GetUserVersion(userId) != synchronizedVersion)
        {
            return false;
        }

        _syncedUserVersions[userId] = synchronizedVersion;
        return true;
    }
}
