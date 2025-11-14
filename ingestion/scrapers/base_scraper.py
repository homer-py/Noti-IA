from abc import ABC, abstractmethod
from typing import List
from core.models import NewsItem

class BaseScraper(ABC):

    source_name: str = None  # Each scraper must overwrite it

    @abstractmethod
    def FetchNews(self, max_items: int = 20) -> List[NewsItem]:
        raise NotImplementedError

    @abstractmethod
    def FetchDetail(self, url: str):
        raise NotImplementedError
