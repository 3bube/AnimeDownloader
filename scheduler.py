"""
Anime Download Scheduler Module

This module provides functionality to:
1. Fetch anime airing schedules from AniList API
2. Schedule automatic downloads when new episodes air
3. Persist scheduled downloads to survive restarts
"""

import requests
import json
import time
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List, Any
from colorama import Fore, Style

# Import local modules
import pahe
import kwik_token


class AnimeScheduler:
    """
    Manages scheduled anime downloads using AniList API for airing information.
    """
    
    ANILIST_API_URL = "https://graphql.anilist.co"
    
    def __init__(self, schedule_file: str = "scheduled_downloads.json"):
        self.schedule_file = Path(schedule_file)
        self.scheduled_anime: List[Dict[str, Any]] = []
        self.download_dir = Path("Downloads")
        self.load_schedule()
    
    def _graphql_request(self, query: str, variables: dict) -> Optional[dict]:
        """Make a GraphQL request to AniList API."""
        try:
            response = requests.post(
                self.ANILIST_API_URL,
                json={'query': query, 'variables': variables},
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
            else:
                print(f"{Fore.RED}AniList API error: {response.status_code}{Style.RESET_ALL}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"{Fore.RED}Failed to connect to AniList API: {e}{Style.RESET_ALL}")
            return None
    
    def search_anime_anilist(self, title: str) -> List[Dict]:
        """
        Search for anime on AniList to get accurate airing information.
        
        Returns a list of matching anime with their airing schedules.
        """
        query = '''
        query ($search: String) {
            Page(page: 1, perPage: 10) {
                media(search: $search, type: ANIME, sort: SEARCH_MATCH) {
                    id
                    title {
                        romaji
                        english
                        native
                    }
                    status
                    episodes
                    nextAiringEpisode {
                        airingAt
                        episode
                        timeUntilAiring
                    }
                    airingSchedule(notYetAired: true, page: 1, perPage: 5) {
                        nodes {
                            airingAt
                            episode
                            timeUntilAiring
                        }
                    }
                    seasonYear
                    season
                    format
                    coverImage {
                        medium
                    }
                }
            }
        }
        '''
        
        result = self._graphql_request(query, {'search': title})
        if not result:
            return []
        
        media_list = result.get('data', {}).get('Page', {}).get('media', [])
        anime_results = []
        
        for media in media_list:
            anime_info = {
                'anilist_id': media['id'],
                'title_romaji': media['title']['romaji'],
                'title_english': media['title']['english'],
                'title_native': media['title']['native'],
                'status': media['status'],  # RELEASING, FINISHED, NOT_YET_RELEASED, etc.
                'total_episodes': media['episodes'],
                'season': media['season'],
                'year': media['seasonYear'],
                'format': media['format'],  # TV, MOVIE, OVA, etc.
                'next_episode': None,
                'upcoming_episodes': []
            }
            
            # Get next airing episode info
            if media.get('nextAiringEpisode'):
                next_ep = media['nextAiringEpisode']
                anime_info['next_episode'] = {
                    'episode': next_ep['episode'],
                    'airing_at': datetime.fromtimestamp(next_ep['airingAt']),
                    'airing_at_unix': next_ep['airingAt'],
                    'time_until': next_ep['timeUntilAiring']
                }
            
            # Get upcoming episodes schedule
            if media.get('airingSchedule', {}).get('nodes'):
                for ep in media['airingSchedule']['nodes']:
                    anime_info['upcoming_episodes'].append({
                        'episode': ep['episode'],
                        'airing_at': datetime.fromtimestamp(ep['airingAt']),
                        'airing_at_unix': ep['airingAt'],
                        'time_until': ep['timeUntilAiring']
                    })
            
            anime_results.append(anime_info)
        
        return anime_results
    
    def get_airing_schedule(self, title: str) -> Optional[Dict]:
        """
        Get the next airing episode info for a specific anime.
        
        Returns dict with airing information or None if not found/not airing.
        """
        results = self.search_anime_anilist(title)
        if not results:
            return None
        
        # Return the first result (best match)
        anime = results[0]
        
        if anime['status'] != 'RELEASING':
            print(f"{Fore.YELLOW}Note: '{anime['title_romaji']}' status is {anime['status']}{Style.RESET_ALL}")
        
        if not anime['next_episode']:
            print(f"{Fore.YELLOW}No upcoming episodes found for '{anime['title_romaji']}'{Style.RESET_ALL}")
            return None
        
        return anime
    
    def get_airing_today(self) -> List[Dict]:
        """
        Get all anime airing today from AniList.
        """
        # Get today's timestamp range
        now = datetime.now()
        today_start = datetime(now.year, now.month, now.day).timestamp()
        today_end = today_start + 86400  # +24 hours
        
        query = '''
        query ($airingAtGreater: Int, $airingAtLesser: Int) {
            Page(page: 1, perPage: 50) {
                airingSchedules(airingAt_greater: $airingAtGreater, airingAt_lesser: $airingAtLesser, sort: TIME) {
                    airingAt
                    episode
                    media {
                        id
                        title {
                            romaji
                            english
                        }
                        status
                        episodes
                    }
                }
            }
        }
        '''
        
        result = self._graphql_request(query, {
            'airingAtGreater': int(today_start),
            'airingAtLesser': int(today_end)
        })
        
        if not result:
            return []
        
        schedules = result.get('data', {}).get('Page', {}).get('airingSchedules', [])
        airing_today = []
        
        for schedule in schedules:
            airing_today.append({
                'title': schedule['media']['title']['romaji'] or schedule['media']['title']['english'],
                'episode': schedule['episode'],
                'airing_at': datetime.fromtimestamp(schedule['airingAt']),
                'anilist_id': schedule['media']['id'],
                'status': schedule['media']['status'],
                'total_episodes': schedule['media']['episodes']
            })
        
        return airing_today
    
    def format_time_until(self, seconds: int) -> str:
        """Format seconds into a human-readable time string."""
        if seconds < 0:
            return "Already aired"
        
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60
        
        parts = []
        if days > 0:
            parts.append(f"{days}d")
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        
        return " ".join(parts) if parts else "< 1m"
    
    def add_scheduled_download(
        self,
        anime_title: str,
        animepahe_title: str,
        episode: int,
        download_at: datetime,
        quality: str = "1080",
        language: str = "jpn",
        anilist_id: Optional[int] = None,
        recurring: bool = False
    ) -> bool:
        """
        Add a new scheduled download.
        
        Parameters:
            anime_title: Display title of the anime
            animepahe_title: Title to search on AnimePahe
            episode: Episode number to download
            download_at: When to attempt the download
            quality: Video quality (720, 1080, etc.)
            language: Audio language (jpn, eng, etc.)
            anilist_id: AniList ID for tracking
            recurring: If True, will auto-schedule next episode after download
        """
        # Check for duplicates
        for item in self.scheduled_anime:
            if (item['animepahe_title'].lower() == animepahe_title.lower() and 
                item['episode'] == episode):
                print(f"{Fore.YELLOW}Episode {episode} of '{anime_title}' is already scheduled.{Style.RESET_ALL}")
                return False
        
        schedule_entry = {
            'anime_title': anime_title,
            'animepahe_title': animepahe_title,
            'episode': episode,
            'download_at': download_at.isoformat(),
            'quality': quality,
            'language': language,
            'anilist_id': anilist_id,
            'recurring': recurring,
            'status': 'pending',  # pending, downloading, completed, failed
            'created_at': datetime.now().isoformat(),
            'attempts': 0,
            'max_attempts': 5  # Retry up to 5 times if episode not available
        }
        
        self.scheduled_anime.append(schedule_entry)
        self.save_schedule()
        
        print(f"{Fore.GREEN}✓ Scheduled: {anime_title} Episode {episode}{Style.RESET_ALL}")
        print(f"  Download at: {download_at.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return True
    
    def schedule_anime(
        self,
        title: str,
        quality: str = "1080",
        language: str = "jpn",
        delay_minutes: int = 60,
        recurring: bool = True
    ) -> bool:
        """
        Schedule download for an anime's next episode.
        
        Parameters:
            title: Anime title to search
            quality: Preferred video quality
            language: Preferred audio language
            delay_minutes: Minutes to wait after airing (for upload to AnimePahe)
            recurring: Auto-schedule next episode after successful download
        """
        print(f"\n{Fore.CYAN}Searching for '{title}' on AniList...{Style.RESET_ALL}")
        
        anime_info = self.get_airing_schedule(title)
        if not anime_info:
            print(f"{Fore.RED}Could not find airing schedule for: {title}{Style.RESET_ALL}")
            return False
        
        if not anime_info['next_episode']:
            print(f"{Fore.RED}No upcoming episodes for: {anime_info['title_romaji']}{Style.RESET_ALL}")
            return False
        
        next_ep = anime_info['next_episode']
        
        # Add delay for episode to be uploaded to AnimePahe
        download_time = next_ep['airing_at'] + timedelta(minutes=delay_minutes)
        
        # Display info
        display_title = anime_info['title_english'] or anime_info['title_romaji']
        print(f"\n{Fore.GREEN}Found: {display_title}{Style.RESET_ALL}")
        print(f"  Status: {anime_info['status']}")
        print(f"  Next Episode: {next_ep['episode']}")
        print(f"  Airs at: {next_ep['airing_at'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Time until: {self.format_time_until(next_ep['time_until'])}")
        print(f"  Download scheduled for: {download_time.strftime('%Y-%m-%d %H:%M:%S')} (+{delay_minutes}min delay)")
        
        return self.add_scheduled_download(
            anime_title=display_title,
            animepahe_title=anime_info['title_romaji'],  # Use romaji for AnimePahe search
            episode=next_ep['episode'],
            download_at=download_time,
            quality=quality,
            language=language,
            anilist_id=anime_info['anilist_id'],
            recurring=recurring
        )
    
    def save_schedule(self):
        """Save scheduled downloads to JSON file."""
        with open(self.schedule_file, 'w', encoding='utf-8') as f:
            json.dump(self.scheduled_anime, f, indent=2, ensure_ascii=False)
    
    def load_schedule(self):
        """Load scheduled downloads from JSON file."""
        if self.schedule_file.exists():
            try:
                with open(self.schedule_file, 'r', encoding='utf-8') as f:
                    self.scheduled_anime = json.load(f)
                print(f"Loaded {len(self.scheduled_anime)} scheduled download(s)")
            except (json.JSONDecodeError, IOError) as e:
                print(f"{Fore.YELLOW}Warning: Could not load schedule file: {e}{Style.RESET_ALL}")
                self.scheduled_anime = []
        else:
            self.scheduled_anime = []
    
    def list_scheduled(self):
        """Display all scheduled downloads."""
        if not self.scheduled_anime:
            print(f"{Fore.YELLOW}No scheduled downloads.{Style.RESET_ALL}")
            return
        
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Scheduled Downloads ({len(self.scheduled_anime)} total){Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        
        for i, item in enumerate(self.scheduled_anime, 1):
            download_at = datetime.fromisoformat(item['download_at'])
            now = datetime.now()
            time_until = (download_at - now).total_seconds()
            
            status_color = {
                'pending': Fore.YELLOW,
                'downloading': Fore.CYAN,
                'completed': Fore.GREEN,
                'failed': Fore.RED
            }.get(item['status'], Fore.WHITE)
            
            print(f"\n{i}. {Fore.WHITE}{item['anime_title']}{Style.RESET_ALL}")
            print(f"   Episode: {item['episode']}")
            print(f"   Quality: {item['quality']}p | Language: {item['language']}")
            print(f"   Download at: {download_at.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Time until: {self.format_time_until(int(time_until))}")
            print(f"   Status: {status_color}{item['status']}{Style.RESET_ALL}")
            print(f"   Recurring: {'Yes' if item.get('recurring') else 'No'}")
            if item['attempts'] > 0:
                print(f"   Attempts: {item['attempts']}/{item['max_attempts']}")
    
    def remove_scheduled(self, index: int) -> bool:
        """Remove a scheduled download by index (1-based)."""
        if 1 <= index <= len(self.scheduled_anime):
            removed = self.scheduled_anime.pop(index - 1)
            self.save_schedule()
            print(f"{Fore.GREEN}Removed: {removed['anime_title']} Episode {removed['episode']}{Style.RESET_ALL}")
            return True
        else:
            print(f"{Fore.RED}Invalid index. Use 'list' to see scheduled downloads.{Style.RESET_ALL}")
            return False
    
    def _replace_special_characters(self, input_string: str, replacement: str = "_") -> str:
        """Replace special characters in a string for safe filenames."""
        special_characters = "!@#$%^&*()_+{}[]|\\:;<>,.?/~` "
        for char in special_characters:
            input_string = input_string.replace(char, replacement)
        return input_string
    
    def _download_episode(self, item: Dict) -> bool:
        """
        Attempt to download a scheduled episode.
        
        Returns True if successful, False otherwise.
        """
        anime_title = item['anime_title']
        search_title = item['animepahe_title']
        episode_num = item['episode']
        quality = item['quality']
        language = item['language']
        
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Downloading: {anime_title} - Episode {episode_num}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        
        try:
            # Search for anime on AnimePahe
            print(f"Searching AnimePahe for '{search_title}'...")
            search_results = pahe.search_apahe(search_title)
            
            if not search_results:
                print(f"{Fore.RED}Anime not found on AnimePahe: {search_title}{Style.RESET_ALL}")
                return False
            
            # Use the first result (best match)
            selected_anime = search_results[0]
            anime_id = selected_anime[6]
            
            print(f"Found: {selected_anime[0]} ({selected_anime[4]})")
            
            # Get episode
            episode_range = [episode_num, episode_num]
            episode_data = pahe.mid_apahe(session_id=anime_id, episode_range=episode_range)
            
            if not episode_data:
                print(f"{Fore.YELLOW}Episode {episode_num} not available yet on AnimePahe{Style.RESET_ALL}")
                return False
            
            # Get download links
            episode_ids = [session_id for _, session_id in episode_data]
            episodes_data = pahe.dl_apahe1(anime_id=anime_id, episode_ids=episode_ids)
            
            if not episodes_data:
                print(f"{Fore.RED}Could not fetch download links{Style.RESET_ALL}")
                return False
            
            # Process download links
            episodes = {}
            for key in episodes_data.keys():
                value = episodes_data[key]
                sorted_links = {}
                for link_info in value:
                    link, size, lang = link_info
                    size = int(size.split('p')[0])
                    if lang == '':
                        lang = 'jpn'
                    if lang not in sorted_links:
                        sorted_links[lang] = {}
                    if size not in sorted_links[lang]:
                        sorted_links[lang][size] = []
                    sorted_links[lang][size].append(link)
                episodes[episode_num] = sorted_links
            
            if not episodes or episode_num not in episodes:
                print(f"{Fore.RED}Could not process download links{Style.RESET_ALL}")
                return False
            
            # Select quality and language
            ep_data = episodes[episode_num]
            
            # Try to get the requested language, fallback to first available
            if language not in ep_data:
                language = list(ep_data.keys())[0]
                print(f"{Fore.YELLOW}Using language: {language}{Style.RESET_ALL}")
            
            # Try to get requested quality, fallback to highest available
            available_qualities = sorted(ep_data[language].keys(), reverse=True)
            selected_quality = int(quality)
            if selected_quality not in available_qualities:
                selected_quality = available_qualities[0]
                print(f"{Fore.YELLOW}Using quality: {selected_quality}p{Style.RESET_ALL}")
            
            download_link = ep_data[language][selected_quality][0]
            
            # Get the actual video URL
            print("Parsing video link...")
            video_page = pahe.dl_apahe2(download_link)
            final_link = kwik_token.get_dl_link(video_page)
            
            # Create download directory
            title_safe = self._replace_special_characters(anime_title)
            self.download_dir.mkdir(exist_ok=True)
            anime_dir = self.download_dir / title_safe
            anime_dir.mkdir(exist_ok=True)
            
            destination = anime_dir / f"{episode_num}_{language}_{selected_quality}.mp4"
            
            print(f"Downloading to: {destination}")
            pahe.download_file(url=final_link, destination=str(destination))
            
            print(f"{Fore.GREEN}✓ Download complete: {destination}{Style.RESET_ALL}")
            return True
            
        except Exception as e:
            print(f"{Fore.RED}Download failed: {str(e)}{Style.RESET_ALL}")
            import traceback
            traceback.print_exc()
            return False
    
    def _schedule_next_episode(self, item: Dict):
        """Schedule the next episode for a recurring anime."""
        if not item.get('anilist_id'):
            return
        
        # Query AniList for the next episode
        query = '''
        query ($id: Int) {
            Media(id: $id, type: ANIME) {
                title { romaji english }
                nextAiringEpisode {
                    airingAt
                    episode
                    timeUntilAiring
                }
            }
        }
        '''
        
        result = self._graphql_request(query, {'id': item['anilist_id']})
        if not result:
            return
        
        media = result.get('data', {}).get('Media')
        if not media or not media.get('nextAiringEpisode'):
            print(f"{Fore.YELLOW}No more episodes to schedule for {item['anime_title']}{Style.RESET_ALL}")
            return
        
        next_ep = media['nextAiringEpisode']
        download_time = datetime.fromtimestamp(next_ep['airingAt']) + timedelta(minutes=60)
        
        self.add_scheduled_download(
            anime_title=item['anime_title'],
            animepahe_title=item['animepahe_title'],
            episode=next_ep['episode'],
            download_at=download_time,
            quality=item['quality'],
            language=item['language'],
            anilist_id=item['anilist_id'],
            recurring=True
        )
    
    def check_and_download(self) -> int:
        """
        Check for scheduled downloads that are due and execute them.
        
        Returns the number of successful downloads.
        """
        now = datetime.now()
        downloads_completed = 0
        
        for item in self.scheduled_anime[:]:  # Copy list to allow modification
            if item['status'] not in ['pending', 'failed']:
                continue
            
            download_at = datetime.fromisoformat(item['download_at'])
            
            if now >= download_at:
                item['status'] = 'downloading'
                item['attempts'] += 1
                self.save_schedule()
                
                success = self._download_episode(item)
                
                if success:
                    item['status'] = 'completed'
                    downloads_completed += 1
                    
                    # Schedule next episode if recurring
                    if item.get('recurring'):
                        self._schedule_next_episode(item)
                    
                    # Remove completed download
                    self.scheduled_anime.remove(item)
                else:
                    if item['attempts'] >= item['max_attempts']:
                        item['status'] = 'failed'
                        print(f"{Fore.RED}Max attempts reached for {item['anime_title']} Ep {item['episode']}{Style.RESET_ALL}")
                    else:
                        # Retry in 30 minutes
                        item['status'] = 'pending'
                        item['download_at'] = (datetime.now() + timedelta(minutes=30)).isoformat()
                        print(f"{Fore.YELLOW}Will retry in 30 minutes (attempt {item['attempts']}/{item['max_attempts']}){Style.RESET_ALL}")
                
                self.save_schedule()
        
        return downloads_completed
    
    def run_daemon(self, check_interval: int = 60):
        """
        Run the scheduler as a daemon, checking for due downloads periodically.
        
        Parameters:
            check_interval: Seconds between checks (default 60)
        """
        print(f"\n{Fore.GREEN}Scheduler daemon started{Style.RESET_ALL}")
        print(f"Checking every {check_interval} seconds")
        print(f"Press Ctrl+C to stop\n")
        
        try:
            while True:
                # Check for downloads
                pending = [i for i in self.scheduled_anime if i['status'] in ['pending', 'failed']]
                if pending:
                    next_download = min(pending, key=lambda x: x['download_at'])
                    download_at = datetime.fromisoformat(next_download['download_at'])
                    time_until = (download_at - datetime.now()).total_seconds()
                    
                    if time_until > 0:
                        print(f"\r{Fore.CYAN}Next: {next_download['anime_title']} Ep {next_download['episode']} in {self.format_time_until(int(time_until))}{Style.RESET_ALL}    ", end='')
                    else:
                        print(f"\r{Fore.YELLOW}Checking for due downloads...{Style.RESET_ALL}    ", end='')
                
                completed = self.check_and_download()
                if completed > 0:
                    print(f"\n{Fore.GREEN}Completed {completed} download(s){Style.RESET_ALL}")
                
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}Scheduler stopped{Style.RESET_ALL}")
            self.save_schedule()


def interactive_schedule():
    """Interactive CLI for scheduling anime downloads."""
    from colorama import init
    init()  # Initialize colorama
    
    scheduler = AnimeScheduler()
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}       Anime Download Scheduler{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    while True:
        print(f"\n{Fore.WHITE}Commands:{Style.RESET_ALL}")
        print("  1. schedule  - Schedule a new anime download")
        print("  2. list      - View scheduled downloads")
        print("  3. remove    - Remove a scheduled download")
        print("  4. today     - Show anime airing today")
        print("  5. search    - Search anime on AniList")
        print("  6. start     - Start the scheduler daemon")
        print("  7. check     - Check and download due episodes now")
        print("  8. exit      - Exit")
        
        try:
            choice = input(f"\n{Fore.GREEN}Enter command: {Style.RESET_ALL}").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        
        if choice in ['1', 'schedule']:
            title = input("Enter anime title: ").strip()
            if not title:
                continue
            
            quality = input("Quality (720/1080) [1080]: ").strip() or "1080"
            delay = input("Delay after airing in minutes [60]: ").strip() or "60"
            recurring = input("Auto-schedule next episode? (y/n) [y]: ").strip().lower() != 'n'
            
            scheduler.schedule_anime(
                title=title,
                quality=quality,
                delay_minutes=int(delay),
                recurring=recurring
            )
        
        elif choice in ['2', 'list']:
            scheduler.list_scheduled()
        
        elif choice in ['3', 'remove']:
            scheduler.list_scheduled()
            if scheduler.scheduled_anime:
                try:
                    index = int(input("Enter number to remove: ").strip())
                    scheduler.remove_scheduled(index)
                except ValueError:
                    print(f"{Fore.RED}Invalid number{Style.RESET_ALL}")
        
        elif choice in ['4', 'today']:
            print(f"\n{Fore.CYAN}Anime airing today:{Style.RESET_ALL}")
            airing = scheduler.get_airing_today()
            if airing:
                for anime in airing:
                    print(f"  • {anime['title']} - Episode {anime['episode']} at {anime['airing_at'].strftime('%H:%M')}")
            else:
                print("  No anime airing today (or couldn't fetch schedule)")
        
        elif choice in ['5', 'search']:
            title = input("Search anime: ").strip()
            if not title:
                continue
            
            results = scheduler.search_anime_anilist(title)
            if results:
                for i, anime in enumerate(results[:5], 1):
                    display_title = anime['title_english'] or anime['title_romaji']
                    status = anime['status']
                    next_ep = anime['next_episode']
                    
                    print(f"\n{i}. {Fore.WHITE}{display_title}{Style.RESET_ALL}")
                    print(f"   Status: {status}")
                    if next_ep:
                        print(f"   Next: Episode {next_ep['episode']} at {next_ep['airing_at'].strftime('%Y-%m-%d %H:%M')}")
                        print(f"   Time until: {scheduler.format_time_until(next_ep['time_until'])}")
                    else:
                        print(f"   No upcoming episodes")
            else:
                print(f"{Fore.YELLOW}No results found{Style.RESET_ALL}")
        
        elif choice in ['6', 'start']:
            scheduler.run_daemon()
        
        elif choice in ['7', 'check']:
            print("Checking for due downloads...")
            completed = scheduler.check_and_download()
            print(f"Completed {completed} download(s)")
        
        elif choice in ['8', 'exit', 'quit', 'q']:
            print(f"{Fore.GREEN}Goodbye!{Style.RESET_ALL}")
            break
        
        else:
            print(f"{Fore.YELLOW}Unknown command. Try again.{Style.RESET_ALL}")


if __name__ == "__main__":
    interactive_schedule()
