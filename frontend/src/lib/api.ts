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
