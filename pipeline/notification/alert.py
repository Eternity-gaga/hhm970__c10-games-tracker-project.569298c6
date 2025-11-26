'''A script that sends out SNS alerts when new games come in.'''

from os import environ as ENV

from dotenv import load_dotenv
from boto3 import client

TAG_ARNS = {'Action': 'arn:aws:sns:eu-west-2:129033205317:c10-games-action-tag',
            'Adventure': 'arn:aws:sns:eu-west-2:129033205317:c10-games-adventure-tag',
            'Indie': 'arn:aws:sns:eu-west-2:129033205317:c10-games-indie-tag',
            "Casual": 'arn:aws:sns:eu-west-2:129033205317:c10-games-casual-tag',
            "RPG": 'arn:aws:sns:eu-west-2:129033205317:c10-games-rpg-tag',
            "Simulation": 'arn:aws:sns:eu-west-2:129033205317:c10-games-simulation-tag',
            "Fantasy": 'arn:aws:sns:eu-west-2:129033205317:c10-games-fantasy-tag',
            "City Builder": 'arn:aws:sns:eu-west-2:129033205317:c10-games-city-builder-tag',
            "Puzzle": '	arn:aws:sns:eu-west-2:129033205317:c10-games-puzzle-tag',
            "Sports": 'arn:aws:sns:eu-west-2:129033205317:c10-games-sports-tag',
            "Singleplayer": 'arn:aws:sns:eu-west-2:129033205317:c10-games-singleplayer-tag',
            "Multiplayer": 'arn:aws:sns:eu-west-2:129033205317:c10-games-multiplayer-tag'}

STRING_1 = 'Hey there!\n\nJust to let you know there are new games available to play in the '
STRING_2 = ' tag.\n\nThe new games are:\n\n'
STRING_3 = '''\nWe really think you\'ll enjoy these, so give them a go!\n\n
Speak to you soon,\n\nThe GameScraper Team 🚀'''


def send_sns(topic: str, games: list, config) -> None:
    '''Sends a SNS message to subscribers of a given topic
    about newly released games.'''

    message = STRING_1+topic+STRING_2+games+STRING_3

    sns = client(
        "sns", aws_access_key_id=config["AWS_KEY"], aws_secret_access_key=config["AWS_SECRET"])
    sns.publish(
        TargetArn=TAG_ARNS[topic],
        Message=message,
        Subject=f'New games in {topic}!'
    )
    print(f'sent {topic} email')


def format_games_into_list(games: list) -> list:
    '''Takes a list of lists of list and formats this
    for easy manipulation. Returns a list of games with their
    titles, descriptions and tags.'''
    single_list = []
    for list in games:
        single_list += list
    return [[l[0], l[1], l[8]] for l in single_list]


def format_games_into_string(games: list) -> str:
    '''Takes a list of games and turns it into a string which can be used
    in our email.'''
    str_output = ''
    for game in games:
        str_output += '👾 ' + game[0] + '\n' + game[1] + '\n\n'
    return str_output


def handler(event=None, context=None):
    """Sends messages when receives data."""
    config = {
        "AWS_KEY": ENV["AWS_KEY"],
        "AWS_SECRET": ENV["AWS_SECRET"]
    }
    
    if not event:
        return {"statusCode": 400, "body": "No event data provided"}
    
    games = format_games_into_list(event)
    
    # Organize games by their tags
    tag_to_games = {}
    for game in games:
        tags = game[2].split(',')
        for tag in tags:
            tag = tag.strip()
            if tag in TAG_ARNS:
                if tag not in tag_to_games:
                    tag_to_games[tag] = []
                tag_to_games[tag].append(game)
    
    # Send SNS for each tag
    for tag, games in tag_to_games.items():
        games_str = format_games_into_string(games)
        send_sns(tag, games_str, config)
    
    return {"statusCode": 200, "body": "Messages sent successfully"}


if __name__ == '__main__':
    load_dotenv()
