"""Apply approved YouTube copy to videos and playlists already on the channel: titles, descriptions, playlist moves.

The author approves new copy as data: one apply file with one entry per video or playlist. It is staged as
``apply.json`` on a DRAFT release of this repository (tag ``ytmeta-<name>``; drafts are visible only with push access,
and the ``yt-`` upload queue never picks them). The youtube-metadata workflow downloads it (and ``result.json`` of an
earlier run) and runs:

    python -m publish.youtube_metadata --assets DIR --tag TAG [--max-units N] [--live]

- Dry run unless --live: the file is checked, every change is listed with a quota estimate; nothing is called.
- A video entry: ``videos.list`` (part snippet, 50 ids a call) reads the current snippet; when title or description
  differ, ``videos.update`` with part snippet sends the new title and description and resends the current
  categoryId, tags, defaultLanguage and defaultAudioLanguage. Only the snippet part is sent, so status (privacy,
  a scheduled publishAt) is never touched.
- ``playlist_remove``: ``playlistItems.list`` (playlistId + videoId), then ``playlistItems.delete`` for each match.
  ``playlist_add``: ``playlistItems.list``, then ``playlistItems.insert`` unless the video is there, with the HTTP 409
  recovery of youtube_release (#82).
- A playlist entry: ``playlists.update`` with part snippet sends the new description and resends the current title
  (exact match, never renamed) and defaultLanguage. Playlists are found by exact title among the channel's own
  playlists (``playlists.list`` mine=true, every page). A missing or doubled title fails that step: this script never
  creates a playlist.
- An entry whose copy already matches is recorded as ``unchanged`` without an update call.
- result.json is written after every change, so a re-run skips what is done (idempotent). A copy edited after a run
  is applied again (each entry keeps a hash of the copy it applied).
- Quota is logged per call and totalled in result.json. ``--max-units`` caps the units of one run (default 5,000):
  the run stops before a call that would pass it. A daily limit from YouTube (quotaExceeded) stops it too. Both end
  with exit code 3 (``LIMIT_EXIT``) and ``limit=true``; the next run continues. The upload queue shares the project's
  10,000 units a day, so a large apply file is spread over 2 days.
- The PAUSE file at the repository root stops the run before any call.

Quota (determine_quota_cost; videos.update, playlists.update and playlistItems.delete: 50 units (verify), list calls:
1 unit, playlistItems.insert: 50 units, see youtube.py).

apply.json (written by ``tools/youtube_apply_asset.py`` from the approved copy)::

    {"version": 1, "tag": "ytmeta-2026-12-11", "approved": "2026-12-11",
     "items": [{"type": "playlist", "title": "Example playlist", "description": "..."},
               {"type": "video", "id": "AAAAAAAAAA1", "kind": "short", "job": "example",
                "title": "...", "description": "...", "playlist_add": ["Example playlist"], "playlist_remove": []}]}

result.json::

    {"version": 1, "tag": "...", "complete": false,
     "items": {"AAAAAAAAAA1": {"copy": "<sha256[:16]>", "snippet": "updated", "playlists_added": ["..."],
                               "playlists_removed": [], "at": "..."},
               "playlist:Example playlist": {"copy": "...", "description": "unchanged", "id": "PL...", "at": "..."}},
     "playlists": {"Example playlist": "PL..."},
     "quota": {"videos_list": 1, "videos_update": 1, ..., "units": 51}}
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

from .common import ROOT, Context, PublishError, default_env, load_config, paused
from .youtube import (API, DAILY_UNITS, LIST_UNITS, PLAYLIST_INSERT_UNITS, DailyLimit, access_token, playlist_pages,
                      yt_check)
from .youtube_release import (MAX_DESCRIPTION, MAX_PLAYLIST_DESCRIPTION, MAX_PLAYLIST_TITLE, MAX_TITLE,
                              insert_into_playlist, save, spend)

VERSION = 1
LIMIT_EXIT = 3                  # stopped at a daily limit or at --max-units, nothing failed: the next run continues
APPLY = "apply.json"
TAG_RE = re.compile(r"ytmeta-[A-Za-z0-9][A-Za-z0-9._-]*")
VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
KINDS = ("video", "short", "post-short")
UPDATE_UNITS = 50               # videos.update, playlists.update (verify)
DELETE_UNITS = 50               # playlistItems.delete (verify)
LIST_BATCH = 50                 # ids per videos.list call
DEFAULT_MAX_UNITS = 5_000       # per run: leaves room for the upload queue in the same day
AI_LABEL = "made with ai"
QUOTA_KEYS = ("videos_list", "videos_update", "playlists_list", "playlists_update", "playlist_items_list",
              "playlist_items_insert", "playlist_items_delete", "units")
VIDEO_FIELDS = {"type", "id", "kind", "job", "title", "description", "playlist_add", "playlist_remove"}
PLAYLIST_FIELDS = {"type", "title", "description"}


class ApplyError(PublishError):
    """The apply file is not usable as it is. Nothing was called."""


class Budget(Exception):
    """The next call would pass --max-units for this run."""


# ---------------------------------------------------------------- the apply file

def _bad_text(value: object, max_bytes: int) -> bool:
    return not isinstance(value, str) or len(value.encode("utf-8")) > max_bytes or bool(re.search(r"[<>]", value))


def _bad_title(value: object, max_chars: int) -> bool:
    return (not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > max_chars
            or bool(re.search(r"[<>]", value)))


def _check_video(where: str, it: dict, ids: set[str]) -> list[str]:
    problems = []
    vid = it.get("id")
    if not isinstance(vid, str) or not VIDEO_ID_RE.fullmatch(vid):
        problems.append(f"{where}: id must be an 11-character YouTube video id")
    elif vid in ids:
        problems.append(f"{where}: video {vid} is listed twice")
    else:
        ids.add(vid)
    if it.get("kind", "video") not in KINDS:
        problems.append(f"{where}: kind must be one of {', '.join(KINDS)}")
    if "job" in it and not isinstance(it["job"], str):
        problems.append(f"{where}: job must be text")
    if _bad_title(it.get("title"), MAX_TITLE):
        problems.append(f"{where}: title must be 1-{MAX_TITLE} characters without < or > or outer spaces")
    if _bad_text(it.get("description"), MAX_DESCRIPTION):
        problems.append(f"{where}: description must be text of at most {MAX_DESCRIPTION} bytes without < or >")
    lists = {}
    for field in ("playlist_add", "playlist_remove"):
        titles = it.get(field, [])
        if not isinstance(titles, list) or any(_bad_title(t, MAX_PLAYLIST_TITLE) for t in titles) \
                or len(set(titles)) != len(titles):
            problems.append(f"{where}: {field} must be a list of distinct playlist titles (1-{MAX_PLAYLIST_TITLE} "
                            "characters without < or >)")
            titles = []
        lists[field] = set(titles)
    both = lists["playlist_add"] & lists["playlist_remove"]
    if both:
        problems.append(f"{where}: playlist(s) both added and removed: {', '.join(sorted(both))}")
    return problems


def _check_playlist(where: str, it: dict, titles: set[str]) -> list[str]:
    problems = []
    title = it.get("title")
    if _bad_title(title, MAX_PLAYLIST_TITLE):
        problems.append(f"{where}: title must be 1-{MAX_PLAYLIST_TITLE} characters without < or > or outer spaces")
    elif title in titles:
        problems.append(f"{where}: playlist {title!r} is listed twice")
    else:
        titles.add(title)
    if _bad_text(it.get("description"), MAX_PLAYLIST_DESCRIPTION):
        problems.append(f"{where}: description must be text of at most {MAX_PLAYLIST_DESCRIPTION} bytes "
                        "without < or >")
    return problems


def check_apply(data: object, tag: str) -> list[str]:
    """Every problem of an apply file, as readable lines; an empty list means it can be applied."""
    if not isinstance(data, dict):
        return [f"{APPLY} must be a JSON object"]
    problems = []
    if data.get("version") != VERSION:
        problems.append(f"version must be {VERSION}")
    if not isinstance(data.get("tag"), str) or not TAG_RE.fullmatch(data["tag"]):
        problems.append(f"tag must match {TAG_RE.pattern}")
    elif data["tag"] != tag:
        problems.append(f"tag is {data['tag']!r}, but the release is {tag!r}")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return problems + ["items must list at least one video or playlist"]
    ids: set[str] = set()
    titles: set[str] = set()
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            problems.append(f"items[{i}] must be an object")
            continue
        kind = it.get("type")
        allowed = VIDEO_FIELDS if kind == "video" else PLAYLIST_FIELDS if kind == "playlist" else None
        where = f"items[{i}] ({it.get('id') or it.get('title')})"
        if allowed is None:
            problems.append(f"{where}: type must be video or playlist")
            continue
        unknown = sorted(set(it) - allowed)
        if unknown:
            problems.append(f"{where}: unknown field(s) {', '.join(unknown)}")
        problems += _check_video(where, it, ids) if kind == "video" else _check_playlist(where, it, titles)
    return problems


def load_apply(assets: Path, tag: str) -> dict:
    path = assets / APPLY
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ApplyError(f"cannot read {APPLY}: {exc}") from exc
    problems = check_apply(data, tag)
    if problems:
        raise ApplyError(f"{APPLY} is refused, nothing changed:\n" + "\n".join(f"  - {p}" for p in problems))
    return data


def key_of(it: dict) -> str:
    return it["id"] if it["type"] == "video" else f"playlist:{it['title']}"


def copy_hash(it: dict) -> str:
    """Hash of the copy an entry sets: a done step counts only for the copy it applied."""
    return hashlib.sha256(json.dumps([it["title"], it["description"]], ensure_ascii=False).encode()).hexdigest()[:16]


def load_result(path: Path, data: dict) -> dict:
    fresh = {"version": VERSION, "tag": data["tag"], "complete": False, "items": {}, "playlists": {},
             "quota": dict.fromkeys(QUOTA_KEYS, 0)}
    if not path.exists():
        return fresh
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ApplyError(f"cannot read {path.name}: {exc}") from exc
    if not isinstance(old, dict) or old.get("tag") != data["tag"] or not isinstance(old.get("items"), dict):
        raise ApplyError(f"{path.name} belongs to another apply file; delete it from the release to start over")
    quota = old.setdefault("quota", {})
    for key in QUOTA_KEYS:
        quota.setdefault(key, 0)
    if not isinstance(old.get("playlists"), dict):
        old["playlists"] = {}
    return old


# ---------------------------------------------------------------- what is left to do

def copy_done(it: dict, entry: dict) -> bool:
    field = "snippet" if it["type"] == "video" else "description"
    return entry.get("copy") == copy_hash(it) and entry.get(field) in ("updated", "unchanged")


def pending_steps(it: dict, entry: dict | None) -> list[tuple[str, str | None]]:
    """The steps an entry still needs: ("copy", None), ("remove", title), ("add", title)."""
    entry = entry or {}
    steps: list[tuple[str, str | None]] = [] if copy_done(it, entry) else [("copy", None)]
    if it["type"] == "video":
        steps += [("remove", t) for t in it.get("playlist_remove", []) if t not in entry.get("playlists_removed", [])]
        steps += [("add", t) for t in it.get("playlist_add", []) if t not in entry.get("playlists_added", [])]
    return steps


def same(a: str, b: str) -> bool:
    """YouTube may return a description with \\r\\n or trailing spaces; those do not count as a change."""
    def norm(s):
        return "\n".join(line.rstrip() for line in str(s).replace("\r\n", "\n").split("\n")).strip()
    return norm(a) == norm(b)


def estimate(items: list[dict], result: dict) -> dict:
    """Upper bound of the calls the pending steps need (an unchanged entry needs no update call)."""
    n = {"videos_update": 0, "playlists_update": 0, "adds": 0, "removes": 0}
    for it in items:
        for step, _ in pending_steps(it, result["items"].get(key_of(it))):
            if step == "copy":
                n["videos_update" if it["type"] == "video" else "playlists_update"] += 1
            else:
                n[f"{step}s"] += 1
    calls = {"videos_list": math.ceil(n["videos_update"] / LIST_BATCH),
             "playlists_list": 1 if n["playlists_update"] or n["adds"] or n["removes"] else 0,
             "videos_update": n["videos_update"], "playlists_update": n["playlists_update"],
             "playlist_items_list": n["adds"] + n["removes"], "playlist_items_insert": n["adds"],
             "playlist_items_delete": n["removes"]}
    units = (calls["videos_list"] + calls["playlists_list"] + calls["playlist_items_list"]) * LIST_UNITS \
        + (calls["videos_update"] + calls["playlists_update"]) * UPDATE_UNITS \
        + calls["playlist_items_insert"] * PLAYLIST_INSERT_UNITS + calls["playlist_items_delete"] * DELETE_UNITS
    return {**calls, "units": units, "adds": n["adds"], "removes": n["removes"]}


# ---------------------------------------------------------------- API calls

def list_videos(ctx: Context, ids: list[str], auth: dict) -> dict[str, dict]:
    """Current snippets of up to 50 videos (one videos.list, 1 unit). Ids YouTube does not return are missing."""
    resp = yt_check(ctx.http.get(f"{API}/videos", params={"part": "snippet", "id": ",".join(ids),
                                                          "maxResults": LIST_BATCH}, headers=auth),
                    "YouTube videos.list")
    return {v["id"]: v.get("snippet") or {} for v in resp.json().get("items") or [] if isinstance(v, dict)}


def video_body(video_id: str, current: dict, title: str, description: str) -> dict:
    """The videos.update body: new title and description, every other writable snippet field as it is now."""
    if not current.get("categoryId"):
        raise PublishError(f"videos.list gave no categoryId for {video_id}; refusing to guess")
    snippet = {"title": title, "description": description, "categoryId": current["categoryId"]}
    for field in ("tags", "defaultLanguage", "defaultAudioLanguage"):
        if current.get(field):
            snippet[field] = current[field]
    return {"id": video_id, "snippet": snippet}


def update_video(ctx: Context, body: dict, auth: dict) -> None:
    """One videos.update with part=snippet only (50 units): status is never sent, so it never changes."""
    yt_check(ctx.http.put(f"{API}/videos", params={"part": "snippet"},
                          headers={**auth, "Content-Type": "application/json; charset=UTF-8"}, data=json.dumps(body)),
             "YouTube videos.update")


def update_playlist(ctx: Context, playlist_id: str, current: dict, description: str, auth: dict) -> None:
    """One playlists.update with part=snippet (50 units): the current title goes back as it is."""
    snippet = {"title": current["title"], "description": description}
    if current.get("defaultLanguage"):
        snippet["defaultLanguage"] = current["defaultLanguage"]
    yt_check(ctx.http.put(f"{API}/playlists", params={"part": "snippet"},
                          headers={**auth, "Content-Type": "application/json; charset=UTF-8"},
                          data=json.dumps({"id": playlist_id, "snippet": snippet})), "YouTube playlists.update")


def playlist_item_ids(ctx: Context, playlist_id: str, video_id: str, auth: dict) -> list[str]:
    """Ids of the playlist items holding the video (one playlistItems.list, 1 unit)."""
    params = {"part": "id", "playlistId": playlist_id, "videoId": video_id, "maxResults": 50}
    page = yt_check(ctx.http.get(f"{API}/playlistItems", params=params, headers=auth),
                    "YouTube playlistItems.list").json()
    return [i["id"] for i in page.get("items") or [] if isinstance(i, dict) and i.get("id")]


def delete_playlist_item(ctx: Context, item_id: str, auth: dict) -> None:
    """One playlistItems.delete (50 units)."""
    yt_check(ctx.http.delete(f"{API}/playlistItems", params={"id": item_id}, headers=auth),
             "YouTube playlistItems.delete", ok=(200, 204))


# ---------------------------------------------------------------- the run

def summary_table(items: list[dict], result: dict, live: bool, est: dict, limit: str | None) -> str:
    done = sum(1 for it in items if not pending_steps(it, result["items"].get(key_of(it))))
    rows = [f"Entries: {len(items)} ({sum(it['type'] == 'video' for it in items)} videos, "
            f"{sum(it['type'] == 'playlist' for it in items)} playlists); done: {done}; left: {len(items) - done}.", ""]
    if not live:
        rows += ["| action | calls (at most) | units |", "| --- | --- | --- |"]
        for key, method, units in (("videos_list", "videos.list", LIST_UNITS),
                                   ("videos_update", "videos.update", UPDATE_UNITS),
                                   ("playlists_list", "playlists.list (pages)", LIST_UNITS),
                                   ("playlists_update", "playlists.update", UPDATE_UNITS),
                                   ("playlist_items_list", "playlistItems.list", LIST_UNITS),
                                   ("playlist_items_insert", "playlistItems.insert", PLAYLIST_INSERT_UNITS),
                                   ("playlist_items_delete", "playlistItems.delete", DELETE_UNITS)):
            rows.append(f"| {method} | {est[key]} | {est[key] * units:,} |")
        rows += [f"| total | | {est['units']:,} |", "",
                 f"Estimate: {est['units']:,} units (of {DAILY_UNITS:,} a day, shared with the upload queue)."]
    q = result["quota"]
    rows.append(f"Quota spent on this apply file so far: {q['videos_list']} videos.list, {q['videos_update']} "
                f"videos.update, {q['playlists_list']} playlists.list, {q['playlists_update']} playlists.update, "
                f"{q['playlist_items_list']} playlistItems.list, {q['playlist_items_insert']} playlistItems.insert, "
                f"{q['playlist_items_delete']} playlistItems.delete = {q['units']:,} units.")
    rows.append(f"Complete: {'yes' if result['complete'] else 'no'}.")
    if limit:
        rows.append(f"Stopped: {limit}. {len(items) - done} entr{'y waits' if len(items) - done == 1 else 'ies wait'} "
                    "for the next run.")
    return "\n".join(rows) + "\n"


def run(ctx: Context, assets: Path, tag: str, max_units: int = DEFAULT_MAX_UNITS, result_path: Path | None = None,
        summary: Path | None = None, github_output: Path | None = None, wait=time.sleep) -> int:
    """Apply the file (live) or list its changes (dry run). Returns the exit code: 0 when nothing failed and, when
    live, every entry is done; LIMIT_EXIT when a daily limit or ``max_units`` stopped an otherwise clean run."""
    result_path = result_path or assets / "result.json"

    def finish(code: int, complete: bool = False, limited: bool = False) -> int:
        if github_output:
            with open(github_output, "a", encoding="utf-8") as fh:
                fh.write(f"complete={'true' if complete else 'false'}\n")
                if limited:
                    fh.write("limit=true\n")
        return code

    if paused(ctx.root):
        ctx.say("PAUSE file present: nothing is changed.")
        return finish(1)
    try:
        data = load_apply(assets, tag)
        result = load_result(result_path, data)
    except PublishError as exc:
        ctx.say(f"FAIL {exc}")
        return finish(1)
    items = data["items"]
    est = estimate(items, result)
    ctx.say(f"{'LIVE' if ctx.live else 'DRY RUN'}: {len(items)} entr{'y' if len(items) == 1 else 'ies'} from release "
            f"{tag}" + (f", at most {max_units:,} units in this run" if ctx.live else ""))
    unlabelled = sum(1 for it in items if it["type"] == "video" and AI_LABEL not in it["description"].lower())
    if unlabelled:
        ctx.say(f"  NOTE {unlabelled} video description(s) do not say \"made with AI\" (lab-to-prod rule for videos "
                "made with AI tools); the status flag containsSyntheticMedia is not changed by this run")

    if not ctx.live:
        for it in items:
            steps = pending_steps(it, result["items"].get(key_of(it)))
            if not steps:
                ctx.say(f"  {key_of(it)}: already applied, skipped")
                continue
            for step, title in steps:
                if step == "copy" and it["type"] == "video":
                    ctx.say(f"  DRY RUN {it['id']} ({it.get('kind', 'video')}): title {it['title']!r}, description "
                            f"{len(it['description'].encode('utf-8'))} bytes (unless it already matches)")
                elif step == "copy":
                    ctx.say(f"  DRY RUN playlist {it['title']!r}: description {len(it['description'].encode('utf-8'))} "
                            "bytes, title kept (unless it already matches)")
                else:
                    ctx.say(f"  DRY RUN {it['id']}: {step} {'to' if step == 'add' else 'from'} playlist {title!r}")
        table = summary_table(items, result, False, est, None)
        ctx.say(table)
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write(f"## YouTube metadata {tag} (dry run)\n\n{table}")
        return finish(0)

    failures, auth, limit = 0, None, None
    start_units = result["quota"]["units"]
    playlists: dict[str, list[dict]] | None = None   # title -> [{"id", "snippet"}], read once per run
    snippets: dict[str, dict] = {}
    pending_ids = [it["id"] for it in items if it["type"] == "video"
                   and ("copy", None) in pending_steps(it, result["items"].get(it["id"]))]

    def get_auth() -> dict:
        nonlocal auth
        auth = auth or {"Authorization": f"Bearer {access_token(ctx)}"}
        return auth

    def charge(key: str, method: str, units: int, reserve: int | None = None) -> None:
        """Count one call before it is made; refuse it when it (or the step it opens, ``reserve``) would pass
        the run's budget. Calls counted by insert_into_playlist land in the same total."""
        spent = result["quota"]["units"] - start_units
        if spent + (reserve or units) > max_units:
            raise Budget(f"the run's budget of {max_units:,} units is reached ({spent:,} spent)")
        spend(ctx, result, key, method, units)

    def save_result() -> None:
        save(result_path, result)

    def resolve(title: str) -> dict:
        nonlocal playlists
        if playlists is None:
            found: dict[str, list[dict]] = {}
            for page in playlist_pages(ctx, get_auth(),
                                       lambda: charge("playlists_list", "playlists.list", LIST_UNITS)):
                for p in page:
                    if isinstance(p, dict) and p.get("id"):
                        found.setdefault((p.get("snippet") or {}).get("title"), []).append(p)
            playlists = found
        match = playlists.get(title) or []
        if len(match) != 1:
            raise PublishError(f"playlist {title!r} {'is not on the channel' if not match else 'exists twice'}; "
                               "this run neither creates nor guesses a playlist")
        result["playlists"][title] = match[0]["id"]
        return match[0]

    def snippet_of(video_id: str) -> dict:
        if video_id not in snippets:
            start = pending_ids.index(video_id) if video_id in pending_ids else 0
            batch = [v for v in (pending_ids[start:] or [video_id]) if v not in snippets][:LIST_BATCH]
            if video_id not in batch:
                batch = [video_id]
            charge("videos_list", "videos.list", LIST_UNITS)
            got = list_videos(ctx, batch, get_auth())
            for v in batch:
                snippets[v] = got.get(v)
        if snippets[video_id] is None:
            raise PublishError(f"video {video_id} is not on the channel (videos.list returned nothing)")
        return snippets[video_id]

    def copy_step(it: dict, entry: dict) -> None:
        if it["type"] == "playlist":
            pl = resolve(it["title"])
            entry["id"] = pl["id"]
            current = pl.get("snippet") or {}
            if same(current.get("description", ""), it["description"]):
                entry["description"] = "unchanged"
                ctx.say(f"  {key_of(it)}: description already matches, no call")
            else:
                charge("playlists_update", "playlists.update", UPDATE_UNITS)
                update_playlist(ctx, pl["id"], current, it["description"], get_auth())
                entry["description"] = "updated"
                ctx.say(f"  OK   {key_of(it)}: description updated ({pl['id']}), title kept")
        else:
            current = snippet_of(it["id"])
            if same(current.get("title", ""), it["title"]) and same(current.get("description", ""), it["description"]):
                entry["snippet"] = "unchanged"
                ctx.say(f"  {it['id']}: title and description already match, no call")
            else:
                body = video_body(it["id"], current, it["title"], it["description"])
                charge("videos_update", "videos.update", UPDATE_UNITS)
                update_video(ctx, body, get_auth())
                entry["snippet"] = "updated"
                ctx.say(f"  OK   {it['id']}: title {it['title']!r} and description set")
        entry["copy"] = copy_hash(it)

    def remove_step(it: dict, entry: dict, title: str) -> None:
        pl = resolve(title)
        charge("playlist_items_list", "playlistItems.list", LIST_UNITS, reserve=LIST_UNITS + DELETE_UNITS)
        found = playlist_item_ids(ctx, pl["id"], it["id"], get_auth())
        for item_id in found:
            charge("playlist_items_delete", "playlistItems.delete", DELETE_UNITS)
            delete_playlist_item(ctx, item_id, get_auth())
        ctx.say(f"  OK   {it['id']}: {'removed from' if found else 'already not in'} playlist {title!r}")
        entry.setdefault("playlists_removed", []).append(title)

    def add_step(it: dict, entry: dict, title: str) -> None:
        pl = resolve(title)
        # list (1) + insert (50); the rare HTTP 409 recovery (list 1 + insert 50) may pass the budget by 51 units
        charge("playlist_items_list", "playlistItems.list", LIST_UNITS, reserve=LIST_UNITS + PLAYLIST_INSERT_UNITS)
        if playlist_item_ids(ctx, pl["id"], it["id"], get_auth()):
            ctx.say(f"  OK   {it['id']}: already in playlist {title!r}")
        else:
            insert_into_playlist(ctx, result, pl["id"], it["id"], title, get_auth(), wait)
        entry.setdefault("playlists_added", []).append(title)

    for it in items:
        if limit:
            break
        key = key_of(it)
        entry = result["items"].setdefault(key, {}) if pending_steps(it, result["items"].get(key)) else None
        if entry is None:
            ctx.say(f"  {key}: already applied, skipped")
            continue
        if entry.get("copy") and entry["copy"] != copy_hash(it):
            ctx.say(f"  {key}: the copy changed since the last run; applying it again")
            entry.pop("snippet", None)
            entry.pop("description", None)
        for step, title in pending_steps(it, entry):
            try:
                if step == "copy":
                    copy_step(it, entry)
                elif step == "remove":
                    remove_step(it, entry, title)
                else:
                    add_step(it, entry, title)
                entry["at"] = ctx.now.astimezone(dt.timezone.utc).isoformat(timespec="seconds")
            except (DailyLimit, Budget) as exc:
                limit = str(exc)
                ctx.say(f"  LIMIT {key}: {limit}; no more calls in this run, the next run continues here")
            except (PublishError, OSError, KeyError, ValueError) as exc:
                ctx.say(f"  FAIL {key}: {step}{f' {title!r}' if title else ''}: {str(exc)[:300]}")
                failures += 1
            save_result()  # after every step: a re-run never repeats a done step
            if limit:
                break
        if not entry:
            del result["items"][key]
    complete = all(not pending_steps(it, result["items"].get(key_of(it))) for it in items)
    result["complete"] = complete
    save_result()
    table = summary_table(items, result, True, est, limit)
    ctx.say(table)
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"## YouTube metadata {tag} (live)\n\n{table}")
    limited = bool(limit) and not complete
    if failures:
        return finish(1, complete, limited)
    if limited:
        return finish(LIMIT_EXIT, complete, limited)
    return finish(0 if complete else 1, complete)


