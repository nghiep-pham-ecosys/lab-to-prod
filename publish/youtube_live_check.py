"""Read every uploaded item of a batch back from YouTube and fail when it is not what was staged. Read-only.

The youtube-upload workflow runs it after ``publish.youtube_release``, while the draft release and its files are
still there:

    python -m publish.youtube_live_check --assets DIR --tag TAG [--summary FILE]

It reads manifest.json and result.json in DIR, calls ``videos.list`` (50 ids a call) and ``playlistItems.list`` (50
items a page), 1 unit each, and writes the ``live_check`` block below into result.json. It never changes YouTube.

Checks per uploaded item (names as in the log and in result.json):

- ``found``: videos.list returns the video.
- ``schedule``: before its publish time the video is private with that publishAt; after it, public. YouTube gets
  ``PUBLISH_GRACE`` to flip it. The time is the one the upload sent (``publish_at`` in result.json): the manifest's,
  moved by --publish-at when the batch was moved.
- ``title``: a Short's title ends with #Shorts and is not a chapter name of the batch's long video or a word such as
  "Intro"; a long video's title is not such a word and has no #Shorts.
- ``description``: a long video has the parts of the channel template (``long_parts``); a Short has a "Full video:"
  and a "Tiếng Việt:" line.
- ``staged_title``, ``staged_description``: the live text is the staged text. A difference is a ``warning`` when the
  live text keeps the rule above (it was improved on YouTube), else failed. A text that matched once is not compared again
  (``matched`` in the block keeps that), so it stays ok. Left out when the staged text itself breaks the rule.
- ``playlist``: the video is in the playlist it was added to.
- ``thumbnail``: a long video staged with a thumbnail has a custom one: ``contentDetails.hasCustomThumbnail``.

A step the upload still has to do (stopped at a daily limit, or a thumbnail with tries left) is ``waiting``, not failed.
Right after an insert the API may lag, so a failed read is repeated after ``RETRY_WAITS`` seconds, unless the check
before it (the block already in result.json) failed in the same checks: then one read is enough.

Docs read 24 Dec 2026:
  https://developers.google.com/youtube/data/reference/rest/v3/videos
  https://developers.google.com/youtube/data/reference/rest/v3/videos/list
  https://developers.google.com/youtube/data/reference/rest/v3/playlistItems/list
- contentDetails.hasCustomThumbnail: "Indicates whether the video uploader has provided a custom thumbnail image for
  the video. This property is only visible to the video uploader." When the answer has no such field, the check is
  ``unknown`` if thumbnails.set had succeeded (shown, not failed), else failed.
- status.publishAt can be set only while the video is private and was never published.
- Both list methods accept the youtube.force-ssl scope, which the refresh token already has.

The block in result.json (``motion-studio finish-upload`` may copy it as it is)::

    "live_check": {"version": 1, "status": "failed", "checked_at": "2026-12-24T08:20:00+00:00", "attempts": 4,
                   "items": {"rag.en": {"video_id": "...", "status": "failed",
                                        "checks": {"found": "ok", "schedule": "failed", "playlist": "ok", ...},
                                        "problems": ["schedule: ..."], "warnings": []}},
                   "matched": {"rag.en": ["staged_description", "staged_title"]}}

``status``: passed, failed, waiting (nothing failed, some item or step is not done yet) or not_checked (the calls did
not get through; ``error`` says why). An item has passed, failed or waiting; a check has ok, warning, failed, waiting or unknown.
The check never changes ``complete``: true with a failed check means every item is uploaded and one is not right.
Exit codes: 0 passed or waiting, 1 failed or not checked, 3 not checked because of a daily limit or the PAUSE file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import time
import unicodedata
from pathlib import Path

from .common import ROOT, Context, PublishError, default_env, load_config, paused
from .youtube import API, LIST_UNITS, DailyLimit, access_token, yt_check
from .youtube_release import (LIMIT_EXIT, in_playlist, load_manifest, load_result, parse_time, save, spend,
                              thumbnail_waits)

VERSION = 1
LIST_BATCH = 50                             # ids per videos.list call, items per playlistItems.list page
MAX_PAGES = 100                             # 5,000 items: more than a YouTube playlist holds (verify)
RETRY_WAITS = (10, 20, 40)                  # seconds before the 2nd, 3rd and 4th read
PUBLISH_GRACE = dt.timedelta(minutes=15)    # how late YouTube may make a scheduled video public
STAGED = ("staged_title", "staged_description")
HEADINGS = ("In this video", "Tiếng Việt", "Chapters", "Links", "Sources", "Credits")
GENERIC_TITLES = ("intro", "introduction", "recap", "outro", "summary", "welcome")  # as motion-studio ytcopy
SHORTS_TAG_RE = re.compile(r"\s*#shorts\s*$", re.I)
CHAPTER_RE = re.compile(r"(\d+(?::\d\d){1,2})\s+(\S.*)")


# ---------------------------------------------------------------- the text rules

def clean(text: object) -> str:
    """Text as it is compared: one Unicode form, no spaces at line ends or around the whole."""
    lines = unicodedata.normalize("NFC", str(text or "")).splitlines()
    return "\n".join(line.rstrip() for line in lines).strip()


def sections(description: str) -> dict[str, list[str]]:
    """Non-empty lines under each template heading; the lines before the first heading are under ``""``."""
    out: dict[str, list[str]] = {"": []}
    head = ""
    for line in clean(description).splitlines():
        if line in HEADINGS:
            head = line
            out.setdefault(head, [])
        elif line.startswith("Playlist:"):
            head = "Playlist"
            out[head] = [line.removeprefix("Playlist:").strip()]
        elif line.strip():
            out[head].append(line.strip())
    return out


def chapter_marks(description: str) -> list[tuple[str, str]]:
    found = (CHAPTER_RE.fullmatch(line) for line in sections(description).get("Chapters", []))
    return [(m.group(1), m.group(2)) for m in found if m]


def long_parts(title: str, description: str, playlist: bool) -> list[str]:
    """Parts of the channel template that a long video's description lacks."""
    got = sections(description)
    missing = []
    if not got[""] or got[""][0] == clean(title):
        missing.append("the hook")
    missing += [name for name in ("In this video", "Tiếng Việt") if not got.get(name)]
    marks = chapter_marks(description)
    if not marks or marks[0][0] not in ("0:00", "00:00"):
        missing.append("Chapters from 0:00")
    if not got.get("Links") and not got.get("Sources"):
        missing.append("Links or Sources")
    if not got.get("Credits"):
        missing.append("Credits")
    if playlist and not any(got.get("Playlist", [])):
        missing.append("the Playlist line")
    return missing


