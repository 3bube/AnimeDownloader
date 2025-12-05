# grequests removed - causes gevent conflicts with ThreadPoolExecutor
# import grequests
import tqdm
import os
import sys
import asyncio
import kwik_token   # Import kwik_token module
import pahe         # Import animepahe module
from colorama import Fore, Style
from datetime import datetime, timedelta

# Detect OS and choose appropriate menu library
USE_TERMINAL_MENU = False
USE_QUESTIONARY = False
TerminalMenu = None  

if os.name == 'nt':  # Windows
    try:
        import questionary
        USE_QUESTIONARY = True
        print("Using questionary for menu (Windows)")
    except ImportError:
        print("questionary not available, falling back to simple input")
else:  # Linux, macOS, etc.
    try:
        from simple_term_menu import TerminalMenu
        USE_TERMINAL_MENU = True
        print("Using simple_term_menu for menu (Unix)")
    except ImportError:
        try:
            import questionary
            USE_QUESTIONARY = True
            print("Using questionary for menu (fallback)")
        except ImportError:
            print("No menu library available, falling back to simple input")

# Fallback simple menu function
def simple_menu(options, title="Choose an option:"):
    print(f"\n{title}")
    for i, option in enumerate(options, 1):
        print(f"{i}. {option}")
    while True:
        try:
            choice = input(f"Enter choice (1-{len(options)}): ")
            if choice.isdigit():
                index = int(choice) - 1
                if 0 <= index < len(options):
                    return index
            print("Invalid choice, try again.")
        except (EOFError, KeyboardInterrupt):
            return None

# Safe questionary function that handles event loops
def safe_questionary_select(options, title="Choose an option:"):
    try:
        # Try normal execution first
        choice = questionary.select(title, choices=options).ask()
        return options.index(choice) if choice else None
    except RuntimeError as e:
        if "cannot be called from a running event loop" in str(e):
            # Handle the event loop issue
            try:
                # Try using the thread-based approach
                import threading
                result = [None]  # Use list to store result across threads
                
                def run_questionary():
                    try:
                        choice = questionary.select(title, choices=options).ask()
                        result[0] = options.index(choice) if choice else None
                    except Exception:
                        result[0] = None
                
                thread = threading.Thread(target=run_questionary)
                thread.daemon = True
                thread.start()
                thread.join()
                return result[0]
            except Exception:
                # Fall back to simple menu
                print("Falling back to simple menu due to event loop issues...")
                return simple_menu(options, title)
        else:
            # Other runtime error, fall back to simple menu
            return simple_menu(options, title)

# Unified menu function
def show_menu(options, title="Choose an option:"):
    if USE_TERMINAL_MENU and TerminalMenu is not None:
        terminal_menu = TerminalMenu(menu_entries=options, title=title)
        return terminal_menu.show()
    elif USE_QUESTIONARY:
        return safe_questionary_select(options, title)
    else:
        return simple_menu(options, title)


# Function to extract anime titles and year to show in menu
def get_titles_from_result(list_of_anime):
    """
    Horimiya - 2021 (TV)
    """
    return [ f"{anime[0]} - {anime[4]} ({anime[1]})" for anime in list_of_anime ]


# Function to replace special characters in a string
def replace_special_characters(input_string, replacement="_"):
    special_characters = "!@#$%^&*()_+{}[]|\\:;<>,.?/~` "
    for char in special_characters:
        input_string = input_string.replace(char, replacement)
    return input_string



# Set the Current Working Directory to this script directory
script_directory = os.path.dirname(os.path.realpath(__file__))
os.chdir(script_directory)

# Import scheduler module
try:
    from scheduler import AnimeScheduler
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False
    print(f"{Fore.YELLOW}Scheduler module not available{Style.RESET_ALL}")


