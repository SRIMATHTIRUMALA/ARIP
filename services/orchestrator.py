import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from utils.logger import get_logger
from services.planner import plan_research
from services.scraper import scrape_research, get_search_urls, scrape_url
from services.processor import process_sources
from services.rag_service import build_index, build_context
from services.groq_engine import get_client, synthesize_insights, analyze_contradictions, score_confidence
from services.validator import extract_statements, score_all_sources
from services.visualizer import build_charts_data
from services.report_generator import generate_report
from services.image_fetcher import fetch_topic_images


logger = get_logger("orchestrator")

_socketio = None

def set_socketio(sio):
    global _socketio
    _socketio = sio

def emit(task_id, event, data):
    if _socketio:
        _socketio.emit(event, data, room=task_id)


# ── Speed Mode: scrape one query in parallel
def _scrape_single_query(query: str, seen_urls: set, lock: threading.Lock) -> list:
    results = []
    urls = get_search_urls(query, num=4)
    for url in urls:
        with lock:
            if url in seen_urls:
                continue
            seen_urls.add(url)
        result = scrape_url(url)
        if result["status"] == "success":
            result["query"] = query
            results.append(result)
    return results


def scrape_parallel(topic: str, subtasks: list) -> list:
    queries = [topic] + subtasks[:3]   # same as original: topic + 3 subtasks
    seen_urls = set()
    lock = threading.Lock()
    all_sources = []

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_scrape_single_query, q, seen_urls, lock): q for q in queries}
        for future in as_completed(futures):
            try:
                results = future.result()
                all_sources.extend(results)
            except Exception as e:
                logger.warning(f"Parallel scrape error: {e}")

    logger.info(f"[Speed Mode] Collected {len(all_sources)} sources in parallel")
    return all_sources


def run_research(task, task_store: dict, result_store=None):
    try:
        client = get_client()

        # ── Stage 1: Planning
        task.status = "planning"
        emit(task.id, "progress", {"stage": "Planning", "status": "running", "msg": f"Breaking down '{task.topic}' into research subtasks..."})
        task.add_timeline_event("Planning", "running", f"Breaking down '{task.topic}' into research subtasks...")
        subtasks = plan_research(task.topic, client)
        task.subtasks = subtasks
        task.add_timeline_event("Planning", "completed", f"{len(subtasks)} subtasks generated")
        emit(task.id, "progress", {"stage": "Planning", "status": "completed", "msg": f"✓ {len(subtasks)} subtasks generated"})

        # ── Stage 2: Scraping (⚡ Speed Mode — parallel)
        task.status = "scraping"
        task.add_timeline_event("Scraping", "running", "Searching and collecting data in parallel...")
        emit(task.id, "progress", {"stage": "Scraping", "status": "running", "msg": "⚡ Searching the web in parallel..."})

        sources = scrape_parallel(task.topic, subtasks)   # ← CHANGED: was scrape_research()

        if not sources:
            task.log_error("No sources collected — check network connection or try a broader topic")
            task.add_timeline_event("Scraping", "warning", "No sources found — proceeding with AI-only analysis")
            emit(task.id, "progress", {"stage": "Scraping", "status": "warning", "msg": "⚠ No sources found — using AI-only analysis"})
        else:
            task.sources = score_all_sources(sources)
            if not task.sources:
                task.sources = []
            task.add_timeline_event("Scraping", "completed", f"{len(sources)} sources collected successfully")
            emit(task.id, "progress", {"stage": "Scraping", "status": "completed", "msg": f"✓ {len(sources)} sources collected"})
            for s in task.sources[:5]:
                domain = s.get("domain", "") if isinstance(s, dict) else getattr(s, "domain", "")
                words = s.get("word_count", 0) if isinstance(s, dict) else getattr(s, "word_count", 0)
                url = s.get("url", "") if isinstance(s, dict) else getattr(s, "url", "")
                emit(task.id, "source_found", {"domain": domain, "words": words, "url": url})

        # ── Stage 3: Processing
        task.status = "processing"
        task.add_timeline_event("Processing", "running", "Cleaning, deduplicating, and chunking content...")
        emit(task.id, "progress", {"stage": "Processing", "status": "running", "msg": "Cleaning and chunking content..."})
        chunks = process_sources(task.sources if task.sources else [])
        task.processed_chunks = chunks
        task.add_timeline_event("Processing", "completed", f"{len(chunks)} text chunks created")
        emit(task.id, "progress", {"stage": "Processing", "status": "completed", "msg": f"✓ {len(chunks)} text chunks ready"})

        # ── Stage 4: RAG + AI Synthesis
        task.status = "analyzing"
        task.add_timeline_event("RAG & Retrieval", "running", "Building vector index and retrieving relevant context...")
        emit(task.id, "progress", {"stage": "RAG & Retrieval", "status": "running", "msg": "Building knowledge index..."})
        if chunks:
            index, _ = build_index(chunks)
            context, relevant = build_context(task.topic, chunks, index)
        else:
            context = f"Research topic: {task.topic}. Subtasks: " + "; ".join(subtasks)
            relevant = []
        task.add_timeline_event("RAG & Retrieval", "completed", f"Context built from {len(relevant)} relevant chunks")
        emit(task.id, "progress", {"stage": "RAG & Retrieval", "status": "completed", "msg": f"✓ Context built from {len(relevant)} chunks"})

        task.add_timeline_event("AI Synthesis", "running", "Running Groq LLM analysis on retrieved content...")
        emit(task.id, "progress", {"stage": "AI Synthesis", "status": "running", "msg": "Running Groq LLM analysis..."})
        insights = synthesize_insights(task.topic, context, client)
        task.insights = insights
        task.follow_up_questions = insights.get("follow_up_questions", [])
        task.add_timeline_event("AI Synthesis", "completed", f"{len(insights.get('key_findings', []))} findings extracted")
        emit(task.id, "progress", {"stage": "AI Synthesis", "status": "completed", "msg": f"✓ {len(insights.get('key_findings', []))} findings extracted"})

        # ── Stage 5: Validation
        task.status = "validating"
        task.add_timeline_event("Validation", "running", "Comparing sources, detecting contradictions...")
        emit(task.id, "progress", {"stage": "Validation", "status": "running", "msg": "Detecting contradictions across sources..."})
        statements = extract_statements(chunks if chunks else relevant)
        contradiction_data = analyze_contradictions(statements, client)
        task.agreements = contradiction_data.get("agreements", [])
        task.contradictions = contradiction_data.get("contradictions", [])
        task.dominant_view = contradiction_data.get("dominant_view", "")
        conf_data = score_confidence(
            source_count=len(task.sources) if task.sources else 0,
            topics=subtasks,
            contradictions=task.contradictions,
            client=client
        )
        task.confidence = conf_data.get("score", 65)
        task.confidence_explanation = conf_data.get("explanation", "")
        task.add_timeline_event("Validation", "completed", f"Confidence score: {task.confidence}%")
        emit(task.id, "progress", {"stage": "Validation", "status": "completed", "msg": f"✓ Confidence score: {task.confidence}%"})

        # ── Stage 6: Visualization
        task.status = "visualizing"
        task.add_timeline_event("Visualization", "running", "Preparing chart data and visual summaries...")
        emit(task.id, "progress", {"stage": "Visualization", "status": "running", "msg": "Building charts and visualizations..."})
        task.charts_data = build_charts_data(task.topic, insights, task.sources)
        task.add_timeline_event("Visualization", "completed", f"{len(task.charts_data)} visualizations prepared")
        emit(task.id, "progress", {"stage": "Visualization", "status": "completed", "msg": f"✓ {len(task.charts_data)} charts prepared"})
        task.images = fetch_topic_images(task.topic, count=6)
        logger.info(f"[Images] Fetched {len(task.images)} images for: {task.topic}")

        # ── Stage 7: Report
        task.status = "reporting"
        task.add_timeline_event("Report Generation", "running", "Compiling final structured research report...")
        emit(task.id, "progress", {"stage": "Report Generation", "status": "running", "msg": "Writing final report..."})
        task.report = generate_report(task)
        task.add_timeline_event("Report Generation", "completed", "Report ready — all findings compiled")
        emit(task.id, "progress", {"stage": "Report Generation", "status": "completed", "msg": "✓ Report ready!"})

        # ── Complete
        task.status = "completed"
        task_store[task.id] = task
        emit(task.id, "completed", {"task_id": task.id, "topic": task.topic})

        if result_store:
            try:
                result_store.save(task.to_dict())
            except Exception as e:
                logger.warning(f"Could not persist task to disk: {e}")

        logger.info(f"Task {task.id} completed successfully")

    except Exception as e:
        logger.error(f"Orchestrator pipeline error: {e}")
        task.status = "failed"
        task.log_error(str(e))
        task.add_timeline_event("Pipeline Error", "failed", str(e))
        emit(task.id, "error", {"msg": str(e)})


def start_research_task(task, task_store: dict, result_store=None):
    thread = threading.Thread(
        target=run_research,
        args=(task, task_store, result_store),
        daemon=True
    )
    thread.start()
    logger.info(f"Research thread started for task {task.id}")