def short_parts(description: str) -> list[str]:
    lines = clean(description).splitlines()
    return [f"the {label} line" for label in ("Full video:", "Tiếng Việt:")
            if not any(line.startswith(label) and line.removeprefix(label).strip() for line in lines)]


def description_problem(it: dict, title: str, description: str) -> str | None:
    missing = short_parts(description) if it["kind"] == "short" else \
        long_parts(title, description, bool(it.get("playlist")))
    return f"lacks {', '.join(missing)}" if missing else None


def title_problem(kind: str, title: str, chapters: set[str]) -> str | None:
    title = clean(title)
    head = SHORTS_TAG_RE.sub("", title)
    name = head.strip(" .:!").casefold()
    if kind == "short" and head == title:
        return "does not end with #Shorts"
    if kind == "video" and "#shorts" in title.casefold():
        return "a long video's title has #Shorts"
    if not name or name in GENERIC_TITLES:
        return "says nothing about the video"
    if kind == "short" and name in chapters:
        return "is only a chapter name of the long video"
    return None


def batch_chapters(items: list[dict]) -> set[str]:
    """Chapter names of the batch's long videos, as ``title_problem`` compares them."""
    return {name.strip(" .:!").casefold() for it in items if it["kind"] == "video"
            for _, name in chapter_marks(it["description"])}


