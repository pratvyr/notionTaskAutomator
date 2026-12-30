"""Mock LLM + mock Notion backend.

Shaped like the real thing on purpose: the real Notion API creates a
page in a database with properties (title / date / select / multi-select),
and a real LLM call would return structured JSON. Here both are local
and deterministic so the pipeline is testable offline. No network, no
tokens, no scraping - if I wire the real APIs later it will be through
the official Notion API with my own integration token.
"""
import itertools, json
from .inference import infer_due, infer_priority, infer_tags, clean_title
from .models import Task

class MockLLM:
    """Pretends to be an LLM extracting a task; actually rule-based."""
    def extract(self, text, today=None):
        if not text or not text.strip():
            raise ValueError("empty capture text")
        # Round-trip through JSON like a real structured-output call,
        # so malformed extraction fails here, not downstream.
        payload = json.loads(json.dumps({
            "title": clean_title(text),
            "due": infer_due(text, today=today),
            "priority": infer_priority(text),
            "tags": infer_tags(text),
        }))
        return Task(source_text=text, **payload).validate()

class MockNotion:
    """In-memory stand-in for a Notion database of tasks."""
    def __init__(self):
        self.pages = {}          # page_id -> properties dict (API-shaped)
        self._ids = itertools.count(1)
    def create_page(self, task):
        task.validate()
        page_id = f"mock-page-{next(self._ids):04d}"
        props = {
            "Name": {"title": [{"text": {"content": task.title}}]},
            "Status": {"select": {"name": task.status}},
            "Priority": {"select": {"name": task.priority}},
            "Tags": {"multi_select": [{"name": t} for t in task.tags]},
        }
        if task.due:
            props["Due"] = {"date": {"start": task.due}}
        self.pages[page_id] = {"id": page_id, "properties": props}
        task.page_id = page_id
        return page_id
    def list_tasks(self):
        out = []
        for page in self.pages.values():
            p = page["properties"]
            out.append(Task(
                title=p["Name"]["title"][0]["text"]["content"],
                due=p.get("Due", {}).get("date", {}).get("start"),
                priority=p["Priority"]["select"]["name"],
                tags=[t["name"] for t in p["Tags"]["multi_select"]],
                status=p["Status"]["select"]["name"],
                page_id=page["id"]))
        return out
