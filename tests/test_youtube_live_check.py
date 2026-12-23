"""publish/youtube_live_check.py: an uploaded batch is read back from YouTube and compared with what was staged.

Every HTTP call goes to a fake client; no network, no real token.
"""
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publish import youtube_live_check as lc  # noqa: E402
from publish.common import Context, load_config  # noqa: E402

TAG = "yt-example-en"
NOW = dt.datetime(2026, 12, 1, 9, 0, tzinfo=dt.timezone.utc)
ENV = {"YT_CLIENT_ID": "cid", "YT_CLIENT_SECRET": "csecret", "YT_REFRESH_TOKEN": "refresh"}
LONG = """My toy cache missed 9 of 10 lookups.

In this video
- The cache key
- The fix

Tiếng Việt
Bộ nhớ đệm trượt 9 trên 10 lần.

Chapters
0:00 A toy cache that misses
1:10 The cache key
3:00 Recap

Links
- Blog note: https://example.com/notes/cache/

Credits
- Voice model: Kokoro-82M (Apache-2.0).

Playlist: Toy list"""
SHORT = """The key had a timestamp in it.
Full video: A toy cache that misses
Playlist: Toy list
Tiếng Việt: Khóa có dấu thời gian."""


class Resp:
    def __init__(self, body=None, status=200):
        self.status_code, self._body = status, body or {}
        self.text = json.dumps(self._body)

    def json(self):
        return self._body


class FakeHTTP:
    """Serves ``videos`` and ``playlists`` like Google; ``script`` answers the first Data API calls instead."""

    def __init__(self, videos, playlists, script=(), page_size=50):
        self.videos, self.playlists, self.script, self.page_size = videos, playlists, list(script), page_size
        self.calls = []

    def post(self, url, **kw):
        assert url == "https://oauth2.googleapis.com/token", "the check is read-only"
        return Resp({"access_token": "ya29.test"})

    def get(self, url, params, headers):
        assert headers == {"Authorization": "Bearer ya29.test"}
        name = url.rsplit("/", 1)[-1]
        self.calls.append((name, params))
        if self.script:
            answer = self.script.pop(0)
            if isinstance(answer, Exception):
                raise answer
            if answer is not None:
                return answer
        if name == "videos":
            assert params["part"] == "snippet,status,contentDetails"
            ids = params["id"].split(",")
            assert len(ids) <= 50
            return Resp({"items": [{"id": i, **self.videos[i]} for i in ids if i in self.videos]})
        assert name == "playlistItems" and params["part"] == "contentDetails" and params["maxResults"] == 50
        if params["playlistId"] not in self.playlists:
            return Resp({"error": {"errors": [{"reason": "playlistNotFound"}]}}, 404)
        ids, start = self.playlists[params["playlistId"]], int(params.get("pageToken") or 0)
        body = {"items": [{"contentDetails": {"videoId": i}} for i in ids[start:start + self.page_size]]}
        if start + self.page_size < len(ids):
            body["nextPageToken"] = str(start + self.page_size)
        return Resp(body)