# ---------------------------------------------------------------- one item

def schedule_problem(status: dict, when: dt.datetime, now: dt.datetime) -> str | None:
    privacy, raw = status.get("privacyStatus"), status.get("publishAt")
    try:
        same = raw is not None and parse_time(raw, "publishAt") == when
    except PublishError:
        same = False
    seen = f"it is {privacy} with publishAt {raw or 'not set'}"
    if privacy == "public" and now >= when and (raw is None or same):
        return None
    if privacy == "private" and same and now < when + PUBLISH_GRACE:
        return None
    if now < when:
        return f"expected private with publishAt {when.isoformat()}, {seen}"
    return f"expected public since {when.isoformat()}, {seen}"


def check_item(it: dict, done: dict, live: dict | None, members: dict[str, set[str]], chapters: set[str],
               now: dt.datetime, matched: set[str]) -> dict:
    """Compare one uploaded item with what YouTube returned for it (``live``: the video resource, None if missing).
    ``matched`` names the staged texts that an earlier read found on YouTube."""
    checks: dict[str, str] = {}
    problems: list[str] = []
    warnings: list[str] = []

    def note(name: str, problem: str | None) -> None:
        checks[name] = "failed" if problem else "ok"
        if problem:
            problems.append(f"{name}: {problem}")

    def compare(field: str, text: str) -> None:
        name = f"staged_{field}"
        if name in matched or clean(text) == clean(it[field]):
            checks[name] = "ok"
        elif checks[field] == "ok":
            checks[name] = "warning"
            warnings.append(f"{name}: the {field} on YouTube keeps the rules but differs from the staged one")
        else:
            note(name, f"differs from the staged {field}")

    note("found", None if live is not None else "videos.list does not return the video")
    if live is not None:
        snippet = live.get("snippet") or {}
        title, description = snippet.get("title", ""), snippet.get("description", "")
        note("schedule", schedule_problem(live.get("status") or {},
                                          parse_time(done.get("publish_at") or it["publish_at"], it["key"]), now))
        note("title", title_problem(it["kind"], title, chapters))
        if not title_problem(it["kind"], it["title"], chapters):
            compare("title", title)
        note("description", description_problem(it, title, description))
        if not description_problem(it, it["title"], it["description"]):
            compare("description", description)
        if it.get("thumbnail"):
            custom = (live.get("contentDetails") or {}).get("hasCustomThumbnail")
            was_set = (done.get("thumbnail") or {}).get("set") is True
            if custom is not True and thumbnail_waits(it, done):
                checks["thumbnail"] = "waiting"
            elif custom is None and was_set:
                checks["thumbnail"] = "unknown"
            else:
                note("thumbnail", None if custom is True else "no custom thumbnail"
                     + ("" if was_set else "; every try was refused, set it in YouTube Studio"))
        if it.get("playlist"):
            if in_playlist(it, done):
                there = done["video_id"] in members.get(done["playlist"].get("id"), set())
                note("playlist", None if there else "the video is not in its playlist")
            else:
                checks["playlist"] = "waiting"
    if done.get("captions_pending"):
        checks["captions"] = "waiting"
    status = "failed" if problems else "waiting" if "waiting" in checks.values() else "passed"
    return {"video_id": done["video_id"], "status": status, "checks": checks, "problems": problems,
            "warnings": warnings}


# ---------------------------------------------------------------- the reads

def read_videos(ctx: Context, ids: list[str], result: dict, auth: dict) -> dict[str, dict]:
    out = {}
    for i in range(0, len(ids), LIST_BATCH):
        spend(ctx, result, "videos_list", "videos.list", LIST_UNITS)
        page = yt_check(ctx.http.get(f"{API}/videos", params={"part": "snippet,status,contentDetails",
                                                              "id": ",".join(ids[i:i + LIST_BATCH])}, headers=auth),
                        "YouTube videos.list").json()
        out.update({v["id"]: v for v in page.get("items") or [] if isinstance(v, dict) and v.get("id")})
    return out


