"""This file is responsible for the generating of a pdf summary report and emailing it to users."""
import os

from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from psycopg2 import connect
from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection
import altair as alt
import pandas as pd


class StatsRetriever:
    """This class is responsible for the functionality which allows the user
    to retrieve useful stats about the games database."""

    def __init__(self, config=None, website_id: tuple=(1, 2, 3)) -> None:
        """Initialises DB connection and website IDs."""
        self.conn = self.get_db_connection(config)
        self.website_ids = website_id
        self.website_names = {1: "Steam", 2: "GOG", 3: "Epic"}

    def get_db_connection(self, config) -> connection:
        """Returns a connection to the database."""
        return connect(
            host=config["DB_HOST"],
            database=config["DB_NAME"],
            user=config["DB_USER"],
            password=config["DB_PASSWORD"],
            cursor_factory=RealDictCursor
        )

    def num_games_unique_released(self) -> int:
        """Returns the number of unique games released."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(DISTINCT title) 
                FROM games 
                WHERE website_id IN %s
            """, (self.website_ids,))
            return cur.fetchone()['count']

    def total_num_games_released(self) -> int:
        """Returns the total number of games released this week (including duplicates)."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) 
                FROM games 
                WHERE website_id IN %s
            """, (self.website_ids,))
            return cur.fetchone()['count']

    def num_games_over_week(self):
        """Returns a chart of the number of games released over the week(per day)."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT release_date, COUNT(*) as count
                FROM games
                WHERE website_id IN %s
                GROUP BY release_date
                ORDER BY release_date
            """, (self.website_ids,))
            data = pd.DataFrame(cur.fetchall())
        
        chart = alt.Chart(data).mark_bar().encode(
            x='release_date:T',
            y='count:Q'
        ).properties(
            width=400,
            height=300
        )
        return chart

    def average_price(self) -> int:
        """Returns the average price of the games from the week."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT AVG(price) 
                FROM games 
                WHERE website_id IN %s AND price > 0
            """, (self.website_ids,))
            return round(cur.fetchone()['avg'], 2)

    def num_games_per_website(self):
        """Returns a pie chart of the number of games released according to website."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT website_id, COUNT(*) as count
                FROM games
                WHERE website_id IN %s
                GROUP BY website_id
            """, (self.website_ids,))
            data = pd.DataFrame(cur.fetchall())
            data['website'] = data['website_id'].map(self.website_names)
        
        chart = alt.Chart(data).mark_arc().encode(
            theta='count:Q',
            color='website:N'
        ).properties(
            width=300,
            height=300
        )
        return chart

    def top_five_tags(self) -> list[str]:
        """Returns the top five tags of this weeks games."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT t.name, COUNT(*) as count
                FROM game_tags gt
                JOIN tags t ON gt.tag_id = t.id
                JOIN games g ON gt.game_id = g.id
                WHERE g.website_id IN %s
                GROUP BY t.name
                ORDER BY count DESC
                LIMIT 5
            """, (self.website_ids,))
            return [row['name'] for row in cur.fetchall()]

    def tag_game_ratio(self):
        """Returns the proportion of tags in the form of a pie-chart."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT t.name, COUNT(*) as count
                FROM game_tags gt
                JOIN tags t ON gt.tag_id = t.id
                JOIN games g ON gt.game_id = g.id
                WHERE g.website_id IN %s
                GROUP BY t.name
                ORDER BY count DESC
                LIMIT 10
            """, (self.website_ids,))
            data = pd.DataFrame(cur.fetchall())
        
        chart = alt.Chart(data).mark_arc().encode(
            theta='count:Q',
            color='name:N'
        ).properties(
            width=300,
            height=300
        )
        return chart

    def top_platform(self) -> str:
        """Returns the top platform name."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT p.name, COUNT(*) as count
                FROM game_platforms gp
                JOIN platforms p ON gp.platform_id = p.id
                JOIN games g ON gp.game_id = g.id
                WHERE g.website_id IN %s
                GROUP BY p.name
                ORDER BY count DESC
                LIMIT 1
            """, (self.website_ids,))
            result = cur.fetchone()
            return result['name'] if result else "Unknown"

    def average_rating(self) -> float:
        """Returns the average rating of this weeks games."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT AVG(rating) 
                FROM games 
                WHERE website_id IN %s AND rating > 0
            """, (self.website_ids,))
            return round(cur.fetchone()['avg'], 2)

    def top_three_publishers(self) -> list[str]:
        """Returns the top three game publishers of this week."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT publisher, COUNT(*) as count
                FROM games
                WHERE website_id IN %s AND publisher IS NOT NULL
                GROUP BY publisher
                ORDER BY count DESC
                LIMIT 3
            """, (self.website_ids,))
            return [row['publisher'] for row in cur.fetchall()]

    def top_three_developers(self) -> list[str]:
        """Returns the top three game developers of this week."""
        with self.conn.cursor() as cur:
            cur.execute("""
                SELECT developer, COUNT(*) as count
                FROM games
                WHERE website_id IN %s AND developer IS NOT NULL
                GROUP BY developer
                ORDER BY count DESC
                LIMIT 3
            """, (self.website_ids,))
            return [row['developer'] for row in cur.fetchall()]

    def get_website_names(self) -> list[str]:
        """Returns a list of source website used."""
        return [self.website_names[wid] for wid in self.website_ids]