class Batch:
    """A staged and uploaded batch (one long video, one Short) and the channel it went to, all as it should be."""

    def __init__(self, root):
        self.root, self.assets = root, root / "batch"
        (root / "publish").mkdir()
        (root / "publish" / "config.yaml").write_text((ROOT / "publish" / "config.yaml").read_text())
        self.assets.mkdir()
        common = {"language": "en", "tags": [], "playlist": {"title": "Toy list"}}
        self.long = {"key": "example.en", "kind": "video", "path": "example.en.mp4", "video": "example.en.mp4",
                     "title": "A toy cache that misses", "description": LONG, "thumbnail": "example.en.thumb.png",
                     "publish_at": "2026-12-01T19:00:00+07:00", **common}
        self.short = {"key": "example-1.en", "kind": "short", "path": "shorts/example-1.en.mp4",
                      "video": "example-1.en.mp4", "title": "Why 9 of 10 lookups missed #Shorts",
                      "description": SHORT, "publish_at": "2026-12-02T19:00:00+07:00", **common}
        added = {"id": "PL1", "title": "Toy list", "added": True}
        self.done = {
            "example.en": {"video_id": "VIDLONG0001", "publish_at": "2026-12-01T12:00:00.000Z", "playlist": dict(added),
                           "thumbnail": {"file": "example.en.thumb.png", "set": True, "tries": 1}},
            "example-1.en": {"video_id": "VIDSHORT001", "publish_at": "2026-12-02T12:00:00.000Z",
                             "playlist": dict(added)}}
        self.videos = {
            "VIDLONG0001": self.live(self.long, "2026-12-01T12:00:00Z", {"hasCustomThumbnail": True}),
            "VIDSHORT001": self.live(self.short, "2026-12-02T12:00:00Z", {})}
        self.playlists = {"PL1": ["OTHERVIDEO1", "VIDLONG0001", "VIDSHORT001"]}
        self.waits = []

    @staticmethod
    def live(it, publish_at, details):
        return {"snippet": {"title": it["title"], "description": it["description"]},
                "status": {"privacyStatus": "private", "publishAt": publish_at}, "contentDetails": details}

    def run(self, now=NOW, script=(), page_size=50, wait=None):
        for it in (self.long, self.short):
            (self.assets / it["video"]).write_bytes(b"\x00")
        (self.assets / "example.en.thumb.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (self.assets / "manifest.json").write_text(json.dumps(
            {"version": 1, "tag": TAG, "job": "example", "items": [self.long, self.short]}))
        (self.assets / "result.json").write_text(json.dumps(
            {"version": 1, "tag": TAG, "job": "example", "complete": True, "items": self.done,
             "playlists": {"Toy list": "PL1"}, "quota": {"units": 800}}))
        self.http = FakeHTTP(self.videos, self.playlists, script, page_size)
        self.ctx = Context(self.root, load_config(self.root), dict(ENV), self.http, now)
        self.summary = self.root / "summary.md"
        code = lc.run(self.ctx, self.assets, TAG, self.summary, wait=wait or self.waits.append)
        self.result = json.loads((self.assets / "result.json").read_text())
        self.block = self.result.get("live_check")
        return code

    def failed(self, key):
        return {name for name, state in self.block["items"][key]["checks"].items() if state == "failed"}


@pytest.fixture
def batch(tmp_path):
    return Batch(tmp_path)


def test_a_good_batch_passes_with_two_units(batch):
    assert batch.run() == 0
    assert batch.block["status"] == "passed" and batch.block["attempts"] == 1 and batch.waits == []
    assert batch.block["checked_at"] == "2026-12-01T09:00:00+00:00"
    assert batch.block["items"]["example.en"] == {
        "video_id": "VIDLONG0001", "status": "passed", "problems": [],
        "checks": dict.fromkeys(["found", "schedule", "title", "staged_title", "description", "staged_description",
                                 "thumbnail", "playlist"], "ok")}
    assert [name for name, _ in batch.http.calls] == ["videos", "playlistItems"]
    assert batch.result["quota"] == {**batch.result["quota"], "units": 802, "videos_list": 1, "playlist_items_list": 1}
    assert batch.result["items"] == batch.done and batch.result["complete"] is True
    text = batch.summary.read_text()
    assert "Live check yt-example-en" in text and "**passed**" in text and "VIDSHORT001" in text
    assert not any("ya29" in line or "csecret" in line for line in batch.ctx.log)


@pytest.mark.parametrize("hours, status, ok", [
    (0, {"privacyStatus": "private", "publishAt": "2026-12-01T12:00:00Z"}, True),
    (0, {"privacyStatus": "private", "publishAt": "2026-12-01T13:00:00Z"}, False),
    (0, {"privacyStatus": "private"}, False),
    (0, {"privacyStatus": "public"}, False),                                           # public too early
    (4, {"privacyStatus": "public"}, True),                                            # its time has passed
    (4, {"privacyStatus": "unlisted"}, False),
    (4, {"privacyStatus": "private", "publishAt": "2026-12-01T12:00:00Z"}, False),     # never went public
    (3.1, {"privacyStatus": "private", "publishAt": "2026-12-01T12:00:00Z"}, True),    # 6 minutes: YouTube may be late
])
def test_privacy_and_publish_time(batch, hours, status, ok):
    batch.videos["VIDLONG0001"]["status"] = status
    assert batch.run(now=NOW + dt.timedelta(hours=hours)) == (0 if ok else 1)
    assert batch.failed("example.en") == (set() if ok else {"schedule"})


