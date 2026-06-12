from models.research_task import ResearchTask
from models.source_record import SourceRecord
from models.result_store import ResultStore

task_store: dict = {}
result_store = ResultStore()


__all__ = ["task_store", "result_store", "ResearchTask", "SourceRecord", "ResultStore"]
