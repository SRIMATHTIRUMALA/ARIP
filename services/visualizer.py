from utils.logger import get_logger
from utils.helpers import credibility_score

logger = get_logger("visualizer")


def build_charts_data(topic: str, insights: dict, sources: list) -> dict:
    charts = {}

    # 1. Source credibility bar chart
    labels, scores = [], []
    for src in sources[:7]:
        dom = src.get("domain", "unknown").replace("www.", "")[:20]
        labels.append(dom)
        scores.append(credibility_score(src.get("domain", ""), src.get("word_count", 0)))
    charts["source_credibility"] = {
        "type": "bar",
        "labels": labels,
        "data": scores,
        "label": "Credibility Score (%)",
        "color": "#4f98a3"
    }

    # 2. Research breakdown doughnut
    kf = len(insights.get("key_findings", []))
    st = len(insights.get("statistics", []))
    ch = len(insights.get("challenges", []))
    op = len(insights.get("opportunities", []))
    charts["research_breakdown"] = {
        "type": "doughnut",
        "labels": ["Key Findings", "Statistics", "Challenges", "Opportunities"],
        "data": [max(kf, 1), max(st, 1), max(ch, 1), max(op, 1)],
        "colors": ["#4f98a3", "#6daa45", "#d163a7", "#e8af34"]
    }

    # 3. Source content depth horizontal bar
    depth_labels = [s.get("domain", "?").replace("www.", "")[:18] for s in sources[:6]]
    depth_data = [s.get("word_count", 0) for s in sources[:6]]
    charts["source_depth"] = {
        "type": "horizontalBar",
        "labels": depth_labels,
        "data": depth_data,
        "label": "Words Collected",
        "color": "#6daa45"
    }

    # 4. Subtask completion timeline (always 5 steps)
    charts["pipeline_stages"] = {
        "type": "bar",
        "labels": ["Planning", "Scraping", "Processing", "RAG+AI", "Validation"],
        "data": [100, 100, 100, 100, 100],
        "label": "Completion %",
        "color": "#5591c7"
    }

    logger.info(f"Built {len(charts)} chart datasets")
    return charts