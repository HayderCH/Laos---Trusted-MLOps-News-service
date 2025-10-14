"""
Data ingestion script for Trusted News Service.

Fetches sample news articles from NewsAPI and stores them locally.
"""

import os
import json
import requests
from datetime import datetime, timedelta
import time

# Configuration
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "your_api_key_here")
# Get from https://newsapi.org
BASE_URL = "https://newsapi.org/v2/everything"
OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_news_articles(query="technology OR politics OR sports",
                        days_back=7, max_articles=1000):
    """
    Fetch news articles from NewsAPI.

    Args:
        query: Search query
        days_back: Number of days back to search
        max_articles: Maximum articles to fetch

    Returns:
        List of articles
    """
    articles = []
    from_date = (datetime.now() -
                 timedelta(days=days_back)).strftime("%Y-%m-%d")

    params = {
        "q": query,
        "from": from_date,
        "sortBy": "publishedAt",
        "apiKey": NEWS_API_KEY,
        "pageSize": 100,  # Max per request
        "language": "en"
    }

    page = 1
    while len(articles) < max_articles:
        params["page"] = page
        response = requests.get(BASE_URL, params=params)

        if response.status_code != 200:
            print(f"Error: {response.status_code} - {response.text}")
            break

        data = response.json()
        if not data.get("articles"):
            break

        articles.extend(data["articles"])
        page += 1
        time.sleep(1)  # Rate limiting

    return articles[:max_articles]


def save_articles(articles, filename="articles.json"):
    """Save articles to JSON file."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(articles)} articles to {filepath}")


if __name__ == "__main__":
    print("Fetching news articles...")
    articles = fetch_news_articles()
    save_articles(articles)
    print("Data ingestion complete!")
