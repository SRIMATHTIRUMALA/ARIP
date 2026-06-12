import time
import re
import json


def ts_to_human(ts: float) -> str:
    return time.strftime("%d %b %Y, %H:%M", time.localtime(ts))


def safe_json_loads(raw: str) -> dict | list | None:
    try:
        return json.loads(raw)
    except Exception:
        pass
    m = re.search(r'\{.*\}', raw, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except Exception:
            pass
    m = re.search(r'\[.*\]', raw, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except Exception:
            pass
    return None


def truncate(text: str, max_chars: int = 200) -> str:
    return text[:max_chars] + "..." if len(text) > max_chars else text


def domain_from_url(url: str) -> str:
    try:
        return url.split("/")[2].replace("www.", "")
    except Exception:
        return url


def credibility_score(domain: str, word_count: int) -> int:
    trusted = ["gov", "edu", "wikipedia", "reuters", "bbc", "nature",
               "sciencedirect", "researchgate", "ncbi", "who.int",
               "worldbank", "indianexpress", "thehindu", "livemint",
               "economictimes", "scholar.google"]
    score = 50
    for t in trusted:
        if t in domain:
            score = 85
            break
    if word_count > 1000:
        score = min(score + 10, 100)
    elif word_count > 500:
        score = min(score + 5, 100)
    return score


def get_avg_credibility(sources: list) -> float:
    if not sources:
        return 0.0
    scores = [credibility_score(s.get("domain", ""), s.get("word_count", 0)) for s in sources]
    return round(sum(scores) / len(scores), 1)