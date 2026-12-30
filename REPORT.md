# Report - notion-task-automator

Date: 2026-12-30
Track: AI agent / automator

## Objective

Build the connector pattern I actually trust for letting an LLM act
inside another app: the model proposes, I approve, then it writes,
and everything is logged. Applied to my real itch - messy capture
text becoming structured Notion tasks - with mock backends so the
pipeline logic is testable offline before any real API keys exist.

## How it works

Capture text goes to `MockLLM.extract`, which infers title, due date,
priority and tags with explicit rules and validates the result as a
`Task`. The pipeline checks duplicates against both pending and
already-written tasks (normalised title + due date). Nothing reaches
`MockNotion` until `approve()` is called; the CLI prompts per task
unless `--yes` is passed. `MockNotion.create_page` builds the same
property shapes the official Notion API expects, so a real backend
only has to replace that one class. Every capture, duplicate skip,
approval and rejection is audit-logged, optionally to a JSON-lines
file.

## Tests actually run

On 2026-12-30, Python 3.12.3:

```bash
python3 -m unittest discover -s tests
# Ran 19 tests in 0.019s - OK
```

Covering date inference (tomorrow / day-after-tomorrow / in-N-days /
next-weekday / explicit and malformed ISO dates, all against a fixed
"today" of 2026-12-30), priority and tag inference, title cleanup,
mock backend round-trip, task validation, the approval gate (nothing
written before approval, rejection writes nothing), dedupe against
pending and written tasks, and audit-log file output. The CLI demo
was run with `--yes`; real output is in the README.

## Honest limitations

- No real LLM and no real Notion integration yet - extraction quality
  on genuinely messy text is unproven, and rule-based inference will
  miss phrasings a model would catch.
- Approval is per-task in a terminal; there is no batching UI, undo,
  or edit-before-approve (reject and recapture is the only fix).
- In-memory state; a crash loses pending captures.

## Next steps

1. Real Notion backend via the official API (my own integration
   token, database id from config, never hardcoded).
2. Real LLM extraction behind the same `extract()` interface, with
   the rule-based version as offline fallback.
3. Edit-before-approve in the CLI and a persistent pending queue.
