import requests
from typing import List, Optional
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from dataclasses import dataclass
import logging

from core.models import NewsItem
from ingestion.scrapers.base_scraper import BaseScraper
from datetime import datetime

API_URL = "https://www.emol.com/noticias/JsonNoticias.aspx"
BASE_URL = "https://www.emol.com"

logger = logging.getLogger(__name__)
SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
    "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "octubre": 10, "noviembre": 11,
    "diciembre": 12
}

def parse_spanish_date(fecha_str: str) -> Optional[datetime]:
    """
    Convert Spanish date string like:
    'jueves, 13 de noviembre del 2025 15:12'
    to a datetime object.
    """
    try:
        parts = fecha_str.lower().replace(",", "").split()
        day = int(parts[1])
        month = SPANISH_MONTHS[parts[3]]
        year = int(parts[5])
        hour, minute = map(int, parts[6].split(":"))
        return datetime(year, month, day, hour, minute)
    except Exception:
        return None


@dataclass
class NewsDetail:
    """Represents detailed news article with full content and metadata"""
    url: str
    title: str = ""
    summary: str = ""
    date: str = ""
    content: str = ""
    author: Optional[str] = None
    tags: Optional[List[str]] = None
    html_raw: Optional[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []

class EmolScraper(BaseScraper):
    """Scraper for EMOL news website using their JSON API and HTML parsing"""

    source_name = "emol"

    def __init__(self, section_id: int = 353, user_agent: Optional[str] = None):
        self.section_id = section_id
        self.session = requests.Session()
        ua = user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        self.session.headers.update({"User-Agent": ua})

    def _normalize_url(self, url: str) -> str:
        """Convert relative URLs to absolute URLs"""
        if not url:
            return url
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return urljoin(BASE_URL, url)
        return url

    def FetchNews(self, max_items: int = 20) -> List[NewsItem]:
        """Fetch news list from EMOL JSON API"""
        params = {"idnot": self.section_id, "cant": max_items}
        resp = self.session.get(API_URL, params=params, timeout=20)
        resp.raise_for_status()

        data = resp.json().get("data", [])
        news_items = []

        for item in data:
            news_data = item.get("noticia", {})
            link = self._normalize_url(news_data.get("link"))
            date_text = f"{item.get('fecha','')} {news_data.get('hora','')}".strip()
            date_obj = parse_spanish_date(date_text)
            news_items.append(NewsItem(
                source=self.source_name,
                title=news_data.get("titulo", "").strip(),
                link=link,
                content=None,
                publication_date= date_obj.isoformat() if date_obj else None,
                category="elections",
                complete_url=link,
                summary=news_data.get("bajada", "").strip()
            ))

        return news_items

    def FetchDetail(self, url: str, fallback_date: Optional[str] = None) -> Optional[NewsDetail]:
        """Fetch detailed article content from HTML page"""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # Extract title
            title_node = soup.select_one("h1.titulo, h1")
            title = title_node.get_text(strip=True) if title_node else ""

            # Extract summary
            summary_node = soup.select_one("#cuDetalle_bajada, h2")
            summary = summary_node.get_text(" ", strip=True) if summary_node else ""

            # Extract date
            date_node = soup.select_one("time, .fecha, #cuDetalle_cuTitulo_cuFecha_tiempo")
            date = date_node.get_text(" ", strip=True) if date_node else ""
            date_text = date_node.get_text(" ", strip=True) if date_node else ""
            date_obj = parse_spanish_date(date_text)
            date_str = date_obj.isoformat() if date_obj else (fallback_date or date_text)
            # Extract author
            author_node = soup.select_one(".autor, .byline")
            author = author_node.get_text(strip=True) if author_node else None

            # Extract tags
            tags_nodes = soup.select(".tags a")
            tags = [t.get_text(strip=True) for t in tags_nodes] if tags_nodes else []

            # Extract content and HTML
            content_div = soup.select_one(
                "#cuDetalle_cuTexto_textoNoticia, "
                "#cuDetalle_cbuTexto_textoNoticiaLimpio, "
                "#cuDetalle_cuerpo_noticia"
            )

            content = ""
            html_raw = None
            
            if content_div:
                html_raw = str(content_div)
                # Remove unwanted elements
                for element in content_div.select("script,style,iframe,.relacionadas, .twitter-tweet"):
                    element.decompose()

                paragraphs = []
                for p in content_div.find_all(["p", "div"]):
                    text = p.get_text(" ", strip=True)
                    if len(text) >= 25:
                        paragraphs.append(text)
                content = "\n".join(paragraphs)

            return NewsDetail(
                url=url,
                title=title,
                summary=summary,
                date=date_str,
                content=content,
                author=author,
                tags=tags,
                html_raw=html_raw
            )

        except Exception as e:
            logger.error(f"[EmolScraper] Error processing {url} → {e}")
            return None