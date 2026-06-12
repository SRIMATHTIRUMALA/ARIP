import requests
import time
from urllib.parse import quote_plus
import trafilatura
from bs4 import BeautifulSoup
from utils.logger import get_logger
from utils.helpers import domain_from_url
from config import Config

logger = get_logger("scraper")


def get_search_urls(query: str, num: int = 5) -> list:
    urls = []
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=num * 2)
            for r in results:
                href = r.get("href", "")
                if href.startswith("http"):
                    urls.append(href)
                if len(urls) >= num:
                    break
    except Exception as e:
        logger.warning(f"DDG search error: {e}")
    return urls

def scrape_url(url: str) -> dict:
    result = {"url": url, "domain": domain_from_url(url), "content": "", "status": "failed", "word_count": 0}
    # Try trafilatura first
    try:
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            text = trafilatura.extract(downloaded, include_tables=True, include_links=False)
            if text and len(text) > 200:
                result["content"] = text[:4000]
                result["status"] = "success"
                result["word_count"] = len(text.split())
                return result
    except Exception as e:
        logger.debug(f"Trafilatura failed {url}: {e}")

    # Fallback: BeautifulSoup
    try:
        resp = requests.get(url, headers=Config.HEADERS, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        if len(text) > 200:
            result["content"] = text[:4000]
            result["status"] = "success"
            result["word_count"] = len(text.split())
    except Exception as e:
        logger.warning(f"BS4 scrape failed {url}: {e}")
    return result


def scrape_research(topic: str, subtasks: list) -> list:
    all_sources = []
    seen_urls = set()
    queries = [topic] + subtasks[:3]

    for query in queries:
        urls = get_search_urls(query, num=4)
        for url in urls:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            logger.info(f"Scraping: {url}")
            result = scrape_url(url)
            if result["status"] == "success":
                result["query"] = query
                all_sources.append(result)
            time.sleep(0.4)
        if len(all_sources) >= Config.MAX_SOURCES:
            break

    logger.info(f"Collected {len(all_sources)} sources")
    return all_sources