def main(argv: list[str] | None = None) -> int:
    import requests

    from .run import _with_timeout

    ap = argparse.ArgumentParser(description="Apply approved YouTube titles, descriptions and playlist moves "
                                             "(dry run unless --live)")
    ap.add_argument("--assets", type=Path, required=True, help="folder holding apply.json (and result.json)")
    ap.add_argument("--tag", required=True, help="tag of the draft release; must match apply.json")
    ap.add_argument("--max-units", type=int, default=DEFAULT_MAX_UNITS, help="stop before passing this many units "
                    f"in this run (default {DEFAULT_MAX_UNITS:,})")
    ap.add_argument("--live", action="store_true", help="really change YouTube; without it nothing is called")
    ap.add_argument("--result", type=Path, help="result file (default: <assets>/result.json)")
    ap.add_argument("--summary", type=Path, help="append a markdown summary here (the job summary in Actions)")
    ap.add_argument("--github-output", type=Path, help="append complete=true|false (and limit=true) here")
    args = ap.parse_args(argv)
    if args.max_units < 1:
        ap.error("--max-units must be at least 1")
    session = requests.Session()
    session.request = _with_timeout(session.request)
    ctx = Context(ROOT, load_config(ROOT), default_env(), session, dt.datetime.now(dt.timezone.utc), live=args.live)
    return run(ctx, args.assets, args.tag, args.max_units, args.result, args.summary, args.github_output)


if __name__ == "__main__":
    sys.exit(main())
