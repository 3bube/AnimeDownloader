import requests

BASE = "https://animepahe.ru/api"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json",
}


def search_anime(query: str):
    """
    Search for anime using AnimePahe's hidden JSON API.
    """
    url = f"{BASE}?m=search&q={query}"
    resp = requests.get(url, headers=HEADERS)

    if resp.status_code != 200:
        raise Exception(f"Search failed: {resp.text}")

    data = resp.json()

    # Expected frontend structure
    results = []
    for item in data.get("data", []):
        results.append({
            "title": item.get("title"),
            "type": item.get("type"),
            "episodes": item.get("episodes"),
            "status": item.get("status"),
            "year": item.get("year"),
            "score": item.get("score"),
            "session_id": item.get("session")
        })

    return results


def get_episode_count(session_id: str):
    """
    Get the number of episodes using the release endpoint.
    """
    url = f"{BASE}?m=release&id={session_id}&sort=episode_asc&page=1"
    resp = requests.get(url, headers=HEADERS)

    if resp.status_code != 200:
        raise Exception(f"Failed to get episode count: {resp.text}")

    data = resp.json()
    return data.get("total", 0)


def get_episodes(session_id: str, episode_range):
    """
    Fetch episodes for a session_id and return only selected range.
    """
    start, end = episode_range

    url = f"{BASE}?m=release&id={session_id}&sort=episode_asc"
    resp = requests.get(url, headers=HEADERS)

    if resp.status_code != 200:
        raise Exception(resp.text)

    episodes = resp.json().get("data", [])

    # Filter episodes
    filtered = [
        ep for ep in episodes
        if start <= ep.get("episode", 0) <= end
    ]

    # Format output for frontend
    return [
        {
            "episode_number": ep["episode"],
            "session_id": ep["session"]
        }
        for ep in filtered
    ]


def get_download_links(anime_id: str, episode_ids):
    """
    Get all download links for the given episode session_ids.
    """
    results = {}

    for ep_id in episode_ids:
        url = f"{BASE}?m=links&id={ep_id}&p=kwik"
        resp = requests.get(url, headers=HEADERS)

        if resp.status_code != 200:
            raise Exception(resp.text)

        results[str(ep_id)] = resp.json()

    return results


def parse_link(url: str):
    """
    Resolve redirect-based links.
    """
    resp = requests.get(url, headers=HEADERS, allow_redirects=True)
    return resp.url


def get_kwik_download_link(url: str):
    """
    Resolve kwik.cx redirect link.
    """
    resp = requests.get(url, headers=HEADERS, allow_redirects=True)
    return resp.url