def read_members(ctx: Context, playlist_id: str, wanted: set[str], result: dict, auth: dict) -> set[str]:
    """Which of the ``wanted`` videos are in the playlist; reads pages until all are found. A playlist that is gone
    holds none."""
    found: set[str] = set()
    token = None
    for _ in range(MAX_PAGES):
        params = {"part": "contentDetails", "playlistId": playlist_id, "maxResults": LIST_BATCH}
        if token:
            params["pageToken"] = token
        spend(ctx, result, "playlist_items_list", "playlistItems.list", LIST_UNITS)
        resp = ctx.http.get(f"{API}/playlistItems", params=params, headers=auth)
        if resp.status_code == 404:
            return set()
        page = yt_check(resp, "YouTube playlistItems.list").json()
        found |= {(i.get("contentDetails") or {}).get("videoId") for i in page.get("items") or []} & wanted
        token = page.get("nextPageToken")
        if found == wanted or not token:
            return found
    raise PublishError(f"playlistItems.list gave more than {MAX_PAGES} pages; refusing to guess")


def read_back(ctx: Context, items: list[dict], result: dict, chapters: set[str], auth: dict,
              now: dt.datetime, matched: dict[str, set[str]]) -> dict[str, dict]:
    """One read of the uploaded ``items`` and the outcome of each, by key."""
    videos = read_videos(ctx, [result["items"][it["key"]]["video_id"] for it in items], result, auth)
    wanted: dict[str, set[str]] = {}
    for it in items:
        done = result["items"][it["key"]]
        if it.get("playlist") and in_playlist(it, done) and done["playlist"].get("id"):
            wanted.setdefault(done["playlist"]["id"], set()).add(done["video_id"])
    members = {pid: read_members(ctx, pid, ids, result, auth) for pid, ids in wanted.items()}
    out = {}
    for it in items:
        done = result["items"][it["key"]]
        out[it["key"]] = check_item(it, done, videos.get(done["video_id"]), members, chapters, now,
                                    matched.get(it["key"], set()))
    return out


def may_settle(outcome: dict) -> bool:
    """A failure that a later read can clear. A staged text that breaks a rule stays as it is."""
    return any(state == "failed" and name not in ("title", "description") for name, state in outcome["checks"].items())


def failures(outcomes: dict[str, dict]) -> set[tuple[str, str, str]]:
    """(item key, video id, check) of every failed check."""
    return {(key, got["video_id"], name) for key, got in outcomes.items()
            for name, state in got["checks"].items() if state == "failed"}


# ---------------------------------------------------------------- the run

def summary_table(items: list[dict], block: dict) -> str:
    rows = [f"Result: **{block['status']}** ({block['attempts']} read(s)).", "",
            "| item | video | result | failed | other notes |", "| --- | --- | --- | --- | --- |"]
    for it in items:
        got = block["items"].get(it["key"])
        if not got:
            rows.append(f"| {it['key']} | - | not checked | - | - |")
            continue
        failed = [name for name, state in got["checks"].items() if state == "failed"]
        open_ = [f"{name} ({state})" for name, state in got["checks"].items() if state not in ("ok", "failed")]
        rows.append(f"| {it['key']} | {got['video_id']} | {got['status']} | {', '.join(failed) or '-'} "
                    f"| {', '.join(open_) or '-'} |")
    rows.append("")
    rows += [f"- {key} ({got['video_id']}): {problem}" for key, got in block["items"].items()
             for problem in got["problems"] + got["warnings"]]
    if block.get("error"):
        rows.append(f"The check did not get through: {block['error']}")
    if block["status"] in ("failed", "not_checked"):
        rows.append("The draft release stays, so the next run checks again; videos that are up are not uploaded again. "
                    "Correct the video on YouTube, or delete the draft release to end the checks.")
    return "\n".join(rows) + "\n"


