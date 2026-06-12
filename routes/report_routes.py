from flask import Blueprint, render_template, jsonify, abort, request, Response
from store import task_store, result_store
from services.groq_engine import get_client
from services.citation_generator import generate_citations
from config import Config
import datetime

report_bp = Blueprint("report", __name__)


def _load_task(task_id):
    task_obj = task_store.get(task_id)
    if task_obj:
        return task_obj.to_dict()
    return result_store.load(task_id)


@report_bp.route("/<task_id>")
def view_report(task_id):
    task = task_store.get(task_id)
    if task:
        return render_template("report_view.html", task=task.to_dict())
    saved = result_store.load(task_id)
    if saved:
        return render_template("report_view.html", task=saved)
    abort(404)


@report_bp.route("/<task_id>/json")
def report_json(task_id):
    task = task_store.get(task_id)
    if task:
        return jsonify(task.report)
    saved = result_store.load(task_id)
    if saved:
        return jsonify(saved.get("report", {}))
    return jsonify({"error": "Report not found"}), 404


@report_bp.route("/<task_id>/chat", methods=["POST"])
def report_chat(task_id):
    try:
        data     = request.get_json()
        question = data.get("question", "").strip()
        history  = data.get("history", [])
        if not question:
            return jsonify({"error": "No question provided"}), 400
        task = _load_task(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        report = task.get("report", {})
        if not report:
            return jsonify({"error": "Report not ready"}), 404
        ctx = [
            f"RESEARCH TOPIC: {task.get('topic', '')}",
            f"CONFIDENCE: {report.get('confidence_score', 0)}%",
            f"SOURCES: {report.get('total_sources', 0)}",
        ]
        if report.get("summary"):
            ctx.append(f"\nSUMMARY:\n{report['summary']}")
        for key, label in [
            ("key_findings","KEY FINDINGS"),("statistics","STATISTICS"),
            ("challenges","CHALLENGES"),("opportunities","OPPORTUNITIES"),
            ("agreements","AGREEMENTS"),("contradictions","CONTRADICTIONS"),
            ("follow_up_questions","FOLLOW-UP"),
        ]:
            items = report.get(key, [])
            if items:
                ctx.append(f"\n{label}:\n" + "\n".join(f"- {i}" for i in items))
        sources = report.get("sources", [])
        if sources:
            ctx.append("\nSOURCES:\n" + "\n".join(
                f"- {s.get('domain','?')}: {s.get('word_count',0)} words" for s in sources[:15]))
        system_prompt = f"""You are ARIP Research Assistant. Answer ONLY using the research data below.
If not in the data say: "This was not found in the research report."
Be concise (max 300 words). Use bullet points for lists.
--- DATA ---
{chr(10).join(ctx)}
--- END ---"""
        messages = [{"role": "system", "content": system_prompt}]
        for h in history[:-1]:
            if h.get("role") in ("user", "assistant") and h.get("content"):
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": question})
        client   = get_client()
        response = client.chat.completions.create(
            model=Config.GROQ_MODEL, messages=messages, max_tokens=500, temperature=0.4)
        return jsonify({"answer": response.choices[0].message.content.strip()})
    except Exception as e:
        print(f"[Chat Error] {e}")
        return jsonify({"error": str(e)}), 500


@report_bp.route("/<task_id>/citations")
def get_citations(task_id):
    style = request.args.get("style", "apa").lower()
    task  = _load_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    sources = task.get("report", {}).get("sources", [])
    if not sources:
        return jsonify({"error": "No sources found"}), 404
    citations = generate_citations(sources, style=style)
    return jsonify({"style": style, "count": len(citations), "citations": citations})


@report_bp.route("/<task_id>/citations/download")
def download_citations(task_id):
    style   = request.args.get("style", "apa").lower()
    task    = _load_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    sources   = task.get("report", {}).get("sources", [])
    topic     = task.get("topic", "Research")
    citations = generate_citations(sources, style=style)
    content   = f"ARIP Citations\nTopic: {topic}\nStyle: {style.upper()}\n"
    content  += f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    content  += "=" * 60 + "\n\n"
    for i, c in enumerate(citations, 1):
        content += f"{i}. {c}\n\n"
    return Response(content, mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename=citations_{style}_{task_id[:8]}.txt"})


@report_bp.route("/<task_id>/export/ppt")
def export_ppt(task_id):
    from services.ppt_generator import generate_ppt
    task = _load_task(task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    try:
        ppt_bytes  = generate_ppt(task)
        topic_slug = task.get("topic", "report").replace(" ", "_")[:30]
        filename   = f"ARIP_{topic_slug}_{task_id[:8]}.pptx"
        return Response(ppt_bytes,
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": f"attachment; filename={filename}"})
    except Exception as e:
        print(f"[PPT Error] {e}")
        return jsonify({"error": str(e)}), 500
from services.academic_generator import generate_full_paper

@report_bp.route("/<task_id>/academic")
def academic_paper(task_id):
    task = _load_task(task_id)          # ← uses YOUR existing helper, not SQLAlchemy
    if not task:
        abort(404)

    topic = task.get("topic", "Research")
    report = task.get("report", {})

    # Build summary from existing report data
    summary_parts = []
    if report.get("summary"):
        summary_parts.append(f"Summary: {report['summary']}")
    if report.get("key_findings"):
        summary_parts.append("Key Findings:\n" + "\n".join(f"- {f}" for f in report["key_findings"][:10]))
    if report.get("statistics"):
        summary_parts.append("Statistics:\n" + "\n".join(f"- {s}" for s in report["statistics"][:5]))
    if report.get("challenges"):
        summary_parts.append("Challenges:\n" + "\n".join(f"- {c}" for c in report["challenges"][:5]))
    if report.get("opportunities"):
        summary_parts.append("Opportunities:\n" + "\n".join(f"- {o}" for o in report["opportunities"][:5]))

    report_summary = "\n\n".join(summary_parts) if summary_parts else f"Topic: {topic}"

    paper = generate_full_paper(topic, report_summary)

    return render_template("academic_paper.html", task=task, paper=paper)