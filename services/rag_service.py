import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from utils.logger import get_logger
from config import Config

logger = get_logger("rag_service")

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info("Loading sentence-transformers model (all-MiniLM-L6-v2)...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def build_index(chunks: list):
    model = get_model()
    texts = [c["text"] for c in chunks]
    logger.info(f"Encoding {len(texts)} chunks into vectors...")
    embeddings = model.encode(texts, show_progress_bar=False, batch_size=32)
    embeddings = np.array(embeddings, dtype="float32")
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)
    logger.info(f"FAISS index built: {index.ntotal} vectors, dim={dim}")
    return index, embeddings


def retrieve(query: str, chunks: list, index, top_k: int = Config.TOP_K_RESULTS) -> list:
    model = get_model()
    q_emb = model.encode([query], show_progress_bar=False).astype("float32")
    k = min(top_k, len(chunks))
    distances, indices = index.search(q_emb, k)
    results = []
    for i, dist in zip(indices[0], distances[0]):
        if 0 <= i < len(chunks):
            chunk = dict(chunks[i])
            chunk["relevance_score"] = float(dist)
            results.append(chunk)
    return results


def build_context(topic: str, chunks: list, index) -> tuple:
    if not chunks:
        return f"Research topic: {topic}", []
    relevant = retrieve(topic, chunks, index, top_k=Config.TOP_K_RESULTS)
    context = "\n\n---\n\n".join([r["text"] for r in relevant])
    return context, relevant