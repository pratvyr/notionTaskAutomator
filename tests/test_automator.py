import datetime, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from automator.inference import infer_due, infer_priority, infer_tags, clean_title
from automator.backends import MockLLM, MockNotion
from automator.pipeline import Pipeline, AuditLog
from automator.models import Task

TODAY = datetime.date(2026, 12, 30)  # Wednesday

class InferenceTests(unittest.TestCase):
    def test_tomorrow(self):
        self.assertEqual(infer_due("submit report tomorrow", TODAY), "2026-12-31")
    def test_day_after_tomorrow_not_shadowed(self):
        self.assertEqual(infer_due("x day after tomorrow", TODAY), "2027-01-01")
    def test_in_n_days(self):
        self.assertEqual(infer_due("buy board in 3 days", TODAY), "2027-01-02")
    def test_explicit_date(self):
        self.assertEqual(infer_due("exam 2027-01-15", TODAY), "2027-01-15")
    def test_bad_explicit_date_falls_through(self):
        self.assertIsNone(infer_due("exam 2026-13-40", TODAY))
    def test_next_monday(self):
        self.assertEqual(infer_due("revise next monday", TODAY), "2027-01-04")
    def test_no_date(self):
        self.assertIsNone(infer_due("learn rust", TODAY))
    def test_priority(self):
        self.assertEqual(infer_priority("urgent: pay fees"), "high")
        self.assertEqual(infer_priority("someday learn rust"), "low")
        self.assertEqual(infer_priority("buy notebook"), "medium")
    def test_tags_and_title(self):
        self.assertEqual(infer_tags("x #College #dsa #college"), ["college", "dsa"])
        self.assertEqual(clean_title("submit report tomorrow #college"), "Submit report")

class BackendTests(unittest.TestCase):
    def test_extract(self):
        t = MockLLM().extract("submit lab report tomorrow #college urgent", today=TODAY)
        self.assertEqual((t.title, t.due, t.priority), ("Submit lab report", "2026-12-31", "high"))
    def test_extract_empty_raises(self):
        with self.assertRaises(ValueError): MockLLM().extract("   ")
    def test_notion_roundtrip(self):
        notion = MockNotion()
        pid = notion.create_page(Task(title="Test", due="2027-01-01", tags=["x"]))
        self.assertEqual(pid, "mock-page-0001")
        got = notion.list_tasks()[0]
        self.assertEqual((got.title, got.due, got.tags), ("Test", "2027-01-01", ["x"]))
    def test_task_validation(self):
        with self.assertRaises(ValueError): Task(title="").validate()
        with self.assertRaises(ValueError): Task(title="x", priority="critical").validate()
        with self.assertRaises(ValueError): Task(title="x", due="31-12-2026").validate()

class PipelineTests(unittest.TestCase):
    def test_nothing_written_before_approval(self):
        pipe = Pipeline(); pipe.capture("buy board tomorrow", today=TODAY)
        self.assertEqual(pipe.notion.list_tasks(), [])
        pipe.approve()
        self.assertEqual(len(pipe.notion.list_tasks()), 1)
    def test_reject_writes_nothing(self):
        pipe = Pipeline(); pipe.capture("buy board tomorrow", today=TODAY)
        pipe.reject()
        self.assertEqual(pipe.notion.list_tasks(), [])
    def test_dedupe_pending_and_written(self):
        pipe = Pipeline()
        _, dup1 = pipe.capture("buy board tomorrow", today=TODAY)
        _, dup2 = pipe.capture("Buy  board tomorrow", today=TODAY)
        pipe.approve_all()
        _, dup3 = pipe.capture("buy board tomorrow", today=TODAY)
        self.assertEqual((dup1, dup2, dup3), (False, True, True))
        self.assertEqual(len(pipe.notion.list_tasks()), 1)
    def test_same_title_different_due_not_duplicate(self):
        pipe = Pipeline()
        pipe.capture("gym tomorrow", today=TODAY)
        _, dup = pipe.capture("gym in 3 days", today=TODAY)
        self.assertFalse(dup)
    def test_approve_empty_raises(self):
        with self.assertRaises(IndexError): Pipeline().approve()
    def test_audit_log_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "audit.jsonl")
            pipe = Pipeline(audit=AuditLog(path))
            pipe.capture("buy board tomorrow", today=TODAY); pipe.approve()
            lines = open(path).read().strip().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertIn("approved_write", lines[1])

if __name__ == "__main__":
    unittest.main()