def test_a_moved_batch_is_compared_with_the_time_the_upload_sent(batch):
    batch.done["example.en"]["publish_at"] = "2026-12-05T12:00:00.000Z"
    batch.videos["VIDLONG0001"]["status"]["publishAt"] = "2026-12-05T12:00:00Z"
    assert batch.run() == 0


@pytest.mark.parametrize("which, title", [
    ("short", "Why 9 of 10 lookups missed"),   # no #Shorts
    ("short", "The cache key #Shorts"),        # a chapter of the long video
    ("short", "Recap #Shorts"),
    ("short", "#Shorts"),
    ("long", "Intro"),
    ("long", "A toy cache that misses #Shorts"),
])
def test_a_bad_title_fails_even_when_it_was_staged_like_that(batch, which, title):
    it = getattr(batch, which)
    vid = batch.done[it["key"]]["video_id"]
    it["title"] = batch.videos[vid]["snippet"]["title"] = title
    assert batch.run() == 1
    assert batch.failed(it["key"]) == {"title"}
    assert batch.waits == []  # reading again cannot change it


@pytest.mark.parametrize("cut, part", [
    ("My toy cache missed 9 of 10 lookups.\n\n", "the hook"),
    ("In this video\n- The cache key\n- The fix\n\n", "In this video"),
    ("Bộ nhớ đệm trượt 9 trên 10 lần.\n", "Tiếng Việt"),
    ("0:00 A toy cache that misses\n", "Chapters from 0:00"),
    ("Links\n- Blog note: https://example.com/notes/cache/\n\n", "Links or Sources"),
    ("Credits\n- Voice model: Kokoro-82M (Apache-2.0).\n\n", "Credits"),
    ("\n\nPlaylist: Toy list", "the Playlist line"),
])
def test_a_long_description_needs_every_template_part(batch, cut, part):
    assert cut in LONG
    batch.long["description"] = batch.videos["VIDLONG0001"]["snippet"]["description"] = LONG.replace(cut, "")
    assert batch.run() == 1
    assert batch.block["items"]["example.en"]["problems"] == [f"description: lacks {part}"]


@pytest.mark.parametrize("label", ["Full video:", "Tiếng Việt:"])
@pytest.mark.parametrize("empty", [False, True])
def test_a_short_description_needs_its_two_lines(batch, label, empty):
    lines = [label if line.startswith(label) and empty else line for line in SHORT.splitlines()
             if empty or not line.startswith(label)]
    batch.short["description"] = batch.videos["VIDSHORT001"]["snippet"]["description"] = "\n".join(lines)
    assert batch.run() == 1
    assert batch.block["items"]["example-1.en"]["problems"] == [f"description: lacks the {label} line"]


def test_text_that_is_not_the_staged_text_fails(batch):
    batch.videos["VIDLONG0001"]["snippet"]["title"] = "Another good title"
    batch.videos["VIDSHORT001"]["snippet"]["description"] = SHORT.replace("timestamp", "date")
    assert batch.run() == 1
    assert batch.failed("example.en") == {"staged_title"}
    assert batch.failed("example-1.en") == {"staged_description"}
    assert "Another good title" not in batch.summary.read_text()


def test_line_ends_and_unicode_form_do_not_matter(batch):
    import unicodedata
    text = unicodedata.normalize("NFD", LONG).replace("\n", "\r\n") + "\n"
    batch.videos["VIDLONG0001"]["snippet"]["description"] = text
    assert batch.run() == 0


def test_a_title_corrected_on_youtube_passes_the_next_check(batch):
    batch.short["title"] = "Recap #Shorts"  # staged badly; the live title is the corrected one
    assert batch.run() == 0
    assert "staged_title" not in batch.block["items"]["example-1.en"]["checks"]


