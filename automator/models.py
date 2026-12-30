from dataclasses import dataclass, field
import datetime

@dataclass
class Task:
    title: str
    due: str = None            # ISO date YYYY-MM-DD or None
    priority: str = "medium"   # low | medium | high
    tags: list = field(default_factory=list)
    source_text: str = ""
    status: str = "not started"
    page_id: str = None        # filled by backend after creation

    def validate(self):
        if not self.title or not self.title.strip():
            raise ValueError("task title is empty")
        if self.priority not in ("low", "medium", "high"):
            raise ValueError(f"bad priority: {self.priority}")
        if self.due is not None:
            datetime.date.fromisoformat(self.due)  # raises if malformed
        return self

    def dedupe_key(self):
        # Same normalised title + same due date = same task, for my use.
        return (" ".join(self.title.lower().split()), self.due)
