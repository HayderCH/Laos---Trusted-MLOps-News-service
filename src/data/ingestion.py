"""
Data ingestion script for Trusted News Service.

Fetches sample news articles from RSS feeds and open datasets.
"""

import os
import json
import feedparser
from datasets import load_dataset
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
    "https://www.huffpost.com/section/front-page/feed",
    "https://feeds.factcheck.org/FactCheck",
    "https://www.theguardian.com/world/rss",
    "https://feeds.washingtonpost.com/rss/world",
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://www.politifact.com/rss/all/",
]
OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_rss_articles(max_articles=200):
    """Fetch articles from RSS feeds."""
    rss_articles = []
    for feed_url in RSS_FEEDS:
        print(f"Fetching from {feed_url}...")
        feed = feedparser.parse(feed_url)
        for entry in feed.entries:
            if len(rss_articles) >= max_articles:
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
            rss_articles.append(article)
        if len(rss_articles) >= max_articles:
            break
    return rss_articles[:max_articles]


def fetch_open_dataset_articles(max_articles=1000):
    """Fetch articles from open datasets (e.g., AG News)."""
    print("Fetching from AG News dataset...")
    dataset = load_dataset("ag_news", split="train")
    dataset_articles = []
    for item in dataset:
        if len(dataset_articles) >= max_articles:
            break
        title = (item["text"].split("\n")[0]
                 if "\n" in item["text"] else item["text"])
        article = {
            "title": title,
            "content": item["text"],
            "url": "",  # No URL in dataset
            "image_url": "",  # No images
            "date": "",
            "source": f"AG News - {item['label']}"
        }
        dataset_articles.append(article)
    return dataset_articles


def fetch_news_articles(max_articles=1200):
    """
    Fetch news articles from RSS and open datasets.
    """
    rss_articles = fetch_rss_articles(max_articles // 2)
    dataset_articles = fetch_open_dataset_articles(
        max_articles - len(rss_articles))
    return rss_articles + dataset_articles


def save_articles(articles_list, filename="articles.json"):
    """Save articles to JSON file."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(articles_list, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(articles_list)} articles to {filepath}")


if __name__ == "__main__":
    print("Fetching news articles from RSS and open datasets...")
    articles = fetch_news_articles()
    save_articles(articles)
    print("Data ingestion complete!")