def show_main_menu():
    """Display the main menu and return user's choice."""
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}     Anime Downloader - Main Menu{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    
    options = [
        "Download Now - Search and download anime immediately",
        "Schedule Download - Schedule anime for automatic download",
        "View Scheduled - See all scheduled downloads",
        "Start Scheduler - Run scheduler daemon in background",
        "Exit"
    ]
    
    if not SCHEDULER_AVAILABLE:
        options = [
            "Download Now - Search and download anime immediately",
            "Exit"
        ]
    
    return show_menu(options, "What would you like to do?")


def schedule_anime_download():
    """Handle scheduling an anime download."""
    if not SCHEDULER_AVAILABLE:
        print(f"{Fore.RED}Scheduler not available{Style.RESET_ALL}")
        return
    
    scheduler = AnimeScheduler()
    
    print(f"\n{Fore.CYAN}Schedule Anime Download{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}This uses AniList to get accurate airing times{Style.RESET_ALL}\n")
    
    # Search on AniList first
    title = input("Enter anime title to search on AniList: ").strip()
    if not title:
        return
    
    print(f"\nSearching AniList for '{title}'...")
    results = scheduler.search_anime_anilist(title)
    
    if not results:
        print(f"{Fore.RED}No results found on AniList{Style.RESET_ALL}")
        return
    
    # Show results
    anilist_options = []
    for anime in results[:5]:
        display_title = anime['title_english'] or anime['title_romaji']
        status = anime['status']
        next_ep = anime.get('next_episode')
        
        if next_ep:
            ep_info = f"Ep {next_ep['episode']} on {next_ep['airing_at'].strftime('%Y-%m-%d %H:%M')}"
        else:
            ep_info = "No upcoming episodes"
        
        anilist_options.append(f"{display_title} [{status}] - {ep_info}")
    
    anilist_options.append("Cancel")
    
    choice = show_menu(anilist_options, "Select anime to schedule:")
    if choice is None or choice == len(anilist_options) - 1:
        return
    
    selected = results[choice]
    
    if not selected.get('next_episode'):
        print(f"{Fore.YELLOW}This anime has no upcoming episodes to schedule{Style.RESET_ALL}")
        return
    
    # Get scheduling preferences
    print(f"\n{Fore.GREEN}Scheduling: {selected['title_english'] or selected['title_romaji']}{Style.RESET_ALL}")
    
    quality_options = ["1080p", "720p", "480p", "360p"]
    quality_choice = show_menu(quality_options, "Select quality:")
    quality = quality_options[quality_choice].replace('p', '') if quality_choice is not None else "1080"
    
    delay_options = ["30 minutes", "60 minutes (recommended)", "90 minutes", "120 minutes"]
    delay_choice = show_menu(delay_options, "Delay after airing (for upload to AnimePahe):")
    delay_map = {0: 30, 1: 60, 2: 90, 3: 120}
    delay = delay_map.get(delay_choice, 60)
    
    recurring_options = ["Yes - Auto-schedule next episode", "No - One-time download"]
    recurring_choice = show_menu(recurring_options, "Recurring download?")
    recurring = recurring_choice == 0 if recurring_choice is not None else True
    
    # Calculate download time
    next_ep = selected['next_episode']
    download_time = next_ep['airing_at'] + timedelta(minutes=delay)
    
    # Add to schedule
    scheduler.add_scheduled_download(
        anime_title=selected['title_english'] or selected['title_romaji'],
        animepahe_title=selected['title_romaji'],
        episode=next_ep['episode'],
        download_at=download_time,
        quality=quality,
        language="jpn",
        anilist_id=selected['anilist_id'],
        recurring=recurring
    )
    
    print(f"\n{Fore.GREEN}✓ Successfully scheduled!{Style.RESET_ALL}")
    print(f"  Episode {next_ep['episode']} will download at {download_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Time until: {scheduler.format_time_until(next_ep['time_until'] + delay * 60)}")
    
    input("\nPress Enter to continue...")


def view_scheduled_downloads():
    """View all scheduled downloads."""
    if not SCHEDULER_AVAILABLE:
        print(f"{Fore.RED}Scheduler not available{Style.RESET_ALL}")
        return
    
    scheduler = AnimeScheduler()
    scheduler.list_scheduled()
    
    if scheduler.scheduled_anime:
        print("\n")
        options = ["Remove a scheduled download", "Back to main menu"]
        choice = show_menu(options, "Options:")
        
        if choice == 0:
            try:
                index = int(input("Enter number to remove: ").strip())
                scheduler.remove_scheduled(index)
            except ValueError:
                print(f"{Fore.RED}Invalid number{Style.RESET_ALL}")
    
    input("\nPress Enter to continue...")


def start_scheduler_daemon():
    """Start the scheduler daemon."""
    if not SCHEDULER_AVAILABLE:
        print(f"{Fore.RED}Scheduler not available{Style.RESET_ALL}")
        return
    
    scheduler = AnimeScheduler()
    
    if not scheduler.scheduled_anime:
        print(f"{Fore.YELLOW}No anime scheduled. Schedule some anime first!{Style.RESET_ALL}")
        input("\nPress Enter to continue...")
        return
    
    print(f"\n{Fore.CYAN}Starting scheduler daemon...{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}The scheduler will monitor and download episodes automatically.{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}Press Ctrl+C to stop and return to menu.{Style.RESET_ALL}\n")
    
    scheduler.run_daemon()


def download_now():
    """Original download flow - search and download immediately."""
    # Input: Search for anime
    query = input("Search anime : ")
    list_of_anime = pahe.search_apahe(query)

    # exit if no anime found. 
    if len(list_of_anime) == 0:
        print("No anime found.!")
        print("please try a different search term")
        input("Press enter to continue...")
        return


    # Display search results
    list_of_titles = get_titles_from_result(list_of_anime)

    # menu to select searched anime
    choice_index = show_menu(list_of_titles, "Select an anime:")

    if choice_index is None:
        print("No selection made.")
        input("Press enter to continue...")
        return

    # get the selected anime of choice
    selected_anime = list_of_anime[choice_index]


    # get the selected anime_id
    anime_id = selected_anime[6]

    # get the actual total number of episodes from the release API
    print("Fetching actual episode count...")
    total_episodes = pahe.get_actual_episode_count(session_id=anime_id)
    if total_episodes == 0:
        # Fallback to search API value if we can't get actual count
        total_episodes = selected_anime[2]
        print(f"Using search API episode count: {total_episodes}")
    else:
        print(f"Actual episode count: {total_episodes}")


    # print the selected anime details to terminal
    print("Search Result:")
    print(Fore.MAGENTA + selected_anime[0], 
        " - ", selected_anime[4],
        "\n" + Fore.CYAN + "Type:", selected_anime[1],
        "\n" + Fore.YELLOW + "Rating:", + selected_anime[5], 
        "\n" + Fore.GREEN + "Episodes:",Fore.GREEN + str(total_episodes)
    )
    # reset the foreground text color
    print(Fore.RESET, end="")

    # loop until valid episode range is provided. 
    is_not_valid_range = True
    while is_not_valid_range:

        # Input: Choose episode range
        episode_range = input("Enter Range of Episodes (default all) : ")


        # if no range is provided, default to all episodes
        if episode_range == '' or episode_range.lower() == 'all'.lower():
            episode_range = [1, total_episodes]
        # else parse the range to a list
        else:
            episode_range = episode_range.split('-')


        # convert list to tuple of integers
        episode_range = (
            # if two values are provided, use them as start and end
            [int(episode_range[0]), int(episode_range[1])]
            if len(episode_range) == 2 
            # if one value is provided, use it as start and end
            else [int(episode_range[0]), int(episode_range[0])]
        )

        # check if episode_range is valid
        if episode_range[0] < 1 or episode_range[0] > total_episodes or episode_range[1] > total_episodes :
            print(f"{Fore.RED}Episode range exceeds total number of episodes. \nSelect a valid range.")
            print(Fore.RESET, end="")
        else:
            is_not_valid_range = False


    # show the selected episode range
    print("Episode Range : ", episode_range)



    # Fetch episode IDs
    # mid_apahe now returns list of tuples: [(episode_number, session_id), ...]
    episode_data = pahe.mid_apahe(session_id=anime_id, episode_range=episode_range)

    print(f"Found {len(episode_data)} episode(s) in API response")

    # Extract session IDs and create mapping from index to episode number
    episode_ids = []
    episode_index_to_number = {}  # Maps index in episode_ids to actual episode number
    for idx, (ep_num, session_id) in enumerate(episode_data):
        episode_ids.append(session_id)
        episode_index_to_number[idx] = ep_num

    print(f"Fetching download links for {len(episode_ids)} episode(s)...")

    # Fetch episode download links
    episodes_data = pahe.dl_apahe1(anime_id=anime_id, episode_ids=episode_ids)

    print(f"Successfully fetched download links for {len(episodes_data)} episode(s)")
    if len(episodes_data) < len(episode_ids):
        failed_indices = set(range(len(episode_ids))) - set(episodes_data.keys())
        failed_episodes = [episode_index_to_number[idx] for idx in failed_indices if idx in episode_index_to_number]
        print(f"Warning: {len(failed_indices)} episode(s) failed to fetch: {failed_episodes}")


    # Organize episode data
    # episodes_data keys are indices (0, 1, 2, ...) corresponding to episode_ids list
    # We need to map these indices to actual episode numbers using episode_index_to_number
    episodes = {}
    # Sort the keys to ensure we process episodes in order
    for key in sorted(episodes_data.keys()):
        # key is the index in episode_ids list (0-based)
        # Map it to the actual episode number using our mapping
        if key in episode_index_to_number:
            episode_number = episode_index_to_number[key]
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
            episodes[episode_number] = sorted_links

    # Check if we have any episodes before proceeding
    if not episodes:
        print(f"\nError: No episodes were found for the requested range [{episode_range[0]}-{episode_range[1]}]")
        print("This could mean:")
        print("  1. The episodes don't exist yet")
        print("  2. The episode numbering is different (e.g., Season 2 continues from Season 1)")
        print("  3. The API is temporarily unavailable")
        print("\nPlease try again or check the episode numbers.")
        input("Press enter to continue...")
        return

    # Input: Choose language and quality
    # Use the first available episode to get language/quality options
    first_episode = min(episodes.keys())
    available_langs = list(episodes[first_episode].keys())
    print("Languages Available:")
    lang_index = show_menu(available_langs, "Select language:")

    if lang_index is None:
        print("No language selected.")
        input("Press enter to continue...")
        return

    lang = available_langs[lang_index]

    available_quality = list(episodes[first_episode][lang])
    # sorting the quality list to show the highest quality first
    available_quality.sort(reverse=True)
    available_quality_str = [str(i) for i in available_quality]

    print("Quality Available:")
    quality_index = show_menu(available_quality_str, "Select quality:")

    if quality_index is None:
        print("No quality selected.")
        input("Press enter to continue...")
        return

    quality = int(available_quality_str[quality_index])


    # Update episodes dictionary to contain selected download link
    for key, items in episodes.items():
        backup_quality = list(episodes[key][lang])[-1]
        try:
            episodes[key] = episodes[key][lang][quality][0]
        except:
            try:
                episodes[key] = episodes[key][lang][backup_quality][0]
            except:
                pass


    # Fetch video links
    for key, value in tqdm.tqdm(episodes.items(), desc="Parsing links... "):
        episodes[key] = pahe.dl_apahe2(value)


    # Confirmation and download initiation
    _ = input("\nStarting To Download in current directory. Make sure to connect to Wifi. \nPress Enter to continue...")



    # Create a directory for the anime in Downloads directory if it doesn't exist 
    title = replace_special_characters(selected_anime[0])
    
    # Save current directory to return to it later
    original_dir = os.getcwd()
    
    os.mkdir("Downloads") if not os.path.exists("Downloads") else None
    os.chdir("Downloads")
    if not os.path.exists(title):
        os.makedirs(title)

    print("\nDownloading in ", os.getcwd() + os.sep + title + "\n")

    # Download episodes
    for key, value in tqdm.tqdm(episodes.items(), desc="Downloading Episodes"):
        destination = os.path.join(title,f"{key}_{lang}_{quality}.mp4")
        download_link = kwik_token.get_dl_link(value)
        pahe.download_file(url=download_link, destination=destination)
    
    print(f"\n{Fore.GREEN}Download complete!{Style.RESET_ALL}")
    
    # Return to original directory
    os.chdir(original_dir)
    
    input("\nPress Enter to continue...")


# =============================================================================
# MAIN PROGRAM ENTRY POINT
# =============================================================================

def main():
    """Main program loop with menu."""
    while True:
        choice = show_main_menu()
        
        if choice is None:
            print("Exiting...")
            break
        
        if SCHEDULER_AVAILABLE:
            if choice == 0:  # Download Now
                download_now()
            elif choice == 1:  # Schedule Download
                schedule_anime_download()
            elif choice == 2:  # View Scheduled
                view_scheduled_downloads()
            elif choice == 3:  # Start Scheduler
                start_scheduler_daemon()
            elif choice == 4:  # Exit
                print(f"{Fore.GREEN}Goodbye!{Style.RESET_ALL}")
                break
        else:
            # Scheduler not available - simplified menu
            if choice == 0:  # Download Now
                download_now()
            elif choice == 1:  # Exit
                print(f"{Fore.GREEN}Goodbye!{Style.RESET_ALL}")
                break


if __name__ == "__main__":
    main()