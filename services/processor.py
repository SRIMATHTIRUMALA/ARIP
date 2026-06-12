import re
from utils.logger import get_logger
from config import Config

logger = get_logger("processor")


def clean_text(text: str) -> str:
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'\b\d{10,}\b', '', text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = Config.CHUNK_SIZE,
               overlap: int = Config.CHUNK_OVERLAP) -> list:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        if len(chunk.strip()) > 50:
            chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


def process_sources(sources: list) -> list:
    all_chunks = []
    for src in sources:
        raw = src.get("content", "")
        cleaned = clean_text(raw)
        if len(cleaned) < 100:
            continue
        chunks = chunk_text(cleaned)
        for idx, chunk in enumerate(chunks):
            all_chunks.append({
                "chunk_id": f"{src.get('domain', 'src')}_{idx}",
                "url": src.get("url", ""),
                "domain": src.get("domain", ""),
                "text": chunk,
                "query": src.get("query", "")
            })
    logger.info(f"Processed {len(all_chunks)} chunks from {len(sources)} sources")
    return all_chunks