def test_a_video_outside_its_playlist_fails_after_the_bounded_retries(batch):
    batch.playlists["PL1"].remove("VIDSHORT001")
    assert batch.run() == 1
    assert batch.failed("example-1.en") == {"playlist"} and batch.failed("example.en") == set()
    assert batch.waits == [10, 20, 40] and batch.block["attempts"] == 4


def test_a_deleted_playlist_fails(batch):
    batch.playlists.clear()
    assert batch.run() == 1
    assert batch.failed("example.en") == {"playlist"}


def test_playlist_pages_are_read_until_the_videos_are_found(batch):
    batch.playlists["PL1"] = [f"OTHER{i:06d}" for i in range(5)] + ["VIDLONG0001", "VIDSHORT001", "X", "Y"]
    assert batch.run(page_size=3) == 0
    assert [p.get("pageToken") for name, p in batch.http.calls if name == "playlistItems"] == [None, "3", "6"]


def test_a_missing_video_fails(batch):
    del batch.videos["VIDSHORT001"]
    assert batch.run() == 1
    assert batch.block["items"]["example-1.en"]["checks"] == {"found": "failed"}


def test_a_lagging_answer_is_read_again(batch):
    late = batch.playlists["PL1"].pop()

    def wait(seconds):
        batch.waits.append(seconds)
        batch.playlists["PL1"].append(late)

    assert batch.run(wait=wait) == 0
    assert batch.waits == [10] and batch.block["attempts"] == 2 and batch.block["status"] == "passed"


def thumbnail_state(batch, field, entry):
    batch.videos["VIDLONG0001"]["contentDetails"] = {} if field is None else {"hasCustomThumbnail": field}
    batch.done["example.en"]["thumbnail"] = {"file": "example.en.thumb.png", **entry}
    code = batch.run()
    return code, batch.block["items"]["example.en"]["checks"]["thumbnail"]


@pytest.mark.parametrize("field, entry, code, state", [
    (False, {"set": True, "tries": 1}, 1, "failed"),
    (None, {"set": True, "tries": 1}, 0, "unknown"),                       # the API did not say
    (False, {"set": False, "tries": 1, "error": "no"}, 0, "waiting"),      # the next run tries again
    (False, {"set": False, "tries": 3, "error": "no"}, 1, "failed"),       # no try left
    (None, {"set": False, "tries": 3, "error": "no"}, 1, "failed"),
    (True, {"set": False, "tries": 3, "error": "no"}, 0, "ok"),            # set by hand in Studio
])
def test_the_custom_thumbnail(batch, field, entry, code, state):
    assert thumbnail_state(batch, field, entry) == (code, state)


def test_a_long_video_staged_without_a_thumbnail_has_no_thumbnail_check(batch):
    del batch.long["thumbnail"], batch.done["example.en"]["thumbnail"]
    batch.videos["VIDLONG0001"]["contentDetails"] = {"hasCustomThumbnail": False}
    assert batch.run() == 0
    assert "thumbnail" not in batch.block["items"]["example.en"]["checks"]


def test_what_the_daily_limit_left_is_waiting_not_failed(batch):
    del batch.done["example-1.en"], batch.done["example.en"]["playlist"], batch.done["example.en"]["thumbnail"]
    batch.done["example.en"]["captions_pending"] = True
    batch.videos["VIDLONG0001"]["contentDetails"] = {"hasCustomThumbnail": False}
    assert batch.run() == 0
    assert batch.block["status"] == "waiting" and set(batch.block["items"]) == {"example.en"}
    checks = batch.block["items"]["example.en"]["checks"]
    assert {n for n, state in checks.items() if state == "waiting"} == {"thumbnail", "playlist", "captions"}
    assert "| example-1.en | - | not checked |" in batch.summary.read_text()


def test_nothing_uploaded_calls_nothing(batch):
    batch.done.clear()
    assert batch.run() == 0
    assert batch.block["status"] == "waiting" and batch.http.calls == []


def test_a_used_up_quota_is_not_checked_and_leaves_it_to_the_next_run(batch):
    limit = Resp({"error": {"errors": [{"reason": "quotaExceeded"}]}}, 403)
    assert batch.run(script=[limit]) == lc.LIMIT_EXIT
    assert batch.block["status"] == "not_checked" and "quotaExceeded" in batch.block["error"] and batch.waits == []


