"""Extracting game details from EPIC games"""

import requests as req
from dotenv import load_dotenv
from os import environ
from datetime import datetime, timedelta


def get_games_data(config) ->list[dict]:
    """Returns games json data."""
    try:
        # Get API endpoint from config
        url = config.get('EPIC_GAMES_API_URL')
        
        # Make GET request to Epic Games API
        response = req.get(url)
        response.raise_for_status()  # Raise exception for bad status codes
        
        # Return the JSON data as list of dictionaries
        return response.json()
    except req.exceptions.RequestException as e:
        print(f"Error fetching games data: {e}")
        return []
    except ValueError as e:
        print(f"Error parsing JSON response: {e}")
        return []


def get_game_title(game_obj: dict) -> str:
    """Returns title from game json object."""
    return game_obj['title']


def get_game_description(game_obj: dict) -> str:
    """Returns game description from game json object."""
    return game_obj['description']


def get_game_description(game_obj: dict) -> str:
    """Returns game description from game json object."""
    return game_obj['description']


def get_tags(game_obj: dict) -> list[str]:
    """Returns tag ids from game json object."""
    game_tags = []
    tags = game_obj['tags']
    for tag in tags:
        game_tags.append(tag['name'])
    return game_tags


def get_developer(game_obj: dict) -> str:
    """Returns developer from game json object."""
    return game_obj['developerDisplayName']


def get_publisher(game_obj: dict) -> str:
    """Returns publisher from game json object."""
    return game_obj['publisherDisplayName']


def get_price(game_obj: dict) -> float:
    """Returns price from game json object."""
    return game_obj['currentPrice']/100


def get_release_date(game_obj: dict):
    """Returns release date from game json object."""
    return str(datetime.fromisoformat(game_obj['releaseDate'][:-5]))


def get_platform_ids(game_tags: list[str]) -> list[int]:
    """Returns platform ids from game json object."""
    platform_id_translations = {'Windows': 1, 'Mac OS': 2}
    platform_ids = []
    for tag in game_tags:
        platform_id = platform_id_translations.get(tag, None)
        if platform_id is not None:
            platform_ids.append(platform_id)
    return platform_ids


def remove_platforms_from_tags(game_tags: list[str]) -> list[str]:
    """Removes platform(s) from game tags list."""
    platforms = ['Windows', 'Mac OS']

    for platform in platforms:
        if platform in game_tags:
            game_tags.remove(platform)
    return game_tags


def get_game_details(game_obj: dict) -> list:
    """Returns list of relevant details from game json object."""
    title = get_game_title(game_obj)
    description = get_game_description(game_obj)
    tags_with_platform = get_tags(game_obj)
    platform_ids = get_platform_ids(tags_with_platform)
    tags = remove_platforms_from_tags(tags_with_platform)
    developer = get_developer(game_obj)
    publisher = get_publisher(game_obj)
    price = get_price(game_obj)
    release_date = get_release_date(game_obj)
    return [title, description, price, developer, publisher,
            release_date, None, 3, tags, platform_ids]


def get_all_games_details(games_obj: dict) -> list:
    """Returns list of games and their relevant details."""
    games_details = []
    for game in games_obj:
        games_details.append(get_game_details(game))
    return games_details


def epic_extract_process(config):
    """Extract details from all new games originating from epic games
    in the last 24 hours."""
    games = get_games_data(config)
    if len(games) > 0:
        games_details = get_all_games_details(games)
        return games_details
    return []


def handler(event: dict = None, context: dict = None) -> list:
    """
    Handler function for epic extraction.
    """
    games = epic_extract_process(environ)

    return games
