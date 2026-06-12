# ================================================================
# services/citation_generator.py
# Place this file in your services/ folder
# ================================================================

from datetime import datetime
import re


def clean_title(title: str) -> str:
    if not title or title == "Unknown":
        return "Untitled Source"
    return title.strip()


def get_year(date_str: str) -> str:
    if not date_str:
        return str(datetime.now().year)
    match = re.search(r"(\d{4})", str(date_str))
    return match.group(1) if match else str(datetime.now().year)


def domain_to_author(domain: str) -> str:
    if not domain:
        return "Unknown Author"
    domain = domain.replace("www.", "").replace(".com", "").replace(".org", "") \
                   .replace(".net", "").replace(".gov", "").replace(".edu", "") \
                   .replace(".io", "").replace(".co", "")
    return domain.replace("-", " ").replace("_", " ").title()


def format_apa(source: dict) -> str:
    author = domain_to_author(source.get("domain", ""))
    year   = get_year(source.get("date", ""))
    title  = clean_title(source.get("title", source.get("query", "Research Article")))
    url    = source.get("url", "#")
    domain = source.get("domain", "")
    return f"{author}. ({year}). {title}. {domain}. Retrieved from {url}"


def format_ieee(index: int, source: dict) -> str:
    author = domain_to_author(source.get("domain", ""))
    title  = clean_title(source.get("title", source.get("query", "Research Article")))
    domain = source.get("domain", "")
    year   = get_year(source.get("date", ""))
    url    = source.get("url", "#")
    return f'[{index}] {author}, "{title}," {domain}, {year}. [Online]. Available: {url}'


def format_mla(source: dict) -> str:
    author = domain_to_author(source.get("domain", ""))
    title  = clean_title(source.get("title", source.get("query", "Research Article")))
    domain = source.get("domain", "")
    year   = get_year(source.get("date", ""))
    url    = source.get("url", "#")
    return f'"{title}." {author}, {domain}, {year}, {url}.'


def format_harvard(source: dict) -> str:
    author = domain_to_author(source.get("domain", ""))
    year   = get_year(source.get("date", ""))
    title  = clean_title(source.get("title", source.get("query", "Research Article")))
    url    = source.get("url", "#")
    return f"{author} ({year}). {title}. [online] Available at: {url}"


def generate_citations(sources: list, style: str = "apa") -> list:
    """
    Generate citations for all sources in the given style.
    style options: apa | ieee | mla | harvard
    """
    results = []
    for i, source in enumerate(sources, 1):
        if style == "apa":
            results.append(format_apa(source))
        elif style == "ieee":
            results.append(format_ieee(i, source))
        elif style == "mla":
            results.append(format_mla(source))
        elif style == "harvard":
            results.append(format_harvard(source))
    return results