def test_a_passing_server_error_is_retried_and_a_lasting_one_fails(batch):
    assert batch.run(script=[Resp({}, 500), OSError("connection reset")]) == 0
    assert batch.block["attempts"] == 3 and "error" not in batch.block
    assert batch.run(script=[Resp({}, 500)] * 4) == 1
    assert batch.block["status"] == "not_checked"


def test_a_failure_found_before_the_quota_ran_out_stays_a_failure(batch):
    batch.playlists["PL1"].remove("VIDSHORT001")
    limit = Resp({"error": {"errors": [{"reason": "quotaExceeded"}]}}, 403)
    assert batch.run(script=[None, None, limit]) == 1
    assert batch.block["status"] == "failed"


def test_more_than_50_ids_take_more_calls(batch):
    ids = [f"VID{i:08d}" for i in range(60)]
    batch.run()
    batch.http.calls.clear()
    assert lc.read_videos(batch.ctx, ids, batch.result, {"Authorization": "Bearer ya29.test"}) == {}
    assert [len(p["id"].split(",")) for _, p in batch.http.calls] == [50, 10]


def test_pause_calls_nothing(batch):
    (batch.root / "PAUSE").write_text("")
    assert batch.run() == lc.LIMIT_EXIT
    assert batch.http.calls == [] and batch.block is None


# ---------------------------------------------------------------- the upload step of the workflow, with stub commands

GH = """#!/bin/bash
echo "gh $*" >> "$CALLS"
case "$1 $2" in
  "release view") echo true ;;
  "release download") while [ $# -gt 0 ]; do [ "$1" = --dir ] && echo '{}' > "$2/result.json"; shift; done ;;
  "release upload") exit "$KEEP_RC" ;;
  "release delete") ;;
  *) exit 1 ;;
esac
"""
PYTHON = """#!/bin/bash
echo "python $*" >> "$CALLS"
case "$2" in
  publish.youtube_release) while [ $# -gt 0 ]; do [ "$1" = --github-output ] && echo "complete=$COMPLETE" >> "$2"; shift; done ;;
  publish.youtube_live_check) exit "$CHECK_RC" ;;
esac
"""


@pytest.mark.parametrize("live, complete, check_rc, keep_rc, code, deleted", [
    ("true", "true", 0, 0, 0, True),
    ("true", "true", 1, 0, 1, False),     # a failed check is red and keeps the draft (with result.json) for the next one
    ("true", "true", 3, 0, 0, False),     # no quota for the check: green, the next run checks
    ("true", "true", 1, 1, 1, True),      # result.json was not kept: a kept draft would be uploaded a second time
    ("true", "false", 0, 0, 0, False),
    ("false", "false", 1, 0, 0, False),   # a dry run checks nothing
])
def test_the_workflow_keeps_the_draft_until_the_check_passes(tmp_path, live, complete, check_rc, keep_rc, code, deleted):
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "youtube-upload.yml").read_text(encoding="utf-8"))
    script = next(s["run"] for s in doc["jobs"]["upload"]["steps"] if s.get("name") == "Upload to YouTube")
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for name, text in (("gh", GH), ("python", PYTHON)):
        (stubs / name).write_text(text)
        (stubs / name).chmod(0o755)
    (tmp_path / "tags.txt").write_text(TAG + "\n")
    calls = tmp_path / "calls"
    env = {"PATH": f"{stubs}:{os.environ['PATH']}", "CALLS": str(calls), "RUNNER_TEMP": str(tmp_path), "LIVE": live,
           "GITHUB_REPOSITORY": "example/repo", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"), "PUBLISH_AT": "",
           "DEFAULT_BRANCH": "main", "COMPLETE": complete, "CHECK_RC": str(check_rc), "KEEP_RC": str(keep_rc)}
    proc = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], env=env, cwd=tmp_path,
                          capture_output=True, text=True, timeout=60)
    log = calls.read_text()
    assert proc.returncode == code, proc.stdout + proc.stderr
    assert ("release delete" in log) is deleted
    assert ("youtube_live_check" in log) is (live == "true")
    if live == "true":
        assert log.index("youtube_release") < log.index("youtube_live_check") < log.index("release upload")
