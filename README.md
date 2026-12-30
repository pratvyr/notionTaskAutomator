# notion-task-automator

I capture tasks as messy one-liners ("submit lab report tomorrow
#college urgent") and want them to end up as proper rows in my Notion
task database - but I do not want an AI writing into my task list
unsupervised. So this is the pipeline with the safety part built
first: capture -> extract -> dedupe -> **I approve** -> write -> audit
log. Both backends are mocks for now (rule-based "LLM", in-memory
"Notion"), shaped like the real APIs so swapping them later is a
small change. No network calls, no tokens, nothing scraped; the real
version would use the official Notion API with my own integration.

## How it works

- `automator/inference.py` - due dates ("tomorrow", "in 3 days",
  "next monday", explicit ISO dates), priority keywords, `#tags`,
  and title cleanup. Rules, not ML, so I can see why it guessed.
- `automator/backends.py` - `MockLLM` extracts a structured task
  (round-tripped through JSON like a real structured-output call);
  `MockNotion` stores pages in the property shape the Notion API
  uses (title / select / date / multi-select).
- `automator/pipeline.py` - dedupe on normalised title + due date,
  pending queue, `approve()` is the only write path, every event
  goes to an audit log (optionally JSON-lines on disk).
- `automator/cli.py` - demo captures, or pass your own. Without
  `--yes` it asks before every write. That prompt is the design.

## Run it

Python 3, standard library only.

```bash
python3 -m automator.cli --yes
python3 -m automator.cli "pay hostel fees tomorrow urgent"   # asks first
python3 -m unittest discover -s tests -v
```

Sample output from an actual run on 2026-12-30 (`--yes` demo; note
the deliberate duplicate capture being skipped):

```text
capture: 'submit embedded lab report tomorrow #college urgent'
  -> title='Submit embedded lab report' due=2026-12-31 priority=high tags=['college']
capture: 'buy ESP32 dev board in 3 days #hardware'
  -> title='Buy ESP32 dev board' due=2027-01-02 priority=medium tags=['hardware']
capture: 'submit embedded lab report tomorrow #college urgent'
  -> duplicate, skipped
capture: 'revise DSA graphs next monday'
  -> title='Revise DSA graphs' due=2027-01-04 priority=medium tags=[]
capture: 'someday learn Rust'
  -> title='Someday learn Rust' due=None priority=low tags=[]

4 task(s) pending approval
approved + wrote: Submit embedded lab report (mock-page-0001)
approved + wrote: Buy ESP32 dev board (mock-page-0002)
approved + wrote: Revise DSA graphs (mock-page-0003)
approved + wrote: Someday learn Rust (mock-page-0004)

Backend now holds 4 task(s); audit log has 9 entries
```

## Limitations

- Mocks only: no real LLM, no real Notion. Dates like "next friday"
  work; "before the fest" obviously does not.
- Dedupe is exact-title based, so "buy ESP32" vs "buy esp32 board"
  are different tasks.
- State is in-memory; restarting forgets everything except an audit
  file if you pass `--audit`.
