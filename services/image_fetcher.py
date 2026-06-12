# services/image_fetcher.py
from ddgs import DDGS

def fetch_topic_images(topic: str, count: int = 6) -> list:
    images = []
    try:
        with DDGS() as ddgs:
            results = ddgs.images(topic, max_results=count)
            for r in results:
                images.append({
                    "url": r.get("image", ""),
                    "thumb": r.get("thumbnail", ""),
                    "alt": r.get("title", topic),
                    "source": r.get("url", "")
                })
    except Exception as e:
        print(f"Image fetch error: {e}")
    return images