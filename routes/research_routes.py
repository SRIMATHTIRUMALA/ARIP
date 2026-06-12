from flask import Blueprint, request, jsonify, render_template
from flask_socketio import join_room
from store import task_store, result_store, ResearchTask
from services.orchestrator import start_research_task
from extensions import socketio
from services.orchestrator import set_socketio
set_socketio(socketio)
@socketio.on("join")
def on_join(data):
    join_room(data["task_id"])
research_bp = Blueprint("research", __name__)


@research_bp.route("/")
def index():
    return render_template("dashboard.html")


@research_bp.route("/task/create", methods=["POST"])
def create_task():
    data = request.get_json(silent=True) or {}
    topic = data.get("topic", "").strip()
    depth = data.get("depth", "standard")
    if not topic or len(topic) < 5:
        return jsonify({"error": "Topic must be at least 5 characters"}), 400
    task = ResearchTask(topic)
    task.depth = depth
    task_store[task.id] = task
    start_research_task(task, task_store, result_store)
    return jsonify({"task_id": task.id, "status": "started", "topic": topic})


@research_bp.route("/task/<task_id>/status")
def task_status(task_id):
    task = task_store.get(task_id)
    if not task:
        saved = result_store.load(task_id)
        if saved:
            return jsonify(saved)
        return jsonify({"error": "Task not found"}), 404
    return jsonify(task.to_dict())


@research_bp.route("/history")
def history():
    mem_tasks = [t.to_dict() for t in task_store.values()]
    disk_tasks = result_store.list_all()
    disk_ids = {t["id"] for t in disk_tasks}
    combined = disk_tasks + [t for t in mem_tasks if t["id"] not in disk_ids]
    combined.sort(key=lambda x: x.get("created_at", 0), reverse=True)
    return jsonify(combined)
@research_bp.route("/history/delete-all", methods=["POST"])
def delete_all_history():
    try:
        # Clear in-memory store
        task_store.clear()
        # Clear disk store
        result_store.delete_all()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
@research_bp.route("/analytics")
def analytics_page():
    return render_template("analytics.html")

@research_bp.route("/analytics/data")
def analytics_data():
    from collections import Counter
    import datetime

    all_tasks = result_store.list_all()
    completed = [t for t in all_tasks if t.get("status") == "completed"]

    total_reports = len(completed)
    total_sources = sum(t.get("report", {}).get("total_sources", 0) for t in completed)
    total_words = sum(
        sum(s.get("word_count", 0) for s in t.get("report", {}).get("sources", []))
        for t in completed
    )
    scores = [t.get("report", {}).get("confidence_score", 0) for t in completed if t.get("report", {}).get("confidence_score")]
    avg_confidence = round(sum(scores) / len(scores)) if scores else 0

    # Activity last 7 days
    today = datetime.date.today()
    day_labels = [(today - datetime.timedelta(days=i)).strftime("%a %d") for i in range(6, -1, -1)]
    day_counts = {l: 0 for l in day_labels}
    for t in completed:
        ts = t.get("created_at", 0)
        if ts:
            d = datetime.date.fromtimestamp(ts).strftime("%a %d")
            if d in day_counts:
                day_counts[d] += 1

    # Confidence distribution
    high = sum(1 for s in scores if s >= 80)
    mid  = sum(1 for s in scores if 50 <= s < 80)
    low  = sum(1 for s in scores if s < 50)

    # Top domains
    domain_counter = Counter()
    for t in completed:
        for s in t.get("report", {}).get("sources", []):
            domain = s.get("domain", "")
            if domain:
                domain_counter[domain] += 1
    top10 = domain_counter.most_common(8)

    # Confidence trend (last 10 reports)
    recent_sorted = sorted(completed, key=lambda x: x.get("created_at", 0))[-10:]
    trend_labels = [datetime.date.fromtimestamp(t.get("created_at", 0)).strftime("%b %d") for t in recent_sorted]
    trend_data   = [t.get("report", {}).get("confidence_score", 0) for t in recent_sorted]

    # Recent reports table
    recent = []
    for t in sorted(completed, key=lambda x: x.get("created_at", 0), reverse=True)[:10]:
        recent.append({
            "id": t.get("id"),
            "topic": t.get("topic", "—"),
            "date": datetime.date.fromtimestamp(t.get("created_at", 0)).strftime("%b %d, %Y") if t.get("created_at") else "—",
            "confidence": t.get("report", {}).get("confidence_score", 0),
            "sources": t.get("report", {}).get("total_sources", 0),
        })

    return jsonify({
        "total_reports": total_reports,
        "avg_confidence": avg_confidence,
        "total_sources": total_sources,
        "total_words": total_words,
        "activity": {"labels": day_labels, "data": list(day_counts.values())},
        "conf_dist": {"high": high, "mid": mid, "low": low},
        "top_domains": {"labels": [d[0] for d in top10], "data": [d[1] for d in top10]},
        "trend": {"labels": trend_labels, "data": trend_data},
        "recent": recent
    })

@research_bp.route("/explore")
def explore_page():
    return render_template("explore.html")
