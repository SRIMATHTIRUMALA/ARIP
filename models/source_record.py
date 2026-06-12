import time


class SourceRecord:
    def __init__(self, url: str, domain: str, content: str,
                 query: str = "", word_count: int = 0):
        self.url = url
        self.domain = domain
        self.content = content
        self.query = query
        self.word_count = word_count
        self.scraped_at = time.time()
        self.status = "success"

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "domain": self.domain,
            "content": self.content,
            "query": self.query,
            "word_count": self.word_count,
            "scraped_at": self.scraped_at,
            "status": self.status
        }