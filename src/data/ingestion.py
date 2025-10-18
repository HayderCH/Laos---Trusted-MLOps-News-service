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
                "source": feed.feed.get("title", "Unknown"),
            }
            rss_articles.append(article)
        if len(rss_articles) >= max_articles:
            break
    return rss_articles[:max_articles]


def fetch_open_dataset_articles(max_articles=1000, split="train"):
    """Fetch articles from open datasets (e.g., AG News)."""
    print(f"Fetching from AG News dataset ({split} split)...")
    dataset = load_dataset("ag_news", split=split)
    dataset_articles = []
    for item in dataset:
        if len(dataset_articles) >= max_articles:
            break
        title = item["text"].split("\n")[0] if "\n" in item["text"] else item["text"]
        article = {
            "title": title,
            "content": item["text"],
            "url": "",  # No URL in dataset
            "image_url": "",  # No images
            "date": "",
            "source": f"AG News - {item['label']}",
            "ground_truth": item["label"],  # Keep ground truth for evaluation
        }
        dataset_articles.append(article)
    return dataset_articles


def fetch_news_articles(max_articles=1200):
    """
    Fetch news articles from RSS and open datasets.
    """
    rss_articles = fetch_rss_articles(max_articles // 2)
    dataset_articles = fetch_open_dataset_articles(max_articles - len(rss_articles))
    return rss_articles + dataset_articles


def save_articles(articles_list, filename="articles.json"):
    """Save articles to JSON file."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(articles_list, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(articles_list)} articles to {filepath}")


def run_real_inference_test(api_url="http://localhost:8000", num_samples=100):
    """Run real inference on test dataset and collect metrics."""
    import requests
    import time
    from collections import defaultdict

    print(f"Running real inference test on {num_samples} samples...")

    # Fetch test articles with ground truth
    test_articles = fetch_open_dataset_articles(max_articles=num_samples, split="test")

    results = {
        "predictions": [],
        "metrics": {
            "total_samples": len(test_articles),
            "accuracy": 0.0,
            "avg_latency": 0.0,
            "error_rate": 0.0,
            "category_distribution": defaultdict(int),
            "version_distribution": defaultdict(int),
        },
    }

    latencies = []
    errors = 0
    correct_predictions = 0

    # Map AG News labels to our categories
    label_to_category = {0: "World", 1: "Sports", 2: "Business", 3: "Sci/Tech"}

    for article in test_articles:
        try:
            start_time = time.time()

            # Make prediction request
            response = requests.post(
                f"{api_url}/predict",
                json={
                    "title": article["title"],
                    "content": article["content"],
                    "image_url": article.get("image_url", ""),
                },
                timeout=10,
            )

            latency = time.time() - start_time
            latencies.append(latency)

            if response.status_code == 200:
                prediction = response.json()
                predicted_category = prediction["category"]
                confidence = prediction["confidence"]
                version = prediction["version"]

                # Get ground truth category
                ground_truth = label_to_category.get(article["ground_truth"], "Unknown")

                # Check accuracy
                if predicted_category == ground_truth:
                    correct_predictions += 1

                # Track distributions
                results["metrics"]["category_distribution"][predicted_category] += 1
                results["metrics"]["version_distribution"][version] += 1

                results["predictions"].append(
                    {
                        "title": (
                            article["title"][:50] + "..."
                            if len(article["title"]) > 50
                            else article["title"]
                        ),
                        "predicted": predicted_category,
                        "ground_truth": ground_truth,
                        "confidence": confidence,
                        "version": version,
                        "latency": latency,
                    }
                )
            else:
                errors += 1

        except Exception as e:
            errors += 1
            print(f"Error processing article: {e}")

    # Calculate metrics
    if len(test_articles) > 0:
        results["metrics"]["accuracy"] = correct_predictions / len(test_articles)
        results["metrics"]["error_rate"] = errors / len(test_articles)

    if latencies:
        results["metrics"]["avg_latency"] = sum(latencies) / len(latencies)

    print(
        f"Test completed: {correct_predictions}/{len(test_articles)} correct "
        f"({results['metrics']['accuracy']:.2%})"
    )
    return results


if __name__ == "__main__":
    print("Fetching news articles from RSS and open datasets...")
    articles = fetch_news_articles()
    save_articles(articles)
    print("Data ingestion complete!")
