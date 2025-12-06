import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

export interface AnimeInfo {
  title: string;
  type: string;
  episodes: number;
  status: string;
  year: number;
  score: number;
  session_id: string;
}

export interface EpisodeData {
  episode_number: number;
  session_id: string;
}

// Download link info is a tuple: [link, size, lang]
export type DownloadLinkInfo = [string, string, string];

// AniList types for scheduler
export interface AniListNextEpisode {
  episode: number;
  airing_at: string;
  airing_at_unix: number;
  time_until: number;
}

export interface AniListAnime {
  anilist_id: number;
  title_romaji: string;
  title_english: string | null;
  title_native: string | null;
  status: string;
  total_episodes: number | null;
  season: string | null;
  year: number | null;
  format: string;
  next_episode: AniListNextEpisode | null;
  upcoming_episodes: AniListNextEpisode[];
}

export interface ScheduledDownload {
  anime_title: string;
  animepahe_title: string;
  episode: number;
  download_at: string;
  quality: string;
  language: string;
  anilist_id: number | null;
  recurring: boolean;
  status: string;
}

export interface ScheduleRequest {
  anime: AniListAnime;
  quality: string;
  delay: number;
  recurring: boolean;
}

export const animeAPI = {
  search: async (query: string): Promise<AnimeInfo[]> => {
    const response = await api.post<AnimeInfo[]>("/api/search", { query });
    return response.data;
  },

  getEpisodeCount: async (sessionId: string): Promise<number> => {
    const response = await api.get<{ episode_count: number }>(
      `/api/anime/${sessionId}/episodes`
    );
    return response.data.episode_count;
  },

  getEpisodes: async (
    sessionId: string,
    episodeRange: [number, number]
  ): Promise<EpisodeData[]> => {
    const response = await api.post<{ episodes: EpisodeData[] }>(
      "/api/episodes",
      {
        session_id: sessionId,
        episode_range: episodeRange,
      }
    );
    return response.data.episodes;
  },

  getDownloadLinks: async (
    animeId: string,
    episodeIds: string[]
  ): Promise<Record<number, DownloadLinkInfo[]>> => {
    const response = await api.post<{
      episodes: Record<string, DownloadLinkInfo[]>;
    }>("/api/download-links", {
      anime_id: animeId,
      episode_ids: episodeIds,
    });

    // Convert string keys to numbers
    const result: Record<number, DownloadLinkInfo[]> = {};
    for (const [key, value] of Object.entries(response.data.episodes)) {
      result[Number(key)] = value as DownloadLinkInfo[];
    }
    return result;
  },

  parseLink: async (url: string): Promise<string> => {
    const response = await api.post<{ final_link: string }>("/api/parse-link", {
      url,
    });
    return response.data.final_link;
  },

  getKwikLink: async (url: string): Promise<string> => {
    const response = await api.post<{ download_link: string }>(
      "/api/get-kwik-link",
      {
        url,
      }
    );
    return response.data.download_link;
  },
};

// Scheduler API
export const schedulerAPI = {
  searchAniList: async (query: string): Promise<AniListAnime[]> => {
    const response = await api.get<AniListAnime[]>("/api/scheduler/search", {
      params: { q: query },
    });
    return response.data;
  },

  getAiringToday: async (): Promise<AniListAnime[]> => {
    const response = await api.get<AniListAnime[]>(
      "/api/scheduler/airing-today"
    );
    return response.data;
  },

  scheduleDownload: async (
    request: ScheduleRequest
  ): Promise<{ success: boolean }> => {
    const response = await api.post<{ success: boolean }>(
      "/api/scheduler/schedule",
      request
    );
    return response.data;
  },

  getScheduled: async (): Promise<ScheduledDownload[]> => {
    const response = await api.get<ScheduledDownload[]>(
      "/api/scheduler/scheduled"
    );
    return response.data;
  },

  removeScheduled: async (index: number): Promise<{ success: boolean }> => {
    const response = await api.delete<{ success: boolean }>(
      `/api/scheduler/scheduled/${index}`
    );
    return response.data;
  },

  startDaemon: async (): Promise<{ success: boolean; message: string }> => {
    const response = await api.post<{ success: boolean; message: string }>(
      "/api/scheduler/daemon/start"
    );
    return response.data;
  },

  checkNow: async (): Promise<{ downloads_completed: number }> => {
    const response = await api.post<{ downloads_completed: number }>(
      "/api/scheduler/check"
    );
    return response.data;
  },

  getDaemonStatus: async (): Promise<{ running: boolean }> => {
    const response = await api.get<{ running: boolean }>(
      "/api/scheduler/daemon/status"
    );
    return response.data;
  },
};

// Notification types
export interface NotificationItem {
  id: string;
  title: string;
  body: string;
  timestamp: string;
  type: "download_complete" | "download_failed" | "download_starting" | "info";
  read: boolean;
  data?: {
    anime_title?: string;
    episode?: number;
    quality?: string;
  };
}

// Notification API
export const notificationAPI = {
  getNotifications: async (since?: string): Promise<NotificationItem[]> => {
    const params = since ? { since } : {};
    const response = await api.get<NotificationItem[]>("/api/notifications", {
      params,
    });
    return response.data;
  },

  markAsRead: async (notificationId: string): Promise<{ success: boolean }> => {
    const response = await api.post<{ success: boolean }>(
      `/api/notifications/${notificationId}/read`
    );
    return response.data;
  },

  clearAll: async (): Promise<{ success: boolean }> => {
    const response = await api.delete<{ success: boolean }>(
      "/api/notifications"
    );
    return response.data;
  },

  // Subscribe to push notifications (send subscription to server)
  subscribePush: async (
    subscription: PushSubscription
  ): Promise<{ success: boolean }> => {
    const response = await api.post<{ success: boolean }>(
      "/api/notifications/subscribe",
      subscription.toJSON()
    );
    return response.data;
  },

  // Unsubscribe from push notifications
  unsubscribePush: async (endpoint: string): Promise<{ success: boolean }> => {
    const response = await api.post<{ success: boolean }>(
      "/api/notifications/unsubscribe",
      { endpoint }
    );
    return response.data;
  },
};
