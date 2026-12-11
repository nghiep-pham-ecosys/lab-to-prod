"""No merged work, no post: the check behind it. Toy example, written fresh for this note.

check_item() copies the rule and the error messages of check_work_refs in tools/validate.py of this repo
(lab-to-prod PR #41): every calendar item from 2026-W48 needs `work:`, each id must be in content/work.yaml, and
the work must be merged on or before the post date. The ledger and calendar below are made up.

Run (Python 3.12, stdlib only):  python ledger_check.py
"""

import datetime as dt

LEDGER = {"demo-tool-schemas": dt.date(2026, 11, 18), "demo-mcp-server": dt.date(2026, 11, 25)}

CALENDAR = [
    (dt.date(2026, 11, 23), "Gradient descent in three lines", None),
    (dt.date(2026, 11, 24), "An MCP server around the runner", "demo-mcp-server"),
    (dt.date(2026, 11, 26), "Tool schemas with units", "demo-tool-schemas"),
    (dt.date(2026, 11, 27), "Prompt caching in practice", "demo-cache-notes"),
]


def check_item(date, work):
    if work is None:
        return "from 2026-W48 every item needs work: <id> from content/work.yaml"
    if work not in LEDGER:
        return f"work {work!r} is not in content/work.yaml"
    if LEDGER[work] > date:
        return f"work {work!r} was merged on {LEDGER[work]}, after {date}"
    return "ok"


for date, topic, work in CALENDAR:
    print(f"{date}  {topic:34} {check_item(date, work)}")
