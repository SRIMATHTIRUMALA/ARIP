import time
from utils.logger import get_logger
from utils.helpers import ts_to_human, get_avg_credibility

logger = get_logger("report_generator")


def generate_report(task) -> dict:
    logger.info(f"Generating structured report for task {task.id}")
    ins = task.insights

    # Try importing helper — graceful fallback
    try:
        from utils.helpers import get_avg_credibility as _gac
        avg_cred = _gac(task.sources)
    except Exception:
        avg_cred = 0

    report = {
        "title": f"Research Report: {task.topic}",
        "task_id": task.id,
        "generated_at": ts_to_human(time.time()),
        "topic": task.topic,
        "summary": ins.get("summary", ""),
        "subtasks_completed": task.subtasks,
        "key_findings": ins.get("key_findings", []),
        "statistics": ins.get("statistics", []),
        "challenges": ins.get("challenges", []),
        "opportunities": ins.get("opportunities", []),
        "agreements": task.agreements,
        "contradictions": task.contradictions,
        "dominant_view": task.dominant_view,
        "confidence_score": task.confidence,
        "confidence_explanation": task.confidence_explanation,
        "avg_source_credibility": avg_cred,
        "total_sources": len(task.sources),
        "sources": [
            {
                "url": s.get("url", ""),
                "domain": s.get("domain", ""),
                "word_count": s.get("word_count", 0),
                "query": s.get("query", "")
            }
            for s in task.sources
        ],
        "follow_up_questions": task.follow_up_questions,
        "error_log": [e.get("message", str(e)) if isinstance(e, dict) else str(e)
                      for e in task.error_log]
    }
    return report