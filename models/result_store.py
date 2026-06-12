import json
import os


class ResultStore:
    """Saves and loads completed research tasks to/from disk as JSON files."""

    def __init__(self, store_dir: str = None):
        if store_dir is None:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            store_dir = os.path.join(base, "data", "processed")
        self.store_dir = store_dir
        os.makedirs(self.store_dir, exist_ok=True)

    def save(self, task_dict: dict):
        path = os.path.join(self.store_dir, f"task_{task_dict['id']}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(task_dict, f, indent=2, ensure_ascii=False)

    def load(self, task_id: str) -> dict | None:
        path = os.path.join(self.store_dir, f"task_{task_id}.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def list_all(self) -> list:
        results = []
        for fname in sorted(os.listdir(self.store_dir), reverse=True):
            if fname.startswith("task_") and fname.endswith(".json"):
                fpath = os.path.join(self.store_dir, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    try:
                        results.append(json.load(f))
                    except Exception:
                        pass
        return results
    def delete_all(self):
        import glob
        files = glob.glob(os.path.join(self.store_dir, "*.json"))
        for f in files:
            os.remove(f)