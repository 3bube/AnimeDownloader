import { useState, useEffect, useCallback } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "./ui/select";
import { Separator } from "./ui/separator";
import {
  Calendar,
  Clock,
  Trash2,
  Play,
  Search,
  RefreshCw,
  Bell,
  Loader2,
  CheckCircle,
  AlertCircle,
  Timer,
  BellRing,
  BellOff,
} from "lucide-react";
import { schedulerAPI, AniListAnime, ScheduledDownload } from "../lib/api";
import {
  isNotificationSupported,
  getNotificationPermission,
  requestNotificationPermission,
  showLocalNotification,
  notificationManager,
} from "../lib/notifications";

export function Scheduler() {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<AniListAnime[]>([]);
  const [selectedAnime, setSelectedAnime] = useState<AniListAnime | null>(null);
  const [scheduledDownloads, setScheduledDownloads] = useState<
    ScheduledDownload[]
  >([]);
  const [isSearching, setIsSearching] = useState(false);
  const [isScheduling, setIsScheduling] = useState(false);
  const [isDaemonRunning, setIsDaemonRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Notification state
  const [notificationsEnabled, setNotificationsEnabled] = useState(false);
  const [notificationPermission, setNotificationPermission] =
    useState<NotificationPermission>("default");

  // Schedule options
  const [quality, setQuality] = useState("1080");
  const [delay, setDelay] = useState("60");
  const [recurring, setRecurring] = useState(true);

  // Check notification permission on mount
  useEffect(() => {
    if (isNotificationSupported()) {
      setNotificationPermission(getNotificationPermission());
      setNotificationsEnabled(getNotificationPermission() === "granted");
    }
  }, []);

  // Load scheduled downloads on mount
  useEffect(() => {
    loadScheduledDownloads();
    checkDaemonStatus();
  }, []);

  // Start polling for notifications when daemon is running
  useEffect(() => {
    if (isDaemonRunning && notificationsEnabled) {
      notificationManager.startPolling(30000); // Poll every 30 seconds

      // Set up callback for when notifications arrive
      notificationManager.onNotification((notification) => {
        console.log("Notification received:", notification);
        // Refresh the list when a download completes
        if (notification.title.includes("Complete")) {
          loadScheduledDownloads();
        }
      });

      return () => {
        notificationManager.stopPolling();
      };
    }
  }, [isDaemonRunning, notificationsEnabled]);

  const checkDaemonStatus = async () => {
    try {
      const status = await schedulerAPI.getDaemonStatus();
      setIsDaemonRunning(status.running);
    } catch {
      // Ignore errors
    }
  };

  const handleEnableNotifications = useCallback(async () => {
    if (!isNotificationSupported()) {
      setError("Notifications are not supported in this browser");
      return;
    }

    const permission = await requestNotificationPermission();
    setNotificationPermission(permission);
    setNotificationsEnabled(permission === "granted");

    if (permission === "granted") {
      // Show a test notification
      await showLocalNotification("Notifications Enabled! 🔔", {
        body: "You'll receive notifications when downloads complete.",
        tag: "test-notification",
      });
    } else if (permission === "denied") {
      setError(
        "Notification permission denied. Please enable it in your browser settings."
      );
    }
  }, []);

  const handleDisableNotifications = useCallback(() => {
    setNotificationsEnabled(false);
    notificationManager.stopPolling();
  }, []);

  const loadScheduledDownloads = async () => {
    try {
      const downloads = await schedulerAPI.getScheduled();
      setScheduledDownloads(downloads);
    } catch (err) {
      console.error("Failed to load scheduled downloads:", err);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;

    setIsSearching(true);
    setError(null);
    setSelectedAnime(null);

    try {
      const results = await schedulerAPI.searchAniList(searchQuery);
      setSearchResults(results);
      if (results.length === 0) {
        setError("No anime found on AniList. Try a different search term.");
      }
    } catch (err) {
      setError(
        `Search failed: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    } finally {
      setIsSearching(false);
    }
  };

  const handleSchedule = async () => {
    if (!selectedAnime || !selectedAnime.next_episode) return;

    setIsScheduling(true);
    setError(null);

    try {
      await schedulerAPI.scheduleDownload({
        anime: selectedAnime,
        quality,
        delay: parseInt(delay),
        recurring,
      });

      // Refresh the list
      await loadScheduledDownloads();

      // Reset selection
      setSelectedAnime(null);
      setSearchResults([]);
      setSearchQuery("");
    } catch (err) {
      setError(
        `Failed to schedule: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    } finally {
      setIsScheduling(false);
    }
  };

  const handleRemove = async (index: number) => {
    try {
      await schedulerAPI.removeScheduled(index);
      await loadScheduledDownloads();
    } catch (err) {
      setError(
        `Failed to remove: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    }
  };

  const handleStartDaemon = async () => {
    try {
      await schedulerAPI.startDaemon();
      setIsDaemonRunning(true);
    } catch (err) {
      setError(
        `Failed to start daemon: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    }
  };

  const handleCheckNow = async () => {
    try {
      const result = await schedulerAPI.checkNow();
      if (result.downloads_completed > 0) {
        await loadScheduledDownloads();
      }
    } catch (err) {
      setError(
        `Check failed: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    }
  };

  const formatTimeUntil = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = date.getTime() - now.getTime();

    if (diffMs < 0) return "Ready now";

    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    const diffHours = Math.floor(
      (diffMs % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60)
    );
    const diffMins = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));

    const parts = [];
    if (diffDays > 0) parts.push(`${diffDays}d`);
    if (diffHours > 0) parts.push(`${diffHours}h`);
    if (diffMins > 0) parts.push(`${diffMins}m`);

    return parts.join(" ") || "< 1m";
  };

  return (
    <div className="space-y-6">
      {/* Search Section */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Search className="h-5 w-5 text-primary" />
            Search Anime on AniList
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-2">
            <Input
              placeholder="Enter anime title..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              className="flex-1"
            />
            <Button onClick={handleSearch} disabled={isSearching}>
              {isSearching ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Search className="h-4 w-4" />
              )}
            </Button>
          </div>

          {/* Search Results */}
          {searchResults.length > 0 && (
            <div className="space-y-2 max-h-[300px] overflow-y-auto">
              {searchResults.map((anime) => (
                <div
                  key={anime.anilist_id}
                  className={`p-3 rounded-lg cursor-pointer transition-colors ${
                    selectedAnime?.anilist_id === anime.anilist_id
                      ? "bg-primary/20 border border-primary"
                      : "bg-muted/50 hover:bg-muted"
                  }`}
                  onClick={() => setSelectedAnime(anime)}
                >
                  <div className="font-medium">
                    {anime.title_english || anime.title_romaji}
                  </div>
                  <div className="text-sm text-muted-foreground flex items-center gap-2 mt-1">
                    <span
                      className={`px-2 py-0.5 rounded text-xs font-medium ${
                        anime.status === "RELEASING"
                          ? "bg-green-500/20 text-green-400"
                          : "bg-yellow-500/20 text-yellow-400"
                      }`}
                    >
                      {anime.status}
                    </span>
                    {anime.next_episode ? (
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        Ep {anime.next_episode.episode} on{" "}
                        {new Date(
                          anime.next_episode.airing_at
                        ).toLocaleDateString()}
                      </span>
                    ) : (
                      <span className="text-muted-foreground">
                        No upcoming episodes
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Schedule Options - Show when anime is selected */}
      {selectedAnime && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5 text-primary" />
              Schedule Download
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="p-4 bg-muted rounded-lg">
              <h3 className="font-semibold text-lg">
                {selectedAnime.title_english || selectedAnime.title_romaji}
              </h3>
              {selectedAnime.next_episode ? (
                <div className="text-sm text-muted-foreground mt-2 space-y-1">
                  <p className="flex items-center gap-2">
                    <Play className="h-4 w-4" />
                    Episode {selectedAnime.next_episode.episode}
                  </p>
                  <p className="flex items-center gap-2">
                    <Clock className="h-4 w-4" />
                    Airs:{" "}
                    {new Date(
                      selectedAnime.next_episode.airing_at
                    ).toLocaleString()}
                  </p>
                  <p className="flex items-center gap-2">
                    <Timer className="h-4 w-4" />
                    Time until:{" "}
                    {formatTimeUntil(selectedAnime.next_episode.airing_at)}
                  </p>
                </div>
              ) : (
                <p className="text-yellow-500 mt-2">
                  No upcoming episodes available
                </p>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-2">
                <Label>Quality</Label>
                <Select value={quality} onValueChange={setQuality}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1080">1080p</SelectItem>
                    <SelectItem value="720">720p</SelectItem>
                    <SelectItem value="480">480p</SelectItem>
                    <SelectItem value="360">360p</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Delay after airing</Label>
                <Select value={delay} onValueChange={setDelay}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="30">30 minutes</SelectItem>
                    <SelectItem value="60">60 minutes (recommended)</SelectItem>
                    <SelectItem value="90">90 minutes</SelectItem>
                    <SelectItem value="120">120 minutes</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Recurring</Label>
                <Select
                  value={recurring ? "yes" : "no"}
                  onValueChange={(v) => setRecurring(v === "yes")}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="yes">Auto-schedule next</SelectItem>
                    <SelectItem value="no">One-time only</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <Button
              onClick={handleSchedule}
              disabled={isScheduling || !selectedAnime.next_episode}
              className="w-full"
              size="lg"
            >
              {isScheduling ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Scheduling...
                </>
              ) : (
                <>
                  <Calendar className="mr-2 h-4 w-4" />
                  Schedule Download
                </>
              )}
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Error Display */}
      {error && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-destructive flex items-center gap-2">
              <AlertCircle className="h-4 w-4" />
              {error}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Notification Settings */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            {notificationsEnabled ? (
              <BellRing className="h-5 w-5 text-primary" />
            ) : (
              <BellOff className="h-5 w-5 text-muted-foreground" />
            )}
            Push Notifications
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-sm font-medium">
                {notificationsEnabled
                  ? "Notifications are enabled"
                  : "Enable notifications to get alerts when downloads complete"}
              </p>
              <p className="text-xs text-muted-foreground">
                {notificationPermission === "denied"
                  ? "Permission denied. Please enable notifications in your browser settings."
                  : notificationsEnabled
                    ? "You'll receive notifications when scheduled downloads complete."
                    : "Click the button to enable push notifications."}
              </p>
            </div>
            {notificationsEnabled ? (
              <Button
                variant="outline"
                size="sm"
                onClick={handleDisableNotifications}
              >
                <BellOff className="mr-2 h-4 w-4" />
                Disable
              </Button>
            ) : (
              <Button
                size="sm"
                onClick={handleEnableNotifications}
                disabled={notificationPermission === "denied"}
              >
                <BellRing className="mr-2 h-4 w-4" />
                Enable
              </Button>
            )}
          </div>

          {/* Test notification button when enabled */}
          {notificationsEnabled && (
            <div className="mt-4 pt-4 border-t">
              <Button
                variant="outline"
                size="sm"
                onClick={async () => {
                  await showLocalNotification("Test Notification 🎬", {
                    body: "This is how download notifications will appear!",
                    tag: "test",
                  });
                }}
              >
                Send Test Notification
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <Separator />

      {/* Scheduled Downloads List */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-primary" />
              Scheduled Downloads ({scheduledDownloads.length})
            </CardTitle>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={loadScheduledDownloads}
              >
                <RefreshCw className="h-4 w-4" />
              </Button>
              <Button variant="outline" size="sm" onClick={handleCheckNow}>
                Check Now
              </Button>
              <Button
                size="sm"
                onClick={handleStartDaemon}
                disabled={isDaemonRunning}
                className={isDaemonRunning ? "bg-green-600" : ""}
              >
                {isDaemonRunning ? (
                  <>
                    <CheckCircle className="mr-2 h-4 w-4" />
                    Daemon Running
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Start Daemon
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {scheduledDownloads.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <Calendar className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>No scheduled downloads</p>
              <p className="text-sm">
                Search for an airing anime above to schedule
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {scheduledDownloads.map((download, idx) => (
                <div
                  key={`${download.anime_title}-${download.episode}`}
                  className="flex items-center justify-between p-4 bg-muted/50 rounded-lg"
                >
                  <div className="flex-1">
                    <h4 className="font-medium">{download.anime_title}</h4>
                    <div className="text-sm text-muted-foreground flex flex-wrap gap-x-4 gap-y-1 mt-1">
                      <span>Episode {download.episode}</span>
                      <span>{download.quality}p</span>
                      <span>
                        {download.recurring ? "🔄 Recurring" : "One-time"}
                      </span>
                    </div>
                    <div className="text-sm mt-1">
                      <span className="text-primary">
                        {formatTimeUntil(download.download_at)}
                      </span>
                      <span className="text-muted-foreground ml-2">
                        ({new Date(download.download_at).toLocaleString()})
                      </span>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="text-destructive hover:text-destructive"
                    onClick={() => handleRemove(idx)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
