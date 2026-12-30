"""Due-date / priority inference from plain capture text.

Deliberately simple rules, not ML: I would rather see why it guessed
"tomorrow" than trust a black box with my deadlines.
"""
import datetime, re

WEEKDAYS = {d: i for i, d in enumerate(
    ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])}

def infer_due(text, today=None):
    today = today or datetime.date.today()
    t = text.lower()
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", t)
    if m:
        try:
            return datetime.date.fromisoformat(m.group(1)).isoformat()
        except ValueError:
            pass  # e.g. 2026-13-40 - fall through to other rules
    if "day after tomorrow" in t:
        return (today + datetime.timedelta(days=2)).isoformat()
    if "tomorrow" in t:
        return (today + datetime.timedelta(days=1)).isoformat()
    if "today" in t or "tonight" in t:
        return today.isoformat()
    m = re.search(r"\bin (\d+) days?\b", t)
    if m:
        return (today + datetime.timedelta(days=int(m.group(1)))).isoformat()
    m = re.search(r"\bnext (monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t)
    if m:
        delta = (WEEKDAYS[m.group(1)] - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=delta)).isoformat()
    m = re.search(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t)
    if m:
        delta = (WEEKDAYS[m.group(1)] - today.weekday()) % 7
        return (today + datetime.timedelta(days=delta)).isoformat()
    return None

def infer_priority(text):
    t = text.lower()
    if any(w in t for w in ("urgent", "asap", "deadline", "exam", "submission", "!!")):
        return "high"
    if any(w in t for w in ("someday", "whenever", "low priority", "no rush")):
        return "low"
    return "medium"

def infer_tags(text):
    return sorted(set(re.findall(r"#(\w+)", text.lower())))

def clean_title(text):
    """Strip the scheduling words back out so the title reads cleanly."""
    t = re.sub(r"#\w+", "", text)
    t = re.sub(r"\b(day after tomorrow|tomorrow|today|tonight|urgent|asap)\b", "", t, flags=re.I)
    t = re.sub(r"\bin \d+ days?\b", "", t, flags=re.I)
    t = re.sub(r"\b(next )?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", "", t, flags=re.I)
    t = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", t)
    t = re.sub(r"\s+", " ", t).strip(" -–—,.")
    return t[:1].upper() + t[1:] if t else t
