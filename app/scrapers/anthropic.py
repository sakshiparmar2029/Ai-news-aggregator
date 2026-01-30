from datetime import datetime, timedelta, timezone
from typing import List, Optional
import feedparser
from docling.document_converter import DocumentConverter
from pydantic import BaseModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnthropicArticle(BaseModel):
    title: str
    description: str
    url: str
    guid: str
    published_at: datetime
    category: Optional[str] = None


class AnthropicScraper:
    def __init__(self):
        self.rss_urls = [
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
            "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
        ]
        self.converter = DocumentConverter()

    def get_articles(self, hours: int = 168) -> List[AnthropicArticle]:
        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(hours=hours)
        articles: List[AnthropicArticle] = []
        seen_guids = set()

        for rss_url in self.rss_urls:
            logger.info(f"Fetching RSS: {rss_url}")
            feed = feedparser.parse(rss_url)

            for entry in feed.entries:
                published_parsed = (
                    getattr(entry, "published_parsed", None)
                    or getattr(entry, "updated_parsed", None)
                )

                if not published_parsed:
                    continue

                published_time = datetime(
                    *published_parsed[:6], tzinfo=timezone.utc
                )

                if published_time < cutoff_time:
                    continue

                guid = entry.get("id") or entry.get("guid") or entry.get("link")
                if not guid or guid in seen_guids:
                    continue

                seen_guids.add(guid)

                articles.append(
                    AnthropicArticle(
                        title=entry.get("title", ""),
                        description=entry.get("summary", ""),
                        url=entry.get("link", ""),
                        guid=guid,
                        published_at=published_time,
                        category=entry.get("tags", [{}])[0].get("term")
                        if entry.get("tags")
                        else None,
                    )
                )

        logger.info(f"Total articles collected: {len(articles)}")
        return articles

    def url_to_markdown(self, url: str) -> Optional[str]:
        try:
            result = self.converter.convert(url)
            return result.document.export_to_markdown()
        except Exception as e:
            logger.error(f"Markdown conversion failed for {url}: {e}")
            return None



if __name__ == "__main__":
    scraper = AnthropicScraper()
    articles = scraper.get_articles(hours=168)

    if not articles:
        print("No articles found")
        exit()

    first_article = articles[0]
    print("\nFirst article:")
    print("Title:", first_article.title)
    print("URL:", first_article.url)

    markdown = scraper.url_to_markdown(first_article.url)

    if markdown:
        print("\n--- MARKDOWN PREVIEW (first 800 chars) ---\n")
        print(markdown[:1000])
    else:
        print(" Markdown generation failed")