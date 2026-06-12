from utils.logger import get_logger
from utils.helpers import credibility_score

logger = get_logger("validator")


def extract_statements(chunks: list) -> list:
    """Extract short representative statements from chunks for contradiction analysis."""
    statements = []
    for chunk in chunks[:10]:
        text = chunk.get("text", "")
        sentences = [s.strip() for s in text.split(".") if len(s.strip()) > 40]
        if sentences:
            statements.append(sentences[0])
    return statements[:8]


def score_all_sources(sources: list) -> list:
    """Add credibility score to each scraped source dict."""
    scored = []
    for s in sources:
        s = dict(s)
        s["credibility"] = credibility_score(
            s.get("domain", ""),
            s.get("word_count", 0)
        )
        scored.append(s)
    return scored


def validate_findings(insights: dict, sources: list) -> dict:
    """Basic validation — check findings are backed by enough sources."""
    source_count = len(sources)
    findings = insights.get("key_findings", [])
    if source_count >= 5:
        reliability = "high"
    elif source_count >= 3:
        reliability = "medium"
    else:
        reliability = "low"
    return {
        "source_count": source_count,
        "finding_count": len(findings),
        "reliability": reliability,
        "validated": source_count >= 2
    }