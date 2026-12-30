"""CLI demo: python3 -m automator.cli "submit lab report tomorrow #college"
Add --yes to approve writes without the prompt (used in README demo).
Without --yes it asks before every write - that is the whole design.
"""
import argparse, sys
from .pipeline import Pipeline, AuditLog

DEMO_CAPTURES = [
    "submit embedded lab report tomorrow #college urgent",
    "buy ESP32 dev board in 3 days #hardware",
    "submit embedded lab report tomorrow #college urgent",  # duplicate on purpose
    "revise DSA graphs next monday",
    "someday learn Rust",
]

def run(captures, auto_yes, audit_path=None):
    pipe = Pipeline(audit=AuditLog(audit_path))
    for text in captures:
        task, dup = pipe.capture(text)
        print(f"capture: {text!r}")
        if dup:
            print("  -> duplicate, skipped")
        else:
            print(f"  -> title={task.title!r} due={task.due} "
                  f"priority={task.priority} tags={task.tags}")
    print(f"\n{len(pipe.pending)} task(s) pending approval")
    for task in list(pipe.pending):
        if auto_yes:
            pipe.approve(0)
            print(f"approved + wrote: {task.title} ({task.page_id})")
        else:
            ans = input(f"Write {task.title!r} to Notion? [y/N] ").strip().lower()
            if ans == "y":
                pipe.approve(0); print(f"  wrote {task.page_id}")
            else:
                pipe.reject(0); print("  rejected, nothing written")
    print(f"\nBackend now holds {len(pipe.notion.list_tasks())} task(s); "
          f"audit log has {len(pipe.audit.entries)} entries")
    return 0

def main(argv=None):
    p = argparse.ArgumentParser(prog="automator")
    p.add_argument("captures", nargs="*", help="capture text(s); empty = built-in demo")
    p.add_argument("--yes", action="store_true", help="approve all writes")
    p.add_argument("--audit", metavar="FILE", help="append audit log to FILE (JSON lines)")
    args = p.parse_args(argv)
    try:
        return run(args.captures or DEMO_CAPTURES, args.yes, args.audit)
    except (ValueError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
