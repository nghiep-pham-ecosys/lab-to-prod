"""Upload a video batch staged on a draft GitHub release to YouTube, as private videos with publishAt.

nghiep-motion-studio stages each finished video (and its Shorts) as assets of a DRAFT release of this repository:
the mp4s, their SRTs and manifest.json. Draft releases and their assets are visible only to people with push access.
The youtube-upload workflow downloads the assets with GITHUB_TOKEN into one folder and runs:

    python -m publish.youtube_release --assets DIR --tag TAG [--publish-at ISO] [--live]

- Dry run unless --live: the manifest and the files are checked and the plan is printed; nothing is called.
- Live: each item not yet in result.json is uploaded as private with publishAt (YouTube makes it public then),
  then its SRT goes up as captions. result.json is written after every call that changes it, so a re-run skips
  what is already up. The exit code is 0 only when every item is uploaded (``complete: true``); the workflow
  deletes the draft release only then.
- Daily limit: when YouTube answers uploadLimitExceeded (the channel's uploads) or quotaExceeded (the project's
  units), the run stops calling at once. Nothing counts as failed: the exit code is 3 (``LIMIT_EXIT``), the step
  output gets ``limit=true``, and the next run continues where this one stopped. Captions stopped by the limit are
  kept as ``captions_pending`` and added by the next run; a playlist step stopped by it is retried like a failed one.
- --publish-at moves the whole batch so that its earliest item goes out at that time, keeping the spacing.
- A publish time in the past is refused for that item (no back-posting).
- An item with ``playlist`` lands in that playlist: found by exact title among the channel's own playlists
  (playlists.list, mine=true, every page), created when missing (playlists.insert), then the video is added
  (playlistItems.insert) unless playlistItems.list says it is already there. The playlist id is kept in
  result.json, so a re-run neither creates a second playlist nor adds the video twice. When playlistItems.insert
  answers HTTP 409 (seen on the first insert into a playlist made seconds before), one playlistItems.list asks
  whether the video is there anyway; if it is not, the run waits a few seconds and inserts once more. A failed
  playlist step leaves the batch incomplete; the re-run retries only that step. Items without ``playlist`` skip all
  of this.
- An item with ``thumbnail`` (long videos only) gets that asset as its custom thumbnail after the upload, as its last
  step (thumbnails.set). A refused thumbnail is not a failure: the batch stays ``complete`` and the run green, and the
  refusal is in result.json and the summary. The step output is then ``complete=false``, so the workflow keeps the
  draft release and the next run tries only the thumbnail again, ``MAX_THUMBNAIL_TRIES`` times in all; after that the
  summary asks for it to be set in Studio (the live check fails until it is). A daily limit does not use up a try.
- Quota is logged per call (see youtube.py) and totalled in result.json.
- The PAUSE file at the repository root stops the run before any call.

manifest.json (written by ``motion-studio stage-upload``)::

    {"version": 1, "tag": "yt-rag-en", "job": "rag",
     "items": [{"key": "rag.en", "kind": "video", "path": "rag.en.mp4", "video": "rag.en.mp4",
                "captions": "rag.en.srt", "title": "...", "description": "...", "tags": ["rag"],
                "language": "en", "publish_at": "2026-12-01T19:00:00+07:00", "synthetic_media": false,
                "playlist": {"title": "...", "description": "...", "privacy": "public"},
                "thumbnail": "rag.en.thumb.png"}]}

``playlist`` is optional; ``description`` defaults to "" and ``privacy`` (public, unlisted or private) to public.
``thumbnail`` is optional: a PNG or JPEG asset of at most 2 MiB; without it YouTube picks a frame.
``synthetic_media`` is optional and, when present, a boolean; it is passed through as YouTube's altered or synthetic
content flag (``containsSyntheticMedia``) and defaults to ``false``. The videos carry no AI label (decided 2026-12-23):
YouTube does not ask creators to disclose their own cloned voice or clearly unrealistic animation (YouTube Help answer
14328491, read 2026-12-23). AI-generated music still needs the flag, so such a video sets ``true``.

result.json (read by ``motion-studio finish-upload``)::

    {"version": 1, "tag": "yt-rag-en", "job": "rag", "complete": true,
     "items": {"rag.en": {"path": "rag.en.mp4", "video_id": "...", "url": "...", "publish_at": "...Z",
                          "captions": true, "uploaded_at": "...",
                          "playlist": {"id": "PL...", "title": "...", "added": true},
                          "thumbnail": {"file": "rag.en.thumb.png", "set": true, "tries": 1}}},
     "playlists": {"<title>": "PL..."},
     "quota": {"videos_insert": 1, "captions_insert": 1, "playlists_list": 1, "playlists_insert": 0,
               "playlist_items_list": 1, "playlist_items_insert": 1, "units": 452}}

``publish.youtube_live_check`` adds a ``live_check`` block and its calls in ``quota``.
A refused thumbnail has ``"set": false`` and an ``error``; ``quota.thumbnails_set`` is there once one was tried.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path, PurePosixPath

from .common import ROOT, Context, PublishError, default_env, load_config, paused
from .youtube import (CAPTIONS_UNITS, DAILY_UNITS, LIST_UNITS, MAX_THUMBNAIL_BYTES, PLAYLIST_INSERT_UNITS,
                      THUMBNAIL_UNITS, UPLOADS_PER_DAY, DailyLimit, access_token, add_to_playlist, create_playlist,
                      image_type, insert_captions, playlist_has_video, playlist_pages, set_thumbnail, upload_video)

VERSION = 1
LIMIT_EXIT = 3  # stopped at a daily limit, nothing failed: the next run continues
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
LANG_RE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})?")
KINDS = ("video", "short")
MAX_TITLE = 100            # characters (videos resource, snippet.title)
MAX_DESCRIPTION = 5000     # bytes (snippet.description)
MAX_TAGS = 500             # characters, counting quotes around tags with spaces and the commas between tags
LANG_NAMES = {"en": "English", "vi": "Tiếng Việt"}
MAX_PLAYLIST_TITLE = 150         # characters (verify: not stated on the playlists resource page, 26 Nov 2026)
MAX_PLAYLIST_DESCRIPTION = 5000  # bytes (verify, as above)
PLAYLIST_PRIVACY = ("public", "unlisted", "private")
MAX_THUMBNAIL_TRIES = 3  # runs that try a refused thumbnail before it is left to Studio
CONFLICT_RETRY_SECONDS = 5  # wait before the one retry of a playlistItems.insert that answered HTTP 409
QUOTA_KEYS = ("videos_insert", "captions_insert", "playlists_list", "playlists_insert", "playlist_items_list",
              "playlist_items_insert", "units")


class ManifestError(PublishError):
    """The staged batch is not uploadable as it is. Nothing was called."""


def parse_time(raw: object, what: str) -> dt.datetime:
    try:
        when = dt.datetime.fromisoformat(str(raw))
    except ValueError as exc:
        raise ManifestError(f"{what}: {raw!r} is not an ISO 8601 time") from exc
    if when.tzinfo is None:
        raise ManifestError(f"{what}: {raw!r} has no UTC offset")
    return when


def youtube_time(when: dt.datetime) -> str:
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def tags_length(tags: list[str]) -> int:
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)


def _check_item(i: int, item: object, assets: Path, keys: set[str]) -> list[str]:
    if not isinstance(item, dict):
        return [f"items[{i}] must be an object"]
    problems = []
    key = item.get("key")
    where = f"items[{i}] ({key})"
    if not isinstance(key, str) or not NAME_RE.fullmatch(key):
        problems.append(f"items[{i}].key must match {NAME_RE.pattern}")
    elif key in keys:
        problems.append(f"{where}: key is used twice")
    else:
        keys.add(key)
    if item.get("kind") not in KINDS:
        problems.append(f"{where}: kind must be one of {', '.join(KINDS)}")
    rel = item.get("path")
    parts = PurePosixPath(rel).parts if isinstance(rel, str) else ()
    if not isinstance(rel, str) or not rel.endswith(".mp4") or rel.startswith("/") or ".." in parts or "\\" in rel:
        problems.append(f"{where}: path must be the video's relative path in its job folder")
    for field, suffix, required in (("video", ".mp4", True), ("captions", ".srt", False)):
        name = item.get(field)
        if name is None and not required:
            continue
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or not name.endswith(suffix):
            problems.append(f"{where}: {field} must be a {suffix} asset name")
        elif not (assets / name).is_file():
            problems.append(f"{where}: {name} is not among the release assets")
    title = item.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE or re.search(r"[<>]", title):
        problems.append(f"{where}: title must be 1-{MAX_TITLE} characters without < or >")
    desc = item.get("description")
    if not isinstance(desc, str) or len(desc.encode("utf-8")) > MAX_DESCRIPTION or re.search(r"[<>]", desc):
        problems.append(f"{where}: description must be text of at most {MAX_DESCRIPTION} bytes without < or >")
    tags = item.get("tags", [])
    if (not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() and not re.search(r"[<>,]", t) for t in tags)
            or tags_length(tags) > MAX_TAGS):
        problems.append(f"{where}: tags must be a list of words or phrases, {MAX_TAGS} characters in all")
    if not isinstance(item.get("language"), str) or not LANG_RE.fullmatch(item["language"]):
        problems.append(f"{where}: language must be a language code such as en or vi")
    try:
        parse_time(item.get("publish_at"), f"{where} publish_at")
    except ManifestError as exc:
        problems.append(str(exc))
    if "synthetic_media" in item and not isinstance(item["synthetic_media"], bool):
        problems.append(f"{where}: synthetic_media must be true or false when present "
                        f"(got {json.dumps(item['synthetic_media'])})")
    if "playlist" in item:
        problems += _check_playlist(item["playlist"], where)
    if "thumbnail" in item:
        problems += _check_thumbnail(item, assets, where)
    return problems


def _check_thumbnail(item: dict, assets: Path, where: str) -> list[str]:
    name = item["thumbnail"]
    if not isinstance(name, str) or not NAME_RE.fullmatch(name) or not name.endswith((".png", ".jpg", ".jpeg")):
        return [f"{where}: thumbnail must be a .png or .jpg asset name"]
    if item.get("kind") != "video":
        return [f"{where}: only a long video (kind video) takes a thumbnail"]
    path = assets / name
    if not path.is_file():
        return [f"{where}: {name} is not among the release assets"]
    if path.stat().st_size > MAX_THUMBNAIL_BYTES:
        return [f"{where}: {name} is {path.stat().st_size:,} bytes; a thumbnail has at most {MAX_THUMBNAIL_BYTES:,}"]
    if image_type(path) is None:
        return [f"{where}: {name} is not a PNG or JPEG picture"]
    return []


def _check_playlist(pl: object, where: str) -> list[str]:
    if not isinstance(pl, dict):
        return [f"{where}: playlist must be an object with title, description and privacy"]
    problems = []
    unknown = sorted(set(pl) - {"title", "description", "privacy"})
    if unknown:
        problems.append(f"{where}: playlist has unknown field(s) {', '.join(unknown)}")
    title = pl.get("title")
    if not isinstance(title, str) or not title.strip() or title != title.strip() or len(title) > MAX_PLAYLIST_TITLE \
            or re.search(r"[<>]", title):
        problems.append(f"{where}: playlist.title must be 1-{MAX_PLAYLIST_TITLE} characters without < or > "
                        "or outer spaces")
    desc = pl.get("description", "")
    if not isinstance(desc, str) or len(desc.encode("utf-8")) > MAX_PLAYLIST_DESCRIPTION or re.search(r"[<>]", desc):
        problems.append(f"{where}: playlist.description must be text of at most {MAX_PLAYLIST_DESCRIPTION} bytes "
                        "without < or >")
    if pl.get("privacy", "public") not in PLAYLIST_PRIVACY:
        problems.append(f"{where}: playlist.privacy must be one of {', '.join(PLAYLIST_PRIVACY)}")
    return problems


def load_manifest(assets: Path, tag: str) -> dict:
    """Read and check ``manifest.json`` in the assets folder. Raises ManifestError listing every problem."""
    path = assets / "manifest.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError("manifest.json must be a JSON object")
    problems = []
    if data.get("version") != VERSION:
        problems.append(f"version must be {VERSION}")
    if data.get("tag") != tag:
        problems.append(f"tag is {data.get('tag')!r}, but the release is {tag!r}")
    if not isinstance(data.get("job"), str) or not NAME_RE.fullmatch(data["job"]):
        problems.append(f"job must match {NAME_RE.pattern}")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        problems.append("items must list at least one video")
        items = []
    keys: set[str] = set()
    for i, item in enumerate(items):
        problems += _check_item(i, item, assets, keys)
    if problems:
        raise ManifestError("manifest.json is refused, nothing uploaded:\n" + "\n".join(f"  - {p}" for p in problems))
    return data


def shift(items: list[dict], publish_at: str | None) -> list[dict]:
    """Move every item by the same amount so that the earliest goes public at ``publish_at``."""
    if not publish_at:
        return items
    target = parse_time(publish_at, "--publish-at")
    delta = target - min(parse_time(it["publish_at"], it["key"]) for it in items)
    return [{**it, "publish_at": (parse_time(it["publish_at"], it["key"]) + delta).isoformat()} for it in items]


def load_result(path: Path, manifest: dict) -> dict:
    """result.json of an earlier run of this batch (kept on the draft release), else a new one."""
    fresh = {"version": VERSION, "tag": manifest["tag"], "job": manifest["job"], "complete": False, "items": {},
             "playlists": {}, "quota": dict.fromkeys(QUOTA_KEYS, 0)}
    if not path.exists():
        return fresh
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc
    if not isinstance(data, dict) or data.get("tag") != manifest["tag"] or data.get("job") != manifest["job"] \
            or not isinstance(data.get("items"), dict):
        raise ManifestError(f"{path.name} belongs to another batch; delete it from the release to start over")
    quota = data.setdefault("quota", {})
    for key in QUOTA_KEYS:
        quota.setdefault(key, 0)
    if not isinstance(data.get("playlists"), dict):
        data["playlists"] = {}
    return data


def save(path: Path, result: dict) -> None:
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def body_for(ctx: Context, item: dict) -> dict:
    lang = item["language"]
    snippet = {"title": item["title"], "description": item["description"], "categoryId": str(ctx.cfg["youtube_category_id"]),
               "defaultLanguage": lang, "defaultAudioLanguage": lang}
    if item.get("tags"):
        snippet["tags"] = item["tags"]
    return {"snippet": snippet,
            "status": {"privacyStatus": "private", "publishAt": youtube_time(parse_time(item["publish_at"], item["key"])),
                       "selfDeclaredMadeForKids": False, "containsSyntheticMedia": item.get("synthetic_media", False)}}


def watch_url(item: dict, video_id: str) -> str:
    return f"https://www.youtube.com/shorts/{video_id}" if item["kind"] == "short" else f"https://www.youtube.com/watch?v={video_id}"


def in_playlist(it: dict, done: dict | None) -> bool:
    """True when the item needs no playlist step: it has no ``playlist``, or result.json says it was added."""
    if not it.get("playlist"):
        return True
    got = (done or {}).get("playlist") or {}
    return got.get("added") is True and got.get("title") == it["playlist"]["title"]


def finished(it: dict, done: dict | None) -> bool:
    """The item is done: uploaded, captions not waiting for the limit, in its playlist. Its thumbnail may still wait
    (``thumbnail_waits``); that alone never makes a batch incomplete."""
    return bool(done and done.get("video_id")) and not done.get("captions_pending") and in_playlist(it, done)


def thumbnail_waits(it: dict, done: dict | None) -> bool:
    """The item has a ``thumbnail`` that is not set yet and may be tried (again)."""
    if not it.get("thumbnail"):
        return False
    got = (done or {}).get("thumbnail") or {}
    return got.get("set") is not True and got.get("tries", 0) < MAX_THUMBNAIL_TRIES


def settled(it: dict, done: dict | None) -> bool:
    """No later run has anything left to call for the item."""
    return finished(it, done) and not thumbnail_waits(it, done)


def captions_cell(done: dict) -> str:
    return "waiting" if done.get("captions_pending") else "yes" if done.get("captions") else "no"


def playlist_cell(it: dict, done: dict) -> str:
    if not it.get("playlist"):
        return "-"
    return f"{it['playlist']['title']} ({'added' if in_playlist(it, done) else 'not added'})"


def thumbnail_cell(it: dict, done: dict) -> str:
    if not it.get("thumbnail"):
        return "-"
    got = done.get("thumbnail") or {}
    return "set" if got.get("set") is True else "refused" if got.get("error") else "not set"


def thumbnail_notes(result: dict, items: list[dict]) -> list[str]:
    """One summary line per refused thumbnail: why, and what happens next."""
    notes = []
    for it in items:
        done = result["items"].get(it["key"]) or {}
        got = done.get("thumbnail") or {}
        if not it.get("thumbnail") or got.get("set") is True or not got.get("error"):
            continue
        then = "the next run tries again" if thumbnail_waits(it, done) else "set it by hand in YouTube Studio"
        notes.append(f"Thumbnail of {it['key']} ({done.get('video_id')}) refused, try {got['tries']} of "
                     f"{MAX_THUMBNAIL_TRIES}: {got['error']}. The video is up; {then}.")
    return notes


def summary_table(result: dict, items: list[dict], live: bool, limit: str | None = None) -> str:
    thumbs = any(it.get("thumbnail") for it in items)  # the column is there only when the batch has one
    rows = ["| item | kind | publish at (UTC) | video | captions | playlist |" + (" thumbnail |" if thumbs else ""),
            "| --- | --- | --- | --- | --- | --- |" + (" --- |" if thumbs else "")]
    for it in items:
        done = result["items"].get(it["key"], {})
        when = youtube_time(parse_time(it["publish_at"], it["key"]))
        video = done.get("video_id") or ("not uploaded" if live else "dry run")
        rows.append(f"| {it['key']} | {it['kind']} | {when} | {video} | {captions_cell(done)} "
                    f"| {playlist_cell(it, done)} |" + (f" {thumbnail_cell(it, done)} |" if thumbs else ""))
    q = result["quota"]
    rows.append("")
    playlist_calls = ""
    if any(q[k] for k in ("playlists_list", "playlists_insert", "playlist_items_list", "playlist_items_insert")):
        playlist_calls = (f", {q['playlists_list']} playlists.list, {q['playlists_insert']} playlists.insert, "
                          f"{q['playlist_items_list']} playlistItems.list, {q['playlist_items_insert']} "
                          "playlistItems.insert")
    if q.get("thumbnails_set"):
        playlist_calls += f", {q['thumbnails_set']} thumbnails.set"
    rows.append(f"Quota this batch: {q['videos_insert']} videos.insert (of {UPLOADS_PER_DAY} uploads a day), "
                f"{q['captions_insert']} captions.insert{playlist_calls} = {q['units']} units (of {DAILY_UNITS:,} a day).")
    rows.append(f"Complete: {'yes' if result['complete'] else 'no'}.")
    rows += thumbnail_notes(result, items)
    if limit:
        left = [it["key"] for it in items if not settled(it, result["items"].get(it["key"]))]
        rows.append(f"Daily limit reached ({limit}). {len(left)} item(s) wait for the next run: {', '.join(left)}.")
    return "\n".join(rows) + "\n"


def spend(ctx: Context, result: dict, key: str, method: str, units: int) -> None:
    """Count one Data API call in result.json and log it, before the call is made (a refused call costs too)."""
    result["quota"][key] = result["quota"].get(key, 0) + 1
    result["quota"]["units"] += units
    ctx.say(f"       quota: {method}, {units} unit{'s' if units != 1 else ''}")


def find_or_create_playlist(ctx: Context, it: dict, result: dict, auth: dict) -> tuple[str, bool]:
    """The id of the playlist named ``it['playlist']['title']`` (exact match), created when the channel has none.
    Returns ``(id, created)``. An id kept in result.json from an earlier call or run is used without a call."""
    pl = it["playlist"]
    title = pl["title"]
    known = result["playlists"].get(title)
    if known:
        return known, False
    found = []
    for page in playlist_pages(ctx, auth, lambda: spend(ctx, result, "playlists_list", "playlists.list", LIST_UNITS)):
        found += [p["id"] for p in page if isinstance(p, dict) and (p.get("snippet") or {}).get("title") == title]
        if found:
            break
    if found:
        ctx.say(f"       playlist {title!r} found: {found[0]}")
        return found[0], False
    spend(ctx, result, "playlists_insert", "playlists.insert", PLAYLIST_INSERT_UNITS)
    new_id = create_playlist(ctx, pl, it["language"], auth)
    ctx.say(f"       playlist {title!r} created as {pl.get('privacy', 'public')}: {new_id}")
    return new_id, True


def insert_into_playlist(ctx: Context, result: dict, playlist_id: str, video_id: str, title: str, auth: dict,
                         wait=time.sleep) -> None:
    """playlistItems.insert, with one recovery from HTTP 409 "already exists". YouTube has answered 409 to the first
    insert into a playlist created seconds earlier; a re-run (list, then insert) then succeeds. So on 409: list the
    playlist for the video (done if it is there), else wait ``CONFLICT_RETRY_SECONDS`` and insert once more. Any
    other refusal, or a second one, raises as before."""
    spend(ctx, result, "playlist_items_insert", "playlistItems.insert", PLAYLIST_INSERT_UNITS)
    try:
        add_to_playlist(ctx, playlist_id, video_id, auth)
    except PublishError as exc:  # a DailyLimit is 400 or 403, so it raises here unchanged
        if "HTTP 409" not in str(exc):
            raise
        ctx.say(f"       playlistItems.insert answered HTTP 409; checking whether {video_id} is in {title!r}")
        spend(ctx, result, "playlist_items_list", "playlistItems.list", LIST_UNITS)
        if playlist_has_video(ctx, playlist_id, video_id, auth):
            ctx.say(f"       {video_id} is in playlist {title!r} after the 409")
            return
        ctx.say(f"       {video_id} is not in {title!r}; waiting {CONFLICT_RETRY_SECONDS} s, then inserting once more")
        wait(CONFLICT_RETRY_SECONDS)
        spend(ctx, result, "playlist_items_insert", "playlistItems.insert", PLAYLIST_INSERT_UNITS)
        add_to_playlist(ctx, playlist_id, video_id, auth)
    ctx.say(f"       {video_id} added to playlist {title!r}")


def put_in_playlist(ctx: Context, it: dict, entry: dict, result: dict, auth: dict, save_result,
                    wait=time.sleep) -> None:
    """Make sure the uploaded video of ``it`` is in its playlist; record it in ``entry``. Raises on a refused call.
    ``wait`` sleeps before the retry of an insert that answered HTTP 409 (tests pass a stub)."""
    title = it["playlist"]["title"]
    playlist_id, created = find_or_create_playlist(ctx, it, result, auth)
    result["playlists"][title] = playlist_id
    save_result()  # the playlist exists now: a re-run must not create a second one
    video_id = entry["video_id"]
    there = False
    if not created:  # a playlist made a moment ago is empty: no need to ask
        spend(ctx, result, "playlist_items_list", "playlistItems.list", LIST_UNITS)
        try:
            there = playlist_has_video(ctx, playlist_id, video_id, auth)
        except PublishError as exc:
            if "HTTP 404" not in str(exc):
                raise
            # the kept id is gone (playlist deleted in Studio): forget it and look again, once
            ctx.say(f"       playlist {playlist_id} no longer exists; searching for {title!r} again")
            del result["playlists"][title]
            playlist_id, created = find_or_create_playlist(ctx, it, result, auth)
            result["playlists"][title] = playlist_id
            save_result()
            if not created:
                spend(ctx, result, "playlist_items_list", "playlistItems.list", LIST_UNITS)
                there = playlist_has_video(ctx, playlist_id, video_id, auth)
    if there:
        ctx.say(f"       {video_id} is already in playlist {title!r}")
    else:
        insert_into_playlist(ctx, result, playlist_id, video_id, title, auth, wait)
    entry["playlist"] = {"id": playlist_id, "title": title, "added": True}
    save_result()


def playlist_plan(it: dict) -> str:
    pl = it["playlist"]
    return (f"playlist {pl['title']!r}: find it by title among the channel's playlists, create it as "
            f"{pl.get('privacy', 'public')} if missing, add the video unless it is there")


def run(ctx: Context, assets: Path, tag: str, publish_at: str | None = None, result_path: Path | None = None,
        summary: Path | None = None, github_output: Path | None = None, wait=time.sleep) -> int:
    """Upload the batch (live) or print its plan (dry run). Returns the exit code: 0 only if nothing failed and,
    when live, every item is uploaded (a refused thumbnail does not count as failed); LIMIT_EXIT when a
    daily limit stopped an otherwise clean run.
    ``wait`` is the sleep before a playlist insert is retried after HTTP 409 (tests pass a stub)."""
    result_path = result_path or assets / "result.json"

    def finish(code: int, complete: bool = False, limited: bool = False) -> int:
        if github_output:
            with open(github_output, "a", encoding="utf-8") as fh:
                fh.write(f"complete={'true' if complete else 'false'}\n")
                if limited:
                    fh.write("limit=true\n")
        return code

    if paused(ctx.root):
        ctx.say("PAUSE file present: nothing is uploaded.")
        return finish(1)
    try:
        manifest = load_manifest(assets, tag)
        items = shift(manifest["items"], publish_at)
        result = load_result(result_path, manifest)
    except PublishError as exc:
        ctx.say(f"FAIL {exc}")
        return finish(1)
    ctx.say(f"{'LIVE' if ctx.live else 'DRY RUN'}: {len(items)} item(s) of job {manifest['job']} from release {tag}")
    failures, auth, limit = 0, None, None

    def get_auth() -> dict:
        nonlocal auth
        auth = auth or {"Authorization": f"Bearer {access_token(ctx)}"}
        return auth

    def stop(key: str, what: str, exc: DailyLimit) -> None:
        nonlocal limit
        limit = str(exc)
        ctx.say(f"  LIMIT {key}: {what} ({limit}); no more calls in this run, the next run continues here")

    def captions_step(it: dict, entry: dict) -> None:
        lang = it["language"]
        result["quota"]["captions_insert"] += 1
        result["quota"]["units"] += CAPTIONS_UNITS
        try:
            insert_captions(ctx, entry["video_id"], assets / it["captions"], lang, LANG_NAMES.get(lang, lang),
                            get_auth())
            entry["captions"] = True
            entry.pop("captions_pending", None)
            ctx.say(f"       captions {it['captions']} added; quota: captions.insert, {CAPTIONS_UNITS} units")
        except DailyLimit as exc:
            entry["captions_pending"] = True
            stop(it["key"], f"the video is up as {entry['video_id']}, its captions wait", exc)
        except Exception as exc:  # noqa: BLE001 - the video is up; captions can be added in Studio
            entry.pop("captions_pending", None)
            ctx.say(f"  WARN {it['key']}: captions were refused ({str(exc)[:160]}); upload {it['captions']} in Studio "
                    f"(quota: captions.insert, {CAPTIONS_UNITS} units)")
        save(result_path, result)

    def playlist_step(it: dict, entry: dict) -> None:
        nonlocal failures
        try:
            put_in_playlist(ctx, it, entry, result, get_auth(), lambda: save(result_path, result), wait)
        except DailyLimit as exc:
            save(result_path, result)
            stop(it["key"], f"the video is up as {entry['video_id']}, its playlist step waits", exc)
        except (PublishError, OSError, KeyError, ValueError) as exc:
            ctx.say(f"  FAIL {it['key']}: the video is up as {entry['video_id']}, but the playlist step failed "
                    f"({str(exc)[:200]}); run the workflow again to retry only that step")
            failures += 1

    def thumbnail_step(it: dict, entry: dict) -> None:
        name, key = it["thumbnail"], it["key"]
        tries = (entry.get("thumbnail") or {}).get("tries", 0)
        try:
            token = get_auth()
            spend(ctx, result, "thumbnails_set", "thumbnails.set", THUMBNAIL_UNITS)
            tries += 1  # only a call counts: a failed token refresh does not use up a try
            set_thumbnail(ctx, entry["video_id"], assets / name, token)
            entry["thumbnail"] = {"file": name, "set": True, "tries": tries}
            ctx.say(f"       thumbnail {name} set")
        except DailyLimit as exc:
            stop(key, f"the video is up as {entry['video_id']}, its thumbnail waits", exc)
        except Exception as exc:  # noqa: BLE001 - the video is up; a thumbnail never fails the batch
            entry["thumbnail"] = {"file": name, "set": False, "tries": tries,
                                  "error": " ".join(str(exc).split())[:200]}
            ctx.say(f"  WARN {thumbnail_notes(result, [it])[0]}")
        save(result_path, result)

    for it in items:
        if limit:
            break
        key, when = it["key"], parse_time(it["publish_at"], it["key"])
        done = result["items"].get(key)
        if done and done.get("video_id"):
            if settled(it, done):
                ctx.say(f"  {key}: already uploaded as {done['video_id']}, skipped")
                continue
            steps = (["captions"] if done.get("captions_pending") else []) + ([] if in_playlist(it, done) else ["playlist"]) \
                + (["thumbnail"] if thumbnail_waits(it, done) else [])
            if not ctx.live:
                plan = f"; {playlist_plan(it)}" if "playlist" in steps else ""
                ctx.say(f"  DRY RUN {key}: already uploaded as {done['video_id']}; would finish {' and '.join(steps)}"
                        + plan)
                continue
            ctx.say(f"  {key}: already uploaded as {done['video_id']}; finishing {' and '.join(steps)}")
            if done.get("captions_pending"):
                captions_step(it, done)
            if not limit and not in_playlist(it, done):
                playlist_step(it, done)
            if not limit and thumbnail_waits(it, done):
                thumbnail_step(it, done)
            continue
        if when <= ctx.now:
            ctx.say(f"  FAIL {key}: publish time {when.isoformat()} is in the past; not back-posting "
                    "(run again with publish_at to move the batch)")
            failures += 1
            continue
        line = f"{key}: {it['video']} as private, public at {youtube_time(when)}, title {it['title']!r}" \
               + (f", + {it['captions']}" if it.get("captions") else "")
        if not ctx.live:
            ctx.say(f"  DRY RUN {line}")
            if it.get("playlist"):
                ctx.say(f"          {playlist_plan(it)}")
            if it.get("thumbnail"):
                ctx.say(f"          thumbnail {it['thumbnail']}: set it after the upload (thumbnails.set, "
                        f"{THUMBNAIL_UNITS} units)")
            continue
        try:
            video_id = upload_video(ctx, assets / it["video"], body_for(ctx, it), get_auth())
        except DailyLimit as exc:
            stop(key, "not uploaded", exc)
            break
        except (PublishError, OSError, KeyError, ValueError) as exc:
            ctx.say(f"  FAIL {key}: {str(exc)[:300]}")
            failures += 1
            continue
        result["quota"]["videos_insert"] += 1
        ctx.say(f"  OK   {line}: video {video_id}")
        ctx.say(f"       quota: videos.insert, 1 of {UPLOADS_PER_DAY} uploads a day")
        entry = {"path": it["path"], "kind": it["kind"], "video_id": video_id, "url": watch_url(it, video_id),
                 "publish_at": youtube_time(when), "captions": False,
                 "uploaded_at": ctx.now.astimezone(dt.timezone.utc).isoformat(timespec="seconds")}
        result["items"][key] = entry
        save(result_path, result)  # the video is up: never upload it again, whatever happens next
        if it.get("captions"):
            captions_step(it, entry)
        if it.get("playlist") and not limit:
            playlist_step(it, entry)
        if it.get("thumbnail") and not limit:
            thumbnail_step(it, entry)
    complete = nothing_left = False
    if ctx.live:
        complete = all(finished(it, result["items"].get(it["key"])) for it in items)
        nothing_left = all(settled(it, result["items"].get(it["key"])) for it in items)
        result["complete"] = complete
        save(result_path, result)
    table = summary_table(result, items, ctx.live, limit)
    ctx.say(table)
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"## YouTube upload {tag} ({'live' if ctx.live else 'dry run'})\n\n{table}")
    # complete=true makes the workflow delete the draft release, so a thumbnail that waits keeps it at false
    limited = bool(limit) and not nothing_left
    if failures:
        return finish(1, nothing_left, limited)
    if limited:
        return finish(LIMIT_EXIT, nothing_left, limited)
    return finish(0 if complete or not ctx.live else 1, nothing_left)


def main(argv: list[str] | None = None) -> int:
    import requests

    from .run import _with_timeout

    ap = argparse.ArgumentParser(description="Upload a staged video batch to YouTube as private (dry run unless --live)")
    ap.add_argument("--assets", type=Path, required=True, help="folder holding the downloaded release assets")
    ap.add_argument("--tag", required=True, help="tag of the draft release; must match manifest.json")
    ap.add_argument("--publish-at", help="move the batch so its earliest item goes public then (ISO 8601 with offset)")
    ap.add_argument("--live", action="store_true", help="really upload; without it nothing is called")
    ap.add_argument("--result", type=Path, help="result file (default: <assets>/result.json)")
    ap.add_argument("--summary", type=Path, help="append a markdown summary here (the job summary in Actions)")
    ap.add_argument("--github-output", type=Path, help="append complete=true|false (true: nothing left to do, the draft can go; and limit=true at a daily limit) here (step outputs in Actions)")
    args = ap.parse_args(argv)
    session = requests.Session()
    session.request = _with_timeout(session.request)
    ctx = Context(ROOT, load_config(ROOT), default_env(), session, dt.datetime.now(dt.timezone.utc), live=args.live)
    return run(ctx, args.assets, args.tag, args.publish_at, args.result, args.summary, args.github_output)


if __name__ == "__main__":
    sys.exit(main())
