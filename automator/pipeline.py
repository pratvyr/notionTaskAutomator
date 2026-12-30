"""Capture -> extract -> dedupe -> approval -> write -> audit.

The approval gate is the point: an automator that writes straight into
my task list will eventually write garbage into it. Nothing reaches
the backend unless approve() is called (CLI asks, tests pass a flag).
"""
import datetime, json, os
from .backends import MockLLM, MockNotion

class AuditLog:
    def __init__(self, path=None):
        self.path = path
        self.entries = []
    def record(self, event, detail):
        entry = {"ts": datetime.datetime.now().isoformat(timespec="seconds"),
                 "event": event, "detail": detail}
        self.entries.append(entry)
        if self.path:
            with open(self.path, "a") as f:
                f.write(json.dumps(entry) + "\n")
        return entry

class Pipeline:
    def __init__(self, llm=None, notion=None, audit=None):
        self.llm = llm or MockLLM()
        self.notion = notion or MockNotion()
        self.audit = audit or AuditLog()
        self.pending = []        # extracted, awaiting approval

    def capture(self, text, today=None):
        """Extract a task and queue it. Returns (task, is_duplicate)."""
        task = self.llm.extract(text, today=today)
        existing = {t.dedupe_key() for t in self.notion.list_tasks()}
        existing |= {t.dedupe_key() for t in self.pending}
        dup = task.dedupe_key() in existing
        self.audit.record("capture_duplicate" if dup else "capture",
                          {"title": task.title, "due": task.due})
        if not dup:
            self.pending.append(task)
        return task, dup

    def approve(self, index=0):
        """Write pending[index] to the backend. The only write path."""
        if not self.pending:
            raise IndexError("nothing pending to approve")
        task = self.pending.pop(index)
        page_id = self.notion.create_page(task)
        self.audit.record("approved_write", {"title": task.title, "page_id": page_id})
        return task

    def reject(self, index=0):
        if not self.pending:
            raise IndexError("nothing pending to reject")
        task = self.pending.pop(index)
        self.audit.record("rejected", {"title": task.title})
        return task

    def approve_all(self):
        written = []
        while self.pending:
            written.append(self.approve(0))
        return written
