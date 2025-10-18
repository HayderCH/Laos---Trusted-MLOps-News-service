"""
Data cleaning script for Trusted News Service.

Loads raw articles, performs basic cleaning, and stores in PostgreSQL.
"""

import os
import json
import re
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Configuration
INPUT_FILE = "data/raw/articles.json"
OUTPUT_DIR = "data/processed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "news_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "password")


def clean_text(text):
    """Basic text cleaning."""
    if not text:
        return ""
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_articles():
    """Load articles from JSON."""
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_cleaned_articles(articles_data):
    """Save cleaned articles to JSON."""
    filepath = os.path.join(OUTPUT_DIR, "cleaned_data.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(articles_data, f, indent=2, ensure_ascii=False)


def load_cleaned_data():
    """Load cleaned articles from JSON."""
    filepath = os.path.join(OUTPUT_DIR, "cleaned_data.json")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def store_in_postgres(articles_data):
    """Store articles in PostgreSQL (optional)."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
        )
        cursor = conn.cursor()

        # Create table if not exists
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id SERIAL PRIMARY KEY,
                title TEXT,
                content TEXT,
                url TEXT UNIQUE,
                image_url TEXT,
                publish_date TEXT,
                source VARCHAR(255)
            )
        """
        )

        for art in articles_data:
            cursor.execute(
                """
                INSERT INTO articles (title, content, url, image_url,
                                     publish_date, source)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (url) DO NOTHING
            """,
                (
                    art["title"],
                    art["content"],
                    art["url"],
                    art["image_url"],
                    art["date"],
                    art["source"],
                ),
            )

        conn.commit()
        cursor.close()
        conn.close()
        print("Stored in PostgreSQL.")
    except Exception as e:
        print(f"PostgreSQL not available: {e}. Skipping database storage.")


def clean_articles(input_file="data/raw/rss_articles.json", output_file=None):
    """Clean articles from the specified input file."""
    print("Loading raw articles...")
    # Override INPUT_FILE for this function call
    global INPUT_FILE
    original_input = INPUT_FILE
    INPUT_FILE = input_file

    try:
        articles = load_articles()

        print("Cleaning articles...")
        for article in articles:
            article["title"] = clean_text(article["title"])
            article["content"] = clean_text(article["content"])

        print("Saving cleaned articles...")
        save_cleaned_articles(articles)

        print("Storing in PostgreSQL...")
        store_in_postgres(articles)

        print("Data cleaning complete!")
        return True
    except Exception as e:
        print(f"Data cleaning failed: {e}")
        return False
    finally:
        # Restore original INPUT_FILE
        INPUT_FILE = original_input


if __name__ == "__main__":
    print("Loading raw articles...")
    articles = load_articles()

    print("Cleaning articles...")
    for article in articles:
        article["title"] = clean_text(article["title"])
        article["content"] = clean_text(article["content"])

    print("Saving cleaned articles...")
    save_cleaned_articles(articles)

    print("Storing in PostgreSQL...")
    store_in_postgres(articles)

    print("Data cleaning complete!")
