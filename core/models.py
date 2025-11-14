from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List

@dataclass
class NewsItem:
    source: str
    title: str
    link: str
    content: Optional[str] = None
    publication_date: Optional[str] = None
    category: Optional[str] = None
    complete_url: Optional[str] = None
    summary: Optional[str] = None
    scraping_date: Optional[datetime] = None
    main_image: Optional[str] = None
    author: Optional[str] = None
    tags: Optional[List[str]] = None
    html_raw: Optional[str] = None  

    def __post_init__(self):
        if self.scraping_date is None:
            self.scraping_date = datetime.now()
        if self.complete_url is None:
            self.complete_url = self.link
        if self.tags is None:
            self.tags = []

    def to_dict(self):
        return {
            "source": self.source,
            "title": self.title,
            "link": self.link,
            "content": self.content,
            "publication_date": self.publication_date,
            "category": self.category,
            "complete_url": self.complete_url,
            "summary": self.summary,
            "scraping_date": self.scraping_date.isoformat() if self.scraping_date else None,
            "main_image": self.main_image,
            "author": self.author,
            "tags": self.tags,
            "html_raw": self.html_raw,
        }