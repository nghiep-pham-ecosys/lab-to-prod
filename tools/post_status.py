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

    python tools/post_status.py --fetch --dispatch   # also dispatch publish.yml once for today's API gaps

``--dispatch`` (approved rule, Nghiep 2026-12-15) runs ``gh workflow run publish.yml -f event=daily`` once when a
channel of the ``daily`` event in publish/config.yaml (LinkedIn, DEV, ...) of today's approved post is still missing
15 min after ``post_time`` (08:45). It does not dispatch before that time (it prints when to run again), while a
publish.yml run is queued or in progress, when publish.yml was already dispatched today (read that run first: a
run that posted but failed to record would post again), when a PAUSE file exists, or when only manual channels or
older posts are missing (a daily run posts only today's items; those gaps are listed). gh runs without GH_TOKEN or GITHUB_TOKEN, so
the stored gh login is used. Exit codes with --dispatch: 0 nothing missing, or dispatched and no other gap; 1 a gap
remains that was not dispatched for; 2 a gh error or bad arguments. Without --dispatch: 0 no gap, 1 a gap.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
import validate as v  # noqa: E402
from publish.youtube_dispatch import GhError, busy_runs, gh_env  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "publish-state"
CHANNEL_RECORD = {"x_manual": "x"}   # front matter channel -> published.json channel
WORKFLOW = "publish.yml"
EVENT = "daily"
DISPATCH_DELAY = dt.timedelta(minutes=15)   # after post_time: the 08:15 run has had its chance
RUN_FIELDS = "databaseId,status,conclusion,url,createdAt,event"


class Gap(NamedTuple):
    day: dt.date
    folder: str
    channel: str   # published.json channel
    mode: str      # "api" or "manual"
    status: str    # front matter status: "approved" or "published"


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


def load_config(root: Path) -> dict:
    return yaml.safe_load((root / "publish" / "config.yaml").read_text(encoding="utf-8")) or {}


def post_time(cfg: dict, day: dt.date) -> dt.datetime:
    hh, mm = str(cfg.get("post_time", "08:30")).split(":")
    return dt.datetime.combine(day, dt.time(int(hh), int(mm)), tzinfo=v.LOCAL_TZ)


def gaps(root: Path, state: dict, now: dt.datetime, days: int = 7) -> tuple[list[str], list[str]]:
    """(lines for every due post, lines for every missing channel)."""
    lines, found = scan(root, state, now, days)
    return lines, [g[1] for g in found]


def scan(root: Path, state: dict, now: dt.datetime, days: int = 7) -> tuple[list[str], list[tuple[Gap, str]]]:
    """(lines for every due post, (gap, line) for every missing channel)."""
    cfg = load_config(root)
    modes = cfg.get("channels") or {}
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
        if d == today and local_now < post_time(cfg, d):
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
            gap = Gap(d, folder.name, name, "manual" if mode == "manual" else "api", str(meta.get("status")))
            missing.append((gap, f"{d} {folder.name} {name}: {hint}"))
        lines.append(f"{d} {folder.name}: " + (", ".join(marks) or "no channel"))
    return lines, missing


def _local(when: str | None) -> dt.datetime | None:
    try:
        parsed = dt.datetime.fromisoformat(str(when).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(v.LOCAL_TZ) if parsed.tzinfo else None


class PublishGh:
    """The gh calls --dispatch makes. ``runner`` is subprocess.run; tests pass a fake."""

    def __init__(self, repo: str, runner=subprocess.run):
        self.repo = repo
        self.runner = runner

    def _ok(self, *args: str) -> str:
        proc = self.runner(["gh", *args, "-R", self.repo], capture_output=True, text=True, env=gh_env())
        if proc.returncode != 0:
            raise GhError(f"gh {' '.join(args[:2])} failed: {(proc.stderr or '').strip()[:300]}")
        return proc.stdout

    def runs(self, limit: int = 20, event: str | None = None, created: dt.date | None = None) -> list[dict]:
        args = ["run", "list", "--workflow", WORKFLOW, "-L", str(limit), "--json", RUN_FIELDS]
        if event:
            args += ["--event", event]
        if created:
            args += ["--created", f">={created.isoformat()}"]
        return json.loads(self._ok(*args) or "[]")

    def dispatch(self, event: str) -> None:
        self._ok("workflow", "run", WORKFLOW, "-f", f"event={event}")


def repo_slug(root: Path) -> str | None:
    """owner/name of the origin remote on GitHub."""
    proc = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", proc.stdout.strip())
    return m.group(1) if m else None


def split_gaps(found: list[tuple[Gap, str]], cfg: dict, now: dt.datetime) -> tuple[list[Gap], list[str]]:
    """(gaps a daily publish run posts, a line for every other gap and why it is not dispatched for)."""
    today = now.astimezone(v.LOCAL_TZ).date()
    daily = set((cfg.get("events") or {}).get(EVENT) or [])
    fix, rest = [], []
    for gap, _ in found:
        where = f"{gap.day} {gap.folder} {gap.channel}"
        if gap.mode != "api":
            rest.append(f"{where}: manual channel, post and record it by hand")
        elif gap.status != "approved":
            rest.append(f"{where}: status {gap.status}; a publish run posts only approved posts")
        elif gap.channel not in daily:
            rest.append(f"{where}: not a channel of the {EVENT} event in publish/config.yaml, so a {EVENT} run "
                        "does not post it")
        elif gap.day != today:
            rest.append(f"{where}: a {EVENT} run posts only today's items")
        else:
            fix.append(gap)
    return fix, rest


def dispatch(found: list[tuple[Gap, str]], cfg: dict, now: dt.datetime, gh: PublishGh, root: Path,
             sleep=time.sleep) -> int:
    """Dispatch publish.yml at most once for today's daily API gaps. Exit code as in the module docstring."""
    fix, rest = split_gaps(found, cfg, now)
    for line in rest:
        print(f"NOT DISPATCHED: {line}")
    if not fix:
        if rest:
            print(f"dispatch: none of the gaps is one a {EVENT} publish run posts; nothing dispatched")
        return 1 if rest else 0
    names = ", ".join(sorted({g.channel for g in fix}))
    if (root / "PAUSE").exists():
        print(f"dispatch: PAUSE file present; nothing dispatched ({names} still missing)")
        return 1
    at = post_time(cfg, now.astimezone(v.LOCAL_TZ).date()) + DISPATCH_DELAY
    if now < at:
        print(f"dispatch: not before {at:%H:%M} (post_time + {DISPATCH_DELAY.seconds // 60} min); "
              f"{names} still missing, run again at {at:%H:%M}")
        return 1
    local_today = now.astimezone(v.LOCAL_TZ).date()
    day_start = dt.datetime.combine(local_today, dt.time(0, 0), tzinfo=v.LOCAL_TZ)
    try:
        busy = busy_runs(gh.runs(limit=100))
        if busy:
            ids = ", ".join(f"{r.get('databaseId')} ({r.get('status')}) {r.get('url', '')}".strip() for r in busy)
            print(f"dispatch: a {WORKFLOW} run is not finished: {ids}. It skips what is recorded; wait for it "
                  "and run this again")
            return 1
        # Every dispatch since local midnight, however many pull request or scheduled runs came after it.
        dispatched = gh.runs(limit=100, event="workflow_dispatch",
                             created=day_start.astimezone(dt.timezone.utc).date())
        earlier = [r for r in dispatched if (_local(r.get("createdAt")) or now).date() == local_today]
        if earlier:
            r = earlier[0]
            print(f"dispatch: {WORKFLOW} was already dispatched today: {r.get('databaseId')} "
                  f"({r.get('conclusion') or r.get('status')}) {r.get('url', '')}. It may be a daily or a merge "
                  f"dispatch (gh run list does not show inputs). Not dispatched again: read that run first "
                  f"({names} still missing)")
            return 1
        gh.dispatch(EVENT)
    except (GhError, OSError, ValueError) as exc:
        print(f"dispatch: {exc}", file=sys.stderr)
        return 2
    print(f"dispatched {WORKFLOW} -f event={EVENT} for {names}")
    url = None
    try:
        for _ in range(5):
            sleep(3)
            latest = gh.runs(limit=1, event="workflow_dispatch")
            run = latest[0] if latest else {}
            created = _local(run.get("createdAt"))
            if created and created >= now - dt.timedelta(minutes=1):
                url = run.get("url") or str(run.get("databaseId"))
                break
    except (GhError, OSError, ValueError) as exc:
        print(f"dispatched; run not confirmed: {exc}", file=sys.stderr)
    else:
        if url:
            print(f"run: {url}")
        else:
            print(f"dispatched; run not confirmed: not listed yet, see gh run list --workflow {WORKFLOW} -L 1",
                  file=sys.stderr)
    return 1 if rest else 0


def main(argv: list[str] | None = None, now: dt.datetime | None = None, runner=subprocess.run,
         sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=7, help="how many days back, today included")
    ap.add_argument("--state", type=Path, help="a published.json to read instead of the state branch")
    ap.add_argument("--fetch", action="store_true", help="fetch the publish-state branch first")
    ap.add_argument("--today", type=dt.date.fromisoformat, help="act as if it were this day, after the post time")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--dispatch", action="store_true",
                    help=f"dispatch {WORKFLOW} once when today's {EVENT} API channel is missing after post_time + 15 min")
    ap.add_argument("--repo", help="owner/name for --dispatch; default: the origin remote")
    args = ap.parse_args(argv)
    if args.dispatch and args.today:
        print("--dispatch acts on the real clock; drop --today", file=sys.stderr)
        return 2
    if args.today:
        now = dt.datetime.combine(args.today, dt.time(23, 59), tzinfo=v.LOCAL_TZ)
    now = now or dt.datetime.now(dt.timezone.utc)
    state, source = load_state(args.root, args.state, args.fetch)
    lines, found = scan(args.root, state, now, args.days)
    print(f"record: {source}")
    for line in lines:
        print(line)
    for _, line in found:
        print(f"GAP: {line}")
    print(f"{len(lines)} post(s) due in the last {args.days} day(s), {len(found)} missing channel(s)")
    if not args.dispatch:
        return 1 if found else 0
    repo = args.repo or repo_slug(args.root)
    if not repo:
        print("dispatch: no GitHub origin remote; give --repo owner/name", file=sys.stderr)
        return 2
    return dispatch(found, load_config(args.root), now, PublishGh(repo, runner), args.root, sleep)


if __name__ == "__main__":
    sys.exit(main())
