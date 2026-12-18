#!/usr/bin/env python3
"""Which channel of which post is missing, for the morning report. Exit 1 on any gap.

    python tools/post_status.py                    # the last 7 days, record from the publish-state branch
    python tools/post_status.py --days 3 --fetch   # fetch the branch first
    python tools/post_status.py --state published.json --today 2026-12-18

Every approved post whose day is in the window must have a record in published.json for each of its channels
(``x_manual`` is the ``x`` record; channels switched ``off`` in publish/config.yaml are skipped). Today's post
counts from its post time (08:30 local). The record is read from the ``publish-state`` branch, which holds what the
bots and ``record_manual`` wrote; the copy in the checkout is only a fallback and may be incomplete.

A gap on an API channel: dispatch the publish workflow (it skips what is recorded). A gap on a manual channel:
open the live profile first; if the post is there, ``record`` it; if not, ``check``, post by hand, then ``record``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate as v  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "publish-state"
CHANNEL_RECORD = {"x_manual": "x"}   # front matter channel -> published.json channel


def load_state(root: Path, state: Path | None, fetch: bool = False) -> tuple[dict, str]:
    """published.json from a given file, else from the state branch, else from the checkout."""
    if state:
        return json.loads(state.read_text(encoding="utf-8")), str(state)
    if fetch:
        subprocess.run(["git", "fetch", "--quiet", "origin", f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}"],
                       cwd=root, capture_output=True, text=True)
    shown = subprocess.run(["git", "show", f"origin/{BRANCH}:published.json"], cwd=root, capture_output=True, text=True)
    if shown.returncode == 0:
        return json.loads(shown.stdout or "{}"), f"origin/{BRANCH}"
    local = root / "published.json"
    data = json.loads(local.read_text(encoding="utf-8")) if local.exists() else {}
    return data, "published.json in the checkout (the state branch was not found; it may be incomplete)"


def gaps(root: Path, state: dict, now: dt.datetime, days: int = 7) -> tuple[list[str], list[str]]:
    """(lines for every due post, lines for every missing channel)."""
    cfg = yaml.safe_load((root / "publish" / "config.yaml").read_text(encoding="utf-8"))
    modes = cfg.get("channels") or {}
    hh, mm = str(cfg.get("post_time", "08:30")).split(":")
    local_now = now.astimezone(v.LOCAL_TZ)
    today = local_now.date()
    lines, missing = [], []
    for folder in v.post_folders(root):
        post = folder / "post.md"
        if not post.exists():
            continue
        try:
            meta, _ = v.parse_post(post)
        except (ValueError, yaml.YAMLError):
            continue
        d = meta.get("date")
        if meta.get("status") not in {"approved", "published"} or not isinstance(d, dt.date):
            continue
        if not today - dt.timedelta(days=days - 1) <= d <= today:
            continue
        if d == today and local_now < dt.datetime.combine(d, dt.time(int(hh), int(mm)), tzinfo=v.LOCAL_TZ):
            continue
        records = state.get(d.isoformat()) or {}
        marks = []
        for channel in meta.get("channels") or []:
            name = CHANNEL_RECORD.get(channel, channel)
            mode = modes.get(name)
            if mode in (None, False, "off"):   # YAML reads a bare off as false
                continue
            if name in records:
                marks.append(f"{name} ok")
                continue
            marks.append(f"{name} MISSING")
            if mode == "manual":
                hint = (f"open the live profile; then python -m publish.record_manual check --key {d} --channel {name}, "
                        f"post by hand if it is not there, and record --url <live link>")
            else:
                hint = "dispatch the publish workflow (it skips what is recorded)"
            missing.append(f"{d} {folder.name} {name}: {hint}")
        lines.append(f"{d} {folder.name}: " + (", ".join(marks) or "no channel"))
    return lines, missing


def main(argv: list[str] | None = None, now: dt.datetime | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=7, help="how many days back, today included")
    ap.add_argument("--state", type=Path, help="a published.json to read instead of the state branch")
    ap.add_argument("--fetch", action="store_true", help="fetch the publish-state branch first")
    ap.add_argument("--today", type=dt.date.fromisoformat, help="act as if it were this day, after the post time")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    if args.today:
        now = dt.datetime.combine(args.today, dt.time(23, 59), tzinfo=v.LOCAL_TZ)
    now = now or dt.datetime.now(dt.timezone.utc)
    state, source = load_state(args.root, args.state, args.fetch)
    lines, missing = gaps(args.root, state, now, args.days)
    print(f"record: {source}")
    for line in lines:
        print(line)
    for line in missing:
        print(f"GAP: {line}")
    print(f"{len(lines)} post(s) due in the last {args.days} day(s), {len(missing)} missing channel(s)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
