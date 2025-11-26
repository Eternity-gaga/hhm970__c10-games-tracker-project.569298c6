"""A script which scrapes GOG."""

from os import environ as ENV
import json
from datetime import datetime, timedelta
from time import sleep

from dotenv import load_dotenv
import requests as req
from bs4 import BeautifulSoup
from bs4.element import Tag


PLATFORM_TITLE = 'window.productcardData.cardProductSystemRequirements'


def get_platforms(game_soup: BeautifulSoup) -> list:
    '''Returns a list of platforms that the game can be run on.'''
    scripts = (game_soup.find_all(
        'script'))

    filtered_script = [
        t.text.strip() for t in scripts if PLATFORM_TITLE in str(t)][0]
    script_dict = [l.split(' = ')
                   for l in filtered_script.split(';')]
    script_dict = [l for l in script_dict if len(l) == 2]
    script_dict = {l[0].strip(): l[1] for l in script_dict}
    return list(json.loads(script_dict[PLATFORM_TITLE]).keys())


def get_soup(web_address: str) -> BeautifulSoup:
    '''Returns a soup object for a game given the web address.'''
    res = req.get(web_address, timeout=5)
    return BeautifulSoup(res.text, features="html.parser")


def get_detail_links(game_soup: BeautifulSoup) -> list:
    '''Returns a list of detail link class objects for a given
    game soup.'''
    return game_soup.find_all(
        'a', class_='details__link')


def get_game_data_json(game_soup: BeautifulSoup) -> dict:
    '''Returns a JSON object about a given game soup.'''
    return json.loads(game_soup.find(
        'script', type='application/ld+json').text)


def get_developer(links: list[BeautifulSoup]) -> str:
    '''Returns a string of the developer's name,
    given a game soup.'''
    developers = [t.text for t in links if 'games?developers=' in t['href']]
    if len(developers) > 0:
        return developers[0]
    return None


def get_publisher(links: list[BeautifulSoup]) -> str:
    '''Returns a string of the publisher's name,
    given a game soup.'''
    publishers = [t.text for t in links if 'games?publishers=' in t['href']]
    if len(publishers) > 0:
        return publishers[0]
    return None


def get_tags(game_soup: BeautifulSoup) ->list:
    """Returns a list of tags given a game soup."""
    tags_container = game_soup.find('div', class_='details__content')
    if not tags_container:
        return []
    
    tag_links = tags_container.find_all('a', href=lambda href: href and 'games?tags=' in href)
    return [tag.text.strip() for tag in tag_links]


def get_price(game_dict: dict) -> float:
    '''Returns the current price of the game as a float.'''
    try:
        return float(game_dict['offers']['price'])
    except KeyError:
        return 0


def get_rating(game_dict: dict) -> float:
    '''Returns the average rating for a game as a float,
    out of 100.'''
    if 'aggregateRating' not in game_dict.keys():
        return None
    return round(float(game_dict['aggregateRating']['ratingValue']) * 20, 2)


def get_release_date(game_dict: dict) -> datetime:
    '''Returns a datetime object of the release day.'''
    return datetime.strptime(game_dict['releaseDate'][:-6], '%Y-%m-%dT%H:%M:%S')


def get_platform_ids(platform_str: list) -> list:
    '''Returns a list of platform IDs given a
    list of playable platforms.'''
    id_list = []
    if 'windows' in platform_str:
        id_list.append(1)
    if 'osx' in platform_str:
        id_list.append(2)
    if 'linux' in platform_str:
        id_list.append(3)
    return id_list


def get_title(game_soup_small: BeautifulSoup) ->str:
    """Returns a string of the game's name."""
    """TODO: Implement this function"""
    title_element = game_soup_small.find('a', class_='product-tile product-tile--grid')
    return title_element['title']


def get_description(game_soup: BeautifulSoup) -> str:
    '''Returns a string description about the game.'''
    description_soup = game_soup.find(
        'div', class_='description')
    return description_soup.text.strip()


def get_game_details(game: BeautifulSoup) -> list:
    '''Returns a list of key data points about a given
    game soup.'''

    address = game.find(
        'a', class_='product-tile product-tile--grid')['href']
    response = req.get(address, timeout=5)
    game_data = BeautifulSoup(response.text, features="html.parser")
    game_json = get_game_data_json(game_data)
    release_date = get_release_date(game_json)

    link = get_detail_links(game_data)
    return [get_title(game), get_description(game_data), get_price(game_json),
            get_developer(link), get_publisher(link), release_date,
            get_rating(game_json), 2, get_tags(game_data),
            get_platform_ids(get_platforms(game_data))]


def get_games_from_page(soup: BeautifulSoup) -> list:
    '''Searches all games released recently, and
    returns a list of lists containing details about
    all the games released in the last 24 hours.'''
    yesterday = datetime.now() - timedelta(days=1)
    recently_released = []
    for game in soup:
        game_data = get_game_details(game)
        release_date = game_data[5]
        if release_date > yesterday:
            game_data[5] = str(game_data[5])
            recently_released.append(game_data)
            sleep(1)
        else:
            break
    return recently_released


def search_pages_last_day() ->list:
    """Searches all pages until the last game on the
    page was released more than a day ago.Returns a
    list of lists of games released less than 24 hours
    ago."""
    base_url = "https://www.gog.com/en/games?page="
    page_num = 1
    all_recent_games = []
    
    while True:
        url = f"{base_url}{page_num}"
        try:
            response = req.get(url, timeout=5)
            soup = BeautifulSoup(response.text, features="html.parser")
            games = soup.find_all('div', class_='product-tile')
            
            if not games:
                break
                
            page_games = get_games_from_page(games)
            
            if not page_games:
                break
                
            all_recent_games.extend(page_games)
            page_num += 1
            sleep(1)  # Be polite with requests
            
        except Exception as e:
            print(f"Error processing page {page_num}: {e}")
            break
            
    return all_recent_games


def handler(event: dict = None, context=None) -> list[list]:
    """Collects the required data for each game and then returns a
    list of lists of this data."""

    return search_pages_last_day()


if __name__ == "__main__":
    new_games = search_pages_last_day()
