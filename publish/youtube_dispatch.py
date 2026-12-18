"""Dispatch one youtube-upload run by hand, only when it is safe. Prints the command unless --go is given.

    python -m publish.youtube_dispatch --tag yt-rag-en                 # checks, then prints the gh command
    python -m publish.youtube_dispatch --tag yt-rag-en --live --go     # checks, dispatches, waits for the run

Two checks come first, and either one refuses the dispatch (exit 1):

1. No run of a workflow in the ``youtube-upload`` concurrency group (youtube-upload.yml and youtube-metadata.yml
   today, read from .github/workflows) may be queued or in progress. The group keeps only one pending run, so a
   second dispatch cancels the one waiting before it (seen twice: four runs dispatched back to back lost the two
   in the middle).
2. The videos uploaded today plus this batch must stay within the channel's daily upload limit (about ten videos
   a day; the day starts at midnight Pacific time). Uploaded videos are counted from the result.json files that
   today's youtube-upload runs kept as artifacts, plus the ``youtube`` records in published.json on the
   ``publish-state`` branch (post Shorts uploaded by publish.yml), each video once. Videos uploaded outside these
   workflows (by hand in Studio) are not seen. The batch size comes from the manifest.json of its draft release.
   Over the limit, restage the batch with tomorrow's publish times instead (``motion-studio stage-upload``), or
   dispatch after the reset.

With --go the run is dispatched and, unless --no-wait, watched to the end with ``gh run watch``, so the next
dispatch can only start after it. gh runs without GH_TOKEN in its environment, so the stored gh login is used.
Exit codes: 0 dispatched (or the command printed), 1 refused or the run failed, 2 bad arguments or gh error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

from .common import ROOT, paused

WORKFLOW = "youtube-upload.yml"
GROUP = "youtube-upload"
STATE_BRANCH = "publish-state"
DAILY_UPLOADS = 10
BUSY = {"queued", "in_progress", "waiting", "pending", "requested"}
TAG_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def pacific_tz() -> dt.tzinfo:
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/Los_Angeles")
    except Exception:  # noqa: BLE001 - no tz database: standard time is close enough for a count
        return dt.timezone(dt.timedelta(hours=-8))


def pacific_day(now: dt.datetime) -> dt.date:
    """The day YouTube counts uploads in: it resets at midnight Pacific time."""
    return now.astimezone(pacific_tz()).date()


def group_workflows(root: Path = ROOT, group: str = GROUP) -> list[str]:
    """Workflow files whose top-level concurrency group is `group` (the dispatched workflow always included)."""
    found = {WORKFLOW}
    for path in sorted((root / ".github" / "workflows").glob("*.yml")):
        try:
            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        conc = doc.get("concurrency") if isinstance(doc, dict) else None
        name = conc.get("group") if isinstance(conc, dict) else conc
        if name == group:
            found.add(path.name)
    return sorted(found)


def busy_runs(runs: list[dict]) -> list[dict]:
    """Runs of the workflow that are not finished yet."""
    return [r for r in runs if str(r.get("status", "")).lower() in BUSY]


def _parse_time(value) -> dt.datetime | None:
    try:
        when = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else None


def uploaded_ids(results: list[dict], day: dt.date) -> set[str]:
    """Ids of videos uploaded on a Pacific day, from result.json documents."""
    seen = set()
    for res in results:
        for item in (res.get("items") or {}).values():
            if not isinstance(item, dict) or not item.get("video_id"):
                continue
            when = _parse_time(item.get("uploaded_at"))
            if when and pacific_day(when) == day:
                seen.add(str(item["video_id"]))
    return seen


def state_ids(state: dict, day: dt.date) -> set[str]:
    """Ids of videos that published.json records as uploaded on a Pacific day (the youtube channel of posts)."""
    seen = set()
    for channels in state.values():
        rec = channels.get("youtube") if isinstance(channels, dict) else None
        if not isinstance(rec, dict):
            continue
        when = _parse_time(rec.get("at"))
        if when and pacific_day(when) == day:
            seen.add(str(rec.get("id") or rec.get("url") or id(rec)))
    return seen


def uploads_on(results: list[dict], day: dt.date, state: dict | None = None) -> int:
    """Videos uploaded on a Pacific day; the same video in two places counts once."""
    return len(uploaded_ids(results, day) | state_ids(state or {}, day))


def manifest_items(manifest: dict) -> int:
    """Videos in a staged batch (long videos and Shorts alike: each is one upload)."""
    return len([i for i in manifest.get("items") or [] if isinstance(i, dict)])


def gh_env(base: dict | None = None) -> dict:
    env = dict(os.environ if base is None else base)
    env.pop("GH_TOKEN", None)
    env.pop("GITHUB_TOKEN", None)
    return env


def _gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, env=gh_env())


class GhError(Exception):
    pass


class Gh:
    """The few gh calls the checks need. Tests replace it with a fake."""

    def __init__(self, repo: str | None = None, run=_gh):
        self.slug = repo or "{owner}/{repo}"   # gh api fills the placeholders from the current folder
        self.repo = ["--repo", repo] if repo else []
        self.run = run

    def _ok(self, *args: str) -> str:
        proc = self.run(*args, *self.repo)
        if proc.returncode != 0:
            raise GhError(f"gh {' '.join(args[:2])} failed: {(proc.stderr or '').strip()[:300]}")
        return proc.stdout

    def runs(self, since: dt.date | None = None, workflow: str = WORKFLOW) -> list[dict]:
        args = ["run", "list", "--workflow", workflow, "--limit", "50", "--json", "databaseId,status,createdAt,event"]
        if since:
            args += ["--created", f">={since.isoformat()}"]
        return json.loads(self._ok(*args) or "[]")

    def results(self, run_id: int) -> list[dict]:
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run("run", "download", str(run_id), "--dir", tmp, *self.repo)
            if proc.returncode != 0:   # a run without artifacts (dry run, nothing uploaded)
                return []
            out = []
            for path in Path(tmp).rglob("result.json"):
                try:
                    out.append(json.loads(path.read_text(encoding="utf-8")))
                except (OSError, ValueError):
                    continue
            return out

    def state(self) -> dict:
        """published.json on the publish-state branch; {} when it cannot be read (said on stderr)."""
        proc = self.run("api", "-H", "Accept: application/vnd.github.raw+json",
                        f"repos/{self.slug}/contents/published.json?ref={STATE_BRANCH}")
        if proc.returncode != 0:
            print(f"warning: cannot read published.json on {STATE_BRANCH}; post Shorts are not counted", file=sys.stderr)
            return {}
        try:
            return json.loads(proc.stdout or "{}")
        except ValueError:
            return {}

    def manifest(self, tag: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            self._ok("release", "download", tag, "--pattern", "manifest.json", "--dir", tmp)
            return json.loads((Path(tmp) / "manifest.json").read_text(encoding="utf-8"))

    def dispatch(self, fields: list[str]) -> None:
        self._ok("workflow", "run", WORKFLOW, *fields)

    def watch(self, run_id: int) -> int:
        return self.run("run", "watch", str(run_id), "--exit-status", *self.repo).returncode


def check(gh: Gh, tag: str | None, now: dt.datetime, limit: int = DAILY_UPLOADS,
          workflows: list[str] | None = None) -> list[str]:
    """Reasons to refuse the dispatch; empty when it is safe."""
    reasons = []
    for workflow in workflows or [WORKFLOW]:
        busy = busy_runs(gh.runs(workflow=workflow))
        if busy:
            ids = ", ".join(f"{r.get('databaseId')} ({r.get('status')})" for r in busy)
            reasons.append(f"a {workflow} run is not finished: {ids}. It shares the concurrency group {GROUP}; wait "
                           "for it (gh run watch) and dispatch then, since a second pending run cancels the first")
    day = pacific_day(now)
    since = day - dt.timedelta(days=1)   # created dates are UTC; the Pacific day starts 8 h later
    results = [res for r in gh.runs(since) for res in gh.results(int(r["databaseId"]))]
    done = uploads_on(results, day, gh.state())
    batch = manifest_items(gh.manifest(tag)) if tag else 0
    print(f"uploads on {day} (Pacific): {done} done, {batch} in this batch, limit {limit}")
    if done + batch > limit:
        reasons.append(f"{done} video(s) uploaded today + {batch} in {tag} > {limit}: restage the batch with "
                       "tomorrow's publish times, or dispatch after midnight Pacific time")
    return reasons


def fields(tag: str | None, publish_at: str | None, live: bool) -> list[str]:
    out = []
    if tag:
        out += ["-f", f"tag={tag}"]
    if publish_at:
        out += ["-f", f"publish_at={publish_at}"]
    out += ["-f", f"live={'true' if live else 'false'}"]
    return out


def newest_dispatch(gh: Gh, after: dt.datetime) -> int | None:
    for r in gh.runs():
        when = _parse_time(r.get("createdAt"))
        if r.get("event") == "workflow_dispatch" and when and when >= after - dt.timedelta(seconds=30):
            return int(r["databaseId"])
    return None


def main(argv: list[str] | None = None, gh: Gh | None = None, now: dt.datetime | None = None,
         root: Path = ROOT, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", help="one staged draft release (yt-<job>-<lang>); empty = the whole queue")
    ap.add_argument("--publish-at", help="move the batch so its earliest item goes public then (needs --tag)")
    ap.add_argument("--live", action="store_true", help="the run uploads for real (otherwise the run is a dry run)")
    ap.add_argument("--go", action="store_true", help="really dispatch; without it the command is only printed")
    ap.add_argument("--no-wait", action="store_true", help="with --go: do not watch the run to its end")
    ap.add_argument("--daily-limit", type=int, default=DAILY_UPLOADS)
    ap.add_argument("--repo", help="owner/name; default: the repository of the current folder")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if args.tag and not TAG_RE.fullmatch(args.tag):
        print("--tag must be letters, digits, '.', '_' or '-'", file=sys.stderr)
        return 2
    if args.publish_at and not args.tag:
        print("--publish-at moves one batch; give --tag too", file=sys.stderr)
        return 2
    if paused(root):
        print("PAUSE file present: nothing is dispatched.")
        return 1
    gh = gh or Gh(args.repo)
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        reasons = check(gh, args.tag, now, args.daily_limit, group_workflows(root))
    except (GhError, ValueError, KeyError) as exc:
        print(f"cannot check: {exc}", file=sys.stderr)
        return 2
    if reasons:
        for reason in reasons:
            print(f"REFUSED: {reason}")
        return 1
    flds = fields(args.tag, args.publish_at, args.live)
    if not args.go:
        print("checks passed; would run: gh workflow run " + " ".join([WORKFLOW, *flds]))
        return 0
    try:
        gh.dispatch(flds)
    except GhError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"dispatched {WORKFLOW} {' '.join(flds)}")
    if args.no_wait:
        return 0
    for _ in range(10):
        sleep(3)
        run_id = newest_dispatch(gh, now)
        if run_id:
            return 0 if gh.watch(run_id) == 0 else 1
    print("the dispatched run did not show up; check it with gh run list before the next dispatch", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
