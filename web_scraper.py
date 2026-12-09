
import os
import json
import time

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

from bs4 import BeautifulSoup


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "eco_articles.json"

BASE_URL = "https://en.wikipedia.org"

BOT_NAME = "EcoQuestStudentBot"

ARTICLES = [

    {
        "url": BASE_URL + "/wiki/Recycling",
        "category": "General Recycling",
        "icon": "recycle"
    },

    {
        "url": BASE_URL + "/wiki/Plastic_recycling",
        "category": "Plastic",
        "icon": "bottle-water"
    },

    {
        "url": BASE_URL + "/wiki/Glass_recycling",
        "category": "Glass",
        "icon": "wine-bottle"
    },

    {
        "url": BASE_URL + "/wiki/Aluminium_recycling",
        "category": "Metal",
        "icon": "cubes"
    },

    {
        "url": BASE_URL + "/wiki/Circular_economy",
        "category": "Sustainability",
        "icon": "arrows-rotate"
    },

    {
        "url": BASE_URL + "/wiki/Deposit-refund_system",
        "category": "Deposit Return Systems",
        "icon": "coins"
    }

]


# ==========================================
# HTML PARSING
# ==========================================

def parse_article(html, article):

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    # Extract the main article title

    title_element = soup.select_one(
        "h1#firstHeading"
    )

    if title_element is None:

        title_element = soup.select_one("h1")

    if title_element is None:

        raise ValueError("Article title not found.")

    title = title_element.get_text(
        strip=True
    )


    # Find the main article content

    content = soup.select_one(
        "#mw-content-text .mw-parser-output"
    )

    if content is None:

        content = soup.select_one(
            "#mw-content-text"
        )

    if content is None:

        raise ValueError("Article content not found.")


    # Extract article sections

    sections = []

    excluded_sections = {

        "references",

        "external links",

        "see also",

        "further reading",

        "notes",

        "bibliography"
    }


    for heading in content.select("h2"):

        label = heading.get_text(
            " ",
            strip=True
        )

        label = label.replace("[edit]", "").strip()

        if label.lower() in excluded_sections:

            continue

        section_id = heading.get("id")

        if not section_id:

            element = heading.select_one("[id]")

            if element:

                section_id = element.get("id")

        if not section_id:

            continue

        section_url = urljoin(
            article["url"],
            "#" + section_id
        )

        sections.append({

            "title": label,

            "url": section_url

        })

        if len(sections) >= 5:

            break


    return {

        "title": title,

        "category": article["category"],

        "icon": article["icon"],

        "url": article["url"],

        "sections": sections,

        "source": "Wikipedia contributors"

    }


# ==========================================
# DOWNLOAD AND SCRAPE ARTICLE
# ==========================================

def scrape_article(article, http_session):

    response = http_session.get(

        article["url"],

        timeout=20

    )

    response.raise_for_status()

    if urlsplit(response.url).hostname != "en.wikipedia.org":

        raise ValueError("Unexpected article destination.")

    if "text/html" not in response.headers.get(
        "Content-Type", ""
    ).lower():

        raise ValueError("Expected an HTML document.")

    return parse_article(
        response.text,
        article
    )


# ==========================================
# LOAD SAVED ARTICLES
# ==========================================

def get_saved_articles():

    if not DATA_FILE.exists():

        return {

            "articles": [],

            "updated_at": None

        }

    try:

        with DATA_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except (OSError, ValueError):

        return {

            "articles": [],

            "updated_at": None

        }


# ==========================================
# SAVE RESULTS
# ==========================================

def save_articles(articles):

    data = {

        "updated_at": datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M UTC"),

        "articles": articles
    }

    temporary_file = DATA_FILE.with_suffix(".tmp")

    with temporary_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(

            data,

            file,

            ensure_ascii=False,

            indent=4

        )

    temporary_file.replace(DATA_FILE)


# ==========================================
# SCRAPING WORKFLOW
# ==========================================

def update_articles():

    contact = os.getenv(
        "ECOQUEST_SCRAPER_CONTACT", ""
    ).strip()

    if not contact:

        print("Please configure scraper contact information.")

        return False

    articles = []

    with requests.Session() as http_session:

        http_session.headers.update({

            "User-Agent":

                f"{BOT_NAME}/1.0 ({contact})",

            "Accept": "text/html"

        })


        # Check robots.txt before scraping

        robots_response = http_session.get(

            BASE_URL + "/robots.txt",

            timeout=15

        )

        robots_response.raise_for_status()

        robots = RobotFileParser()

        robots.parse(
            robots_response.text.splitlines()
        )


        for article in ARTICLES:

            if not robots.can_fetch(
                BOT_NAME,
                article["url"]
            ):

                print(
                    "SKIPPED - robots.txt:",
                    article["url"]
                )

                continue

            print(
                "Downloading:",
                article["category"]
            )

            try:

                result = scrape_article(
                    article,
                    http_session
                )

                articles.append(result)

                print(
                    "SUCCESS:",
                    result["title"]
                )

                print(
                    "Sections found:",
                    len(result["sections"])
                )

            except requests.HTTPError as error:

                print("ERROR:", error)

                if error.response is not None:

                    if error.response.status_code in (
                        403, 429, 503
                    ):

                        print("Access restricted. Stopping.")

                        break

            except (requests.RequestException, ValueError) as error:

                print("ERROR:", error)

            finally:

                # Avoid sending requests too quickly

                time.sleep(
                    max(
                        2,
                        robots.crawl_delay(BOT_NAME) or 0
                    )
                )


    # Preserve the old cache if the update is incomplete

    if len(articles) != len(ARTICLES):

        print()
        print("Incomplete update. Existing data preserved.")

        return False

    save_articles(articles)

    print()
    print("=" * 50)
    print("WEB SCRAPING COMPLETED")
    print("=" * 50)

    print("Articles collected:", len(articles))

    print("Data saved:", DATA_FILE.name)

    return True


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    try:

        success = update_articles()

    except requests.RequestException as error:

        print("Connection error:", error)

        success = False

    raise SystemExit(0 if success else 1)
