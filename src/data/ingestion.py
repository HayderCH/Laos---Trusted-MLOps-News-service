"""
Data ingestion script for Trusted News Service.

Fetches sample news articles from RSS feeds and stores them locally.
"""

import os
import json
import feedparser
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env

# Configuration
RSS_FEEDS = [
    "http://feeds.bbci.co.uk/news/rss.xml",
    "https://feeds.reuters.com/Reuters/worldNews",
    "https://feeds.apnews.com/rss/apf-topnews",
    "http://rss.cnn.com/rss/edition.rss",
    "http://feeds.foxnews.com/foxnews/latest",
    "https://feeds.npr.org/1001/rss.xml",
    # Add more if needed
]
OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_news_articles(max_articles=1000):
    """
    Fetch news articles from RSS feeds.

    Args:
        max_articles: Maximum articles to fetch

    Returns:
        List of articles
    """
    articles_list = []
    for feed_url in RSS_FEEDS:
        print(f"Fetching from {feed_url}...")
        feed = feedparser.parse(feed_url)
        for entry in feed.entries:
            if len(articles_list) >= max_articles:
                break
            media = getattr(entry, "media_content", [{}])
            image_url = media[0].get("url", "") if media else ""
            article = {
                "title": entry.get("title", ""),
                "content": entry.get("summary", ""),
                "url": entry.get("link", ""),
                "image_url": image_url,
                "date": entry.get("published", ""),
                "source": feed.feed.get("title", "Unknown")
            }
            articles_list.append(article)
        if len(articles_list) >= max_articles:
            break
    return articles_list[:max_articles]


def save_articles(articles_list, filename="articles.json"):
    """Save articles to JSON file."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(articles_list, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(articles_list)} articles to {filepath}")


if __name__ == "__main__":
    print("Fetching news articles from RSS feeds...")
    articles = fetch_news_articles()
    save_articles(articles)
    print("Data ingestion complete!")
