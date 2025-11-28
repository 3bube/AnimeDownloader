import os
import sys

# Set the Current Working Directory to this script directory
script_directory = os.path.dirname(os.path.realpath(__file__))
os.chdir(script_directory)

def search_anime(query: str):
    """Search for anime and return list of anime info using the established session"""
    import pahe
    from urllib.parse import quote

    # Use the same session that Playwright/curl_cffi established
    base_url = "https://animepahe.si/api"
    search_url = f"{base_url}?m=search&q={quote(query)}"

    try:
        response = pahe.session.get(search_url, timeout=10)

        if response.status_code != 200:
            print(f"Search failed with status {response.status_code}")
            return []

        # Handle both JSON response and potential HTML challenges
        content_type = response.headers.get('Content-Type', '').lower()

        if 'json' in content_type:
            data = response.json()
        else:
            # Try to parse as JSON anyway (some APIs return JSON with wrong content-type)
            try:
                data = response.json()
            except:
                print(f"Search returned non-JSON response: {response.text[:200]}...")
                return []

        anime_list = data.get("data", [])

        if not anime_list:
            return []

        # Convert to dict format for API
        results = []
        for anime in anime_list:
            results.append({
                "title": anime.get("title", ""),
                "type": anime.get("type", ""),
                "episodes": anime.get("episodes", 0),
                "status": anime.get("status", ""),
                "year": anime.get("year", 0),
                "score": anime.get("score", 0.0),
                "session_id": anime.get("session", "")
            })

        return results

    except Exception as e:
        print(f"Search error: {e}")
        return []


def get_episode_count(session_id: str) -> int:
    """Get the actual episode count for an anime"""
    import pahe
    total_episodes = pahe.get_actual_episode_count(session_id=session_id)
    if total_episodes == 0:
        return 0
    return total_episodes

def get_episodes(session_id: str, episode_range: tuple[int, int]):
    """Get episode data for the given range"""
    import pahe
    episode_data = pahe.mid_apahe(session_id=session_id, episode_range=list(episode_range))

    episodes = []
    for ep_num, ep_session_id in episode_data:
        episodes.append({
            "episode_number": ep_num,
            "session_id": ep_session_id
        })
    return episodes

def get_download_links(anime_id: str, episode_ids: list[str]):
    """Get download links for episodes"""
    import pahe
    episodes_data = pahe.dl_apahe1(anime_id=anime_id, episode_ids=episode_ids)

    # episodes_data keys are indices (0, 1, 2, ...) corresponding to episode_ids list
    result = {}
    for key in sorted(episodes_data.keys()):
        value = episodes_data[key]
        links = []
        for link_info in value:
            link, size, lang = link_info
            if lang == '':
                lang = 'jpn'
            links.append([link, size, lang])
        result[str(key)] = links  # Use string key as in API
    return result

def parse_link(url: str) -> str:
    """Parse a download link"""
    import pahe
    return pahe.dl_apahe2(url)

def get_kwik_download_link(url: str) -> str:
    """Get the final download link from kwik"""
    import kwik_token
    return kwik_token.get_dl_link(url)
