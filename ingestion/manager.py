from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging

from core.models import NewsItem
from ingestion.scrapers.base_scraper import BaseScraper

logger = logging.getLogger(__name__)

class ScraperManager:
    """
    Central manager for registering scrapers and executing their pipelines.
    Enables parallelization of FetchDetail operations for faster scraping.
    """

    def __init__(self):
        self._scrapers: List[BaseScraper] = []
        self._source_map: Dict[str, BaseScraper] = {}

    def RegisterScraper(self, scraper: BaseScraper):
        """Register a new scraper instance"""
        if not isinstance(scraper, BaseScraper):
            raise TypeError("Scraper must implement BaseScraper")

        if not scraper.source_name:
            raise ValueError(f"Scraper {scraper.__class__.__name__} must define source_name")

        self._scrapers.append(scraper)
        self._source_map[scraper.source_name.lower()] = scraper
        logger.info(f"Registered scraper: {scraper.source_name}")

    def FetchAllListings(self, max_items_per_scraper: int = 20) -> List[NewsItem]:
        """Fetch news listings from all registered scrapers"""
        all_items: List[NewsItem] = []
        for scraper in self._scrapers:
            try:
                items = scraper.FetchNews(max_items=max_items_per_scraper)
                all_items.extend(items)
                logger.info(f"{scraper.source_name}: {len(items)} news items fetched")
            except Exception as e:
                logger.error(f"Error in {scraper.source_name}.FetchNews: {e}")
        return all_items

    def FetchAllDetails(self, items: List[NewsItem], max_workers: int = 8) -> List:
        """Fetch detailed content for news items with parallel execution"""
        details = []
        errors = []

        # Group news items by source
        source_items_map: Dict[str, List[NewsItem]] = {}
        for item in items:
            source = (item.source or "").lower()
            source_items_map.setdefault(source, []).append(item)

        for source, news_list in source_items_map.items():
            scraper = self._source_map.get(source)
            if not scraper:
                logger.warning(f"No scraper registered for source '{source}'")
                continue

            # Parallelize detail fetching
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_item = {
                    executor.submit(scraper.FetchDetail, news.complete_url, news.publication_date or news.link ): news
                    for news in news_list
                }
                
                for future in as_completed(future_to_item):
                    item = future_to_item[future]
                    try:
                        detail = future.result()
                        if detail:
                            details.append(detail)
                    except Exception as e:
                        logger.error(f"Error FetchDetail[{source}] {item.link}: {e}")
                        errors.append(item.link)

        if errors:
            logger.warning(f"Failed to fetch {len(errors)} details. Check console for errors.")

        return details