def run(ctx: Context, assets: Path, tag: str, summary: Path | None = None, wait=time.sleep, clock=None) -> int:
    """Check the batch, write ``live_check`` into result.json and return the exit code (see the module docstring).
    ``wait`` and ``clock`` are the sleep between reads and the current time (tests pass stubs)."""
    clock = clock or (lambda: ctx.now)
    if paused(ctx.root):
        ctx.say("PAUSE file present: nothing is checked.")
        return LIMIT_EXIT
    path = assets / "result.json"
    try:
        manifest = load_manifest(assets, tag)
        result = load_result(path, manifest)
    except PublishError as exc:
        ctx.say(f"FAIL live check: {exc}")
        return 1
    items = manifest["items"]
    up = [it for it in items if (result["items"].get(it["key"]) or {}).get("video_id")]
    ctx.say(f"LIVE CHECK: {len(up)} of {len(items)} item(s) of {tag} are uploaded")
    before = result.get("live_check") or {}
    known = failures(before.get("items") or {})
    matched = {key: set(names) for key, names in (before.get("matched") or {}).items()}
    outcomes: dict[str, dict] = {}
    chapters, auth, error, limited, attempts = batch_chapters(items), None, None, False, 0
    for pause in (0, *RETRY_WAITS) if up else ():
        if pause:
            ctx.say(f"  reading again in {pause} s")
            wait(pause)
        attempts += 1
        try:
            auth = auth or {"Authorization": f"Bearer {access_token(ctx)}"}
            outcomes = read_back(ctx, up, result, chapters, auth, clock(), matched)
            error = None
            for key, got in outcomes.items():
                matched.setdefault(key, set()).update(n for n in STAGED if got["checks"].get(n) == "ok")
        except DailyLimit as exc:
            error, limited = str(exc)[:200], True
            break
        except (PublishError, OSError, KeyError, ValueError) as exc:
            error = " ".join(str(exc).split())[:200]
            continue
        if not any(may_settle(got) for got in outcomes.values()) or failures(outcomes) <= known:
            break
    states = {got["status"] for got in outcomes.values()}
    # an error in a later read does not hide what an earlier read found
    status = "failed" if "failed" in states else "not_checked" if error else \
        "waiting" if "waiting" in states or len(up) < len(items) else "passed"
    block = {"version": VERSION, "status": status,
             "checked_at": clock().astimezone(dt.timezone.utc).isoformat(timespec="seconds"), "attempts": attempts,
             "items": outcomes, "matched": {key: sorted(names) for key, names in matched.items() if names}}
    if error:
        block["error"] = error
    result["live_check"] = block
    save(path, result)
    table = summary_table(items, block)
    ctx.say(table)
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"\n### Live check {tag}\n\n{table}\n")
    if status == "not_checked" and limited:
        return LIMIT_EXIT
    return 1 if status in ("failed", "not_checked") else 0


def main(argv: list[str] | None = None) -> int:
    import requests

    from .run import _with_timeout

    ap = argparse.ArgumentParser(description="Read an uploaded batch back from YouTube and compare it (read-only)")
    ap.add_argument("--assets", type=Path, required=True, help="folder with manifest.json, result.json and the assets")
    ap.add_argument("--tag", required=True, help="tag of the draft release; must match manifest.json")
    ap.add_argument("--summary", type=Path, help="append a markdown summary here (the job summary in Actions)")
    args = ap.parse_args(argv)
    session = requests.Session()
    session.request = _with_timeout(session.request)
    ctx = Context(ROOT, load_config(ROOT), default_env(), session, dt.datetime.now(dt.timezone.utc))
    return run(ctx, args.assets, args.tag, args.summary, clock=lambda: dt.datetime.now(dt.timezone.utc))


if __name__ == "__main__":
    sys.exit(main())
