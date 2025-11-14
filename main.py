import os
import json
from loguru import logger

from ingestion.manager import ScraperManager
from ingestion.scrapers.emol_scraper import EmolScraper
from core.models import NewsItem

# -----------------------------
# Configuration
# -----------------------------
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
logger.add(os.path.join(DATA_DIR, "pipeline.log"), rotation="5 MB", retention="7 days")

# -----------------------------
# Serialization functions
# -----------------------------
def serialize_news_items(news_items: list[NewsItem]):
    """Serialize NewsItem objects to dicts for JSON."""
    return [n.to_dict() for n in news_items]

def serialize_news_detail(news_detail):
    """Serialize NewsDetail including author, tags, and raw HTML."""
    return {
        "url": news_detail.url,
        "title": news_detail.title,
        "summary": news_detail.summary,
        "date": news_detail.date,
        "content": news_detail.content,
        "author": getattr(news_detail, "author", None),
        "tags": getattr(news_detail, "tags", []),
        "html_raw": getattr(news_detail, "html_raw", None)
    }

def save_json(data, filename):
    """Save data as JSON file inside DATA_DIR."""
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info(f"File saved: {filename}")

# -----------------------------
# Main pipeline
# -----------------------------
def run_pipeline(max_items_per_scraper=30):
    logger.info("Starting multi-scraper pipeline…")

    manager = ScraperManager()
    manager.RegisterScraper(EmolScraper())
    # To add a new newspaper, just register it:
    # manager.RegisterScraper(NewspaperScraper())
    # No further changes needed

    # Fetch news listings
    news_items = manager.FetchAllListings(max_items_per_scraper=max_items_per_scraper)
    logger.info(f"Total news items fetched (listing): {len(news_items)}")
    save_json(serialize_news_items(news_items), "news_listings.json")

    # Fetch detailed news content
    news_details = manager.FetchAllDetails(news_items)
    logger.info(f"Total detailed news items processed: {len(news_details)}")
    save_json([serialize_news_detail(d) for d in news_details], "news_complete.json")

    logger.info("Pipeline completed successfully.")

# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    run_pipeline()