from flask import Blueprint, jsonify
from store import task_store, result_store

api_bp = Blueprint("api", __name__)


@api_bp.route("/tasks", methods=["GET"])
def list_tasks():
    mem = [t.to_dict() for t in task_store.values()]
    disk = result_store.list_all()
    disk_ids = {t["id"] for t in disk}
    combined = disk + [t for t in mem if t["id"] not in disk_ids]
    combined.sort(key=lambda x: x.get("created_at", 0), reverse=True)
    return jsonify({"tasks": combined, "count": len(combined)})


@api_bp.route("/task/<task_id>", methods=["GET"])
def get_task(task_id):
    task = task_store.get(task_id)
    if task:
        return jsonify(task.to_dict())
    saved = result_store.load(task_id)
    if saved:
        return jsonify(saved)
    return jsonify({"error": "Task not found"}), 404


@api_bp.route("/task/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    if task_id in task_store:
        del task_store[task_id]
        return jsonify({"deleted": task_id})
    return jsonify({"error": "Task not found"}), 404


@api_bp.route("/stats", methods=["GET"])
def stats():
    all_tasks = [t.to_dict() for t in task_store.values()] + result_store.list_all()
    completed = [t for t in all_tasks if t.get("status") == "completed"]
    failed = [t for t in all_tasks if t.get("status") == "failed"]
    avg_conf = round(sum(t.get("confidence", 0) for t in completed) / max(len(completed), 1), 1)
    return jsonify({
        "total_tasks": len(all_tasks),
        "completed": len(completed),
        "failed": len(failed),
        "avg_confidence": avg_conf
    })