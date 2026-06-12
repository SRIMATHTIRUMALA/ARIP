import uuid
import time


class ResearchTask:
    STAGES = ["planning", "scraping", "processing", "analyzing",
              "validating", "visualizing", "reporting", "completed"]

    def __init__(self, topic: str):
        self.id = str(uuid.uuid4())[:8]
        self.topic = topic
        self.status = "pending"
        self.created_at = time.time()
        self.updated_at = time.time()
        self.subtasks: list = []
        self.sources: list = []
        self.processed_chunks: list = []
        self.insights: dict = {}
        self.confidence: int = 0
        self.confidence_explanation: str = ""
        self.report: dict = {}
        self.charts_data: dict = {}
        self.images: list = [] 
        self.follow_up_questions: list = []
        self.contradictions: list = []
        self.agreements: list = []
        self.dominant_view: str = ""
        self.error_log: list = []
        self.timeline: list = []

    def add_timeline_event(self, stage: str, status: str, message: str = ""):
        self.timeline.append({
            "stage": stage,
            "status": status,
            "message": message,
            "timestamp": time.time()
        })
        self.updated_at = time.time()

    def log_error(self, msg: str):
        self.error_log.append({"message": msg, "timestamp": time.time()})

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "topic": self.topic,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "subtasks": self.subtasks,
            "sources": self.sources,
            "insights": self.insights,
            "confidence": self.confidence,
            "confidence_explanation": self.confidence_explanation,
            "report": self.report,
            "charts_data": self.charts_data,
            "images": self.images, 
            "follow_up_questions": self.follow_up_questions,
            "contradictions": self.contradictions,
            "agreements": self.agreements,
            "dominant_view": self.dominant_view,
            "error_log": self.error_log,
            "timeline": self.timeline,
            "source_count": len(self.sources),
            "finding_count": len(self.insights.get("key_findings", []))
        }