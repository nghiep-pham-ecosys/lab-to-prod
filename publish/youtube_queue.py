"""Pick the staged YouTube batches that the daily youtube-upload run drains, oldest first.

``motion-studio stage-upload`` stages each batch as a DRAFT release tagged ``yt-<job>-<lang>`` and uploads
``manifest.json`` last, so a draft without it is still being staged and waits. The workflow lists the releases with
GITHUB_TOKEN (drafts are listed only for push access) and runs:

    gh api --paginate "repos/$GITHUB_REPOSITORY/releases" > releases.json
    python -m publish.youtube_queue --releases releases.json

It prints one tag per line: draft releases whose tag starts with ``yt-``, that hold ``manifest.json``, oldest first
(``created_at``, then tag). A batch whose upload has started (``result.json`` on the release) is picked again, so the
next run continues it; so is a complete batch whose live check (youtube_live_check) has not passed: nothing is uploaded
again, only the check runs.

Stale batches: when nothing is left to do for a batch except items whose publish time has passed, no run can finish it
(no back-posting). In the workflow (``GITHUB_REPOSITORY`` is set) such a batch is left out, so the run stays green. It
is reported once, as a warning and in the job summary. A live run (``LIVE=true``) then puts a small asset
``stale-<hash>.json`` on the draft; while its hash fits, later runs leave the batch out with only a log line. The hash
covers the ids of the manifest.json and result.json assets and the items that are not uploaded, so staging again or a
run by hand in between counts as a new state. The mark is not in result.json, because ``motion-studio stage-upload`` refuses a draft that
holds one. When the check cannot read a batch, the batch is picked. A run with a tag does not come here, so
youtube_release still fails on a stale batch started by hand. With a ``PAUSE`` file at the repository root it prints nothing and says why on stderr.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from .common import ROOT, PublishError, paused
from .youtube_release import load_result, parse_time, settled

TAG_RE = re.compile(r"yt-[A-Za-z0-9][A-Za-z0-9._-]*")
MANIFEST = "manifest.json"
RESULT = "result.json"


def read_releases(text: str) -> list[dict]:
    """Releases from the GitHub API output: one JSON array, or several (``gh api --paginate`` prints one per page)."""
    decoder, pos, out = json.JSONDecoder(), 0, []
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            return out
        value, pos = decoder.raw_decode(text, pos)
        for rel in value if isinstance(value, list) else [value]:
            if isinstance(rel, dict):
                out.append(rel)


def staged(releases: list[dict]) -> list[str]:
    """Tags of the staged batches, oldest first. Published releases, other tags and half-staged drafts are left out."""
    picked = {}
    for rel in releases:
        if not isinstance(rel, dict):
            continue
        tag = rel.get("tag_name")
        if rel.get("draft") is not True or not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
            continue
        names = {a.get("name") for a in rel.get("assets") or []
                 if isinstance(a, dict) and a.get("state", "uploaded") == "uploaded"}
        if MANIFEST not in names:
            continue
        created = str(rel.get("created_at") or "")
        picked[tag] = min(picked.get(tag, created), created)  # two drafts with one tag: the older one counts
    return sorted(picked, key=lambda tag: (picked[tag], tag))


def _gh(*args: str) -> str:
    """Output of one gh call. Tests replace it with a fake."""
    return subprocess.run(["gh", *args], capture_output=True, encoding="utf-8", check=True, timeout=120).stdout


def stale_items(manifest: dict, result: dict, now: dt.datetime) -> list[str]:
    """Keys of the items that missed their publish time, when they are all that is left of the batch; else none.

    Every item must be past its time (an uploaded one: the time it was uploaded with). An uploaded item with a step
    left, or a live check that failed or did not run, keeps the batch in the queue."""
    missed, uploaded = [], False
    for it in manifest["items"]:
        done = result["items"].get(it["key"]) or {}
        up = bool(done.get("video_id"))
        if parse_time((done.get("publish_at") if up else None) or it["publish_at"], it["key"]) > now:
            return []
        if not up:
            missed.append(it["key"])
        elif not settled(it, done):
            return []
        uploaded = uploaded or up
    if uploaded and (result.get("live_check") or {}).get("status") not in ("passed", "waiting"):
        return []
    return missed


def check_stale(rel: dict, repo: str, now: dt.datetime, gh=_gh) -> tuple[list[str], bool, str]:
    """``stale_items`` of a staged draft release, whether any item is uploaded, and the name of the asset that marks
    this state as reported."""
    tag = rel["tag_name"]
    if any(a["name"] == RESULT and a.get("state", "uploaded") != "uploaded" for a in rel["assets"]):
        raise PublishError(f"{RESULT} is only partly on the draft")  # its video ids are unknown
    ids = {a["name"]: a["id"] for a in rel["assets"] if a.get("state", "uploaded") == "uploaded"}
    with tempfile.TemporaryDirectory() as tmp:
        for name in (MANIFEST, RESULT):
            if name in ids:
                text = gh("api", "-H", "Accept: application/octet-stream", f"repos/{repo}/releases/assets/{ids[name]}")
                (Path(tmp) / name).write_text(text, encoding="utf-8")
        manifest = json.loads((Path(tmp) / MANIFEST).read_text(encoding="utf-8"))
        if manifest["tag"] != tag:
            raise PublishError(f"{MANIFEST} is for {manifest['tag']!r}")
        result = load_result(Path(tmp) / RESULT, manifest)
        missed = stale_items(manifest, result, now)
        started = any((done or {}).get("video_id") for done in result["items"].values())
    state = json.dumps([ids[MANIFEST], ids.get(RESULT), sorted(missed)])
    return missed, started, f"stale-{hashlib.sha256(state.encode()).hexdigest()[:12]}.json"


def put_mark(tag: str, name: str, missed: list[str], repo: str, now: dt.datetime, gh=_gh) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(json.dumps({"reported_at": now.isoformat(timespec="seconds"), "items": missed}) + "\n",
                        encoding="utf-8")
        gh("release", "upload", tag, str(path), "--clobber", "--repo", repo)


def drop_stale(tags: list[str], releases: list[dict], repo: str, now: dt.datetime, live: bool,
               summary: str | None = None, gh=_gh) -> list[str]:
    """``tags`` without the stale batches. A stale batch is reported unless its mark is there; ``live`` sets the mark."""
    keep = []
    for tag in tags:
        rels = [r for r in releases if isinstance(r, dict) and r.get("tag_name") == tag and r.get("draft") is True]
        try:
            if len(rels) != 1:
                raise PublishError(f"{len(rels)} drafts have this tag")
            missed, started, mark = check_stale(rels[0], repo, now, gh)
        except Exception as exc:  # noqa: BLE001 - never lose a batch here: the upload step reports what is wrong
            print(f"{tag}: cannot tell whether it is stale ({' '.join(str(exc).split())[:200]}); picked",
                  file=sys.stderr)
            missed, started, mark = [], False, ""
        if not missed:
            keep.append(tag)
            continue
        if any(a["name"] == mark and a.get("state", "uploaded") == "uploaded" for a in rels[0]["assets"]):
            print(f"{tag}: stale, reported by an earlier run; left out", file=sys.stderr)
            continue
        fix = ("Some items are already uploaded: run it by hand with a new publish_at. Do not delete the draft and stage "
               "the batch again: the video ids would be lost and those items would go up twice." if started else
               "Run it by hand with a new publish_at, stage it again, or delete its draft.")
        msg = (f"{tag} is stale and is left out of the queue: the publish time of {', '.join(missed)} has passed and "
               f"nothing is posted late. {fix}")
        print(f"::warning::{msg}", file=sys.stderr)  # stdout holds only tags
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"Stale batch: {msg}\n\n")
        if live:
            try:
                put_mark(tag, mark, missed, repo, now, gh)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"{tag}: the mark could not be kept ({exc}); the next run reports it again", file=sys.stderr)
    return keep


def main(argv: list[str] | None = None, root: Path = ROOT, now: dt.datetime | None = None, gh=_gh) -> int:
    ap = argparse.ArgumentParser(description="Print the tags of the staged YouTube batches, oldest first")
    ap.add_argument("--releases", type=Path, required=True, help="output of gh api --paginate repos/<repo>/releases")
    args = ap.parse_args(argv)
    if paused(root):
        print("PAUSE file present: no batch is picked.", file=sys.stderr)
        return 0
    try:
        releases = read_releases(args.releases.read_text(encoding="utf-8"))
        tags = staged(releases)
    except (OSError, ValueError) as exc:
        print(f"cannot read {args.releases}: {exc}", file=sys.stderr)
        return 1
    repo = os.environ.get("GITHUB_REPOSITORY")
    if repo:  # in the workflow; elsewhere only the listing is read and nothing is called
        tags = drop_stale(tags, releases, repo, now or dt.datetime.now(dt.timezone.utc),
                          os.environ.get("LIVE") == "true", os.environ.get("GITHUB_STEP_SUMMARY"), gh)
    for tag in tags:
        print(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