def generate_pdf(config):
    """Creates a summary report of all and individual gaming websites."""
    sum = StatsRetriever(config)
    steam = StatsRetriever(config, (1,))
    gog = StatsRetriever(config, (2,))
    epic = StatsRetriever(config, (3,))

    sum.tag_game_ratio()
    sum.num_games_per_website()
    sum.num_games_over_week()

    pdfmetrics.registerFont(TTFont('jersey_15', 'Jersey15-Regular.ttf'))
    c = canvas.Canvas('Weekly_Report.pdf', pagesize=letter)
    c.setFont('jersey_15', 30)
    c.setFillColorRGB(0.6, 0.09, 10.8)
    c.drawString(100, 750, 'GameScraper Weekly Report')
    c.drawImage('game_scraper_logo.png',
                x=430, y=735, width=50, height=50)

    c.setFont('jersey_15', 20)
    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 680, 'Number of Games released:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(50, 660, f'{sum.total_num_games_released()}')

    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 640, 'Number of Unique Games released:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(50, 620, f'{sum.num_games_unique_released()}')

    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 600, 'Average Price:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(50, 580, f'£ {sum.average_price()}')

    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 560, 'Top 5 Tags:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    x = 540
    for tag in sum.top_five_tags():
        c.drawString(50, x, f'- {tag}')
        x -= 20

    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 420, 'Top Platform:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(50, 400, f'{sum.top_platform()}')

    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 380, 'Average Rating:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(50, 360, f'{sum.average_rating()}%')

    c.setFillColorRGB(0.6, 0.50, 30.0)

    c.drawImage(f'diagrams/tags_pie_chart_sum.png',
                x=20, y=155, width=280, height=180)
    c.drawString(270, 200, 'Top 3 Developers:')
    x = 180
    c.setFillColorRGB(0.6, 0.70, 35.0)
    for developer in sum.top_three_developers():
        c.drawString(270, x, f'- {developer}')
        x -= 20
    x = 100
    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(50, 120, 'Top 3 Publishers:')
    c.setFillColorRGB(0.6, 0.70, 35.0)
    for publisher in sum.top_three_publishers():
        c.drawString(50, x, f'- {publisher}')
        x -= 20
    c.setFillColorRGB(0.6, 0.50, 30.0)
    c.drawString(270, 100, 'Sources:')
    x = 80
    c.setFillColorRGB(0.6, 0.70, 35.0)
    for source in sum.get_website_names():
        c.drawString(270, x, f'- {source}')
        x -= 20

    c.drawImage(f'diagrams/chart_sum.png', x=350, y=450)
    c.drawImage(f'diagrams/pie_chart_sum.png',
                x=320, y=230, width=280, height=180)
    c.setFillColorRGB(0.6, 0.70, 35.0)
    c.drawString(300, 20, f'{c.getPageNumber()}')
    c.showPage()
    # Individual reports
    # Steam
    individual_summary(c, steam, 1, "Steam")
    c.showPage()
    # GOG
    individual_summary(c, gog, 2, "GOG")
    c.showPage()
    # EPIC
    individual_summary(c, epic, 3, "Epic")
    c.save()


def individual_summary(canvas_obj, website_stats_retriever: StatsRetriever, website_id: int, name: str):
    """Creates individual report text for a website source."""
    website_stats_retriever.tag_game_ratio()
    website_stats_retriever.num_games_over_week()
    canvas_obj.setFont('jersey_15', 30)
    canvas_obj.setFillColorRGB(0.6, 0.09, 10.8)
    canvas_obj.drawString(100, 750, f'GameScraper Weekly Report - {name}')
    canvas_obj.drawImage('game_scraper_logo.png',
                         x=520, y=735, width=50, height=50)

    canvas_obj.setFont('jersey_15', 20)
    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 680, 'Number of Games released:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    canvas_obj.drawString(
        50, 660, f'{website_stats_retriever.total_num_games_released()}')

    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 640, 'Average Price:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    canvas_obj.drawString(
        50, 620, f'£ {website_stats_retriever.average_price()}')

    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 580, 'Top 5 Tags:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    x = 560
    for tag in website_stats_retriever.top_five_tags():
        canvas_obj.drawString(50, x, f'- {tag}')
        x -= 20

    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 440, 'Top Platform:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    canvas_obj.drawString(50, 420, f'{website_stats_retriever.top_platform()}')

    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 380, 'Average Rating:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    canvas_obj.drawString(
        50, 360, f'{website_stats_retriever.average_rating()}')

    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)

    canvas_obj.drawImage(f'diagrams/tags_pie_chart_{website_id}.png',
                         x=300, y=240, width=280, height=180)
    x = 300
    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 320, 'Top 3 Publishers:')
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    for publisher in website_stats_retriever.top_three_publishers():
        canvas_obj.drawString(50, x, f'- {publisher}')
        x -= 20
    canvas_obj.drawImage(f'diagrams/chart_{website_id}.png', x=350, y=450)
    x = 160
    canvas_obj.setFillColorRGB(0.6, 0.50, 30.0)
    canvas_obj.drawString(50, 200, 'Top 3 Developers:')
    x = 180
    canvas_obj.setFillColorRGB(0.6, 0.70, 35.0)
    for developer in website_stats_retriever.top_three_developers():
        canvas_obj.drawString(50, x, f'- {developer}')
        x -= 20
    canvas_obj.setFillColorRGB(0.6, 0.70, 30.0)
    canvas_obj.drawString(300, 20, f'{canvas_obj.getPageNumber()}')


if __name__ == "__main__":
    load_dotenv()
    generate_pdf(os.environ)
