"""publish/youtube_release.py: a staged batch from a draft release goes to YouTube as private + publishAt.

Every HTTP call goes to a fake client; no network, no real token.
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publish import youtube_release as yr  # noqa: E402
from publish.common import Context, load_config  # noqa: E402

TZ = dt.timezone(dt.timedelta(hours=7))
NOW = dt.datetime(2026, 11, 26, 9, 0, tzinfo=TZ)
ENV = {"YT_CLIENT_ID": "cid", "YT_CLIENT_SECRET": "csecret", "YT_REFRESH_TOKEN": "refresh"}
TAG = "yt-example-en"


class Resp:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body or {}, headers or {}
        self.text = json.dumps(self._body)

    def json(self):
        return self._body


def limit_resp(status, reason):
    message = "The user has exceeded the number of videos they may upload." if reason == "uploadLimitExceeded" \
        else "The request cannot be completed because you have exceeded your quota."
    return Resp(status, {"error": {"code": status, "message": message,
                                   "errors": [{"message": message, "domain": "youtube", "reason": reason}]}})


class FakeHTTP:
    """Answers like Google does; counts uploads so each video gets its own id."""

    def __init__(self, fail_upload_of=None, fail_captions=False, playlists=None, page_size=50, fail_playlist_add=False,
                 uploads_left=None, captions_limit=False, playlist_limit=False, conflicts=0, conflict_adds=False,
                 thumbnail=None):
        self.thumbnail = thumbnail  # what thumbnails.set answers instead of 200
        self.calls, self.uploads = [], 0
        # the first ``conflicts`` playlistItems.insert calls answer 409; with conflict_adds the video lands anyway
        self.conflicts, self.conflict_adds = conflicts, conflict_adds
        self.fail_upload_of, self.fail_captions = fail_upload_of, fail_captions
        # daily limits, answered the way Google does: error.errors[].reason
        self.uploads_left, self.captions_limit, self.playlist_limit = uploads_left, captions_limit, playlist_limit
        # the channel's playlists: [{"id", "title", "videos": [...]}], served page_size at a time
        self.playlists = playlists if playlists is not None else []
        self.page_size, self.fail_playlist_add = page_size, fail_playlist_add

    def _playlists(self, method, kw):
        params = kw.get("params") or {}
        if method == "GET":
            assert params["mine"] == "true" and params["part"] == "snippet" and params["maxResults"] == 50
            start = int(params.get("pageToken") or 0)
            page = self.playlists[start:start + self.page_size]
            body = {"items": [{"id": p["id"], "snippet": {"title": p["title"]}} for p in page]}
            if start + self.page_size < len(self.playlists):
                body["nextPageToken"] = str(start + self.page_size)
            return Resp(200, body)
        body = json.loads(kw["data"])
        new = {"id": f"PL{len(self.playlists) + 1:04d}", "title": body["snippet"]["title"], "videos": [], "body": body}
        self.playlists.append(new)
        return Resp(200, {"id": new["id"]})

    def _playlist_items(self, method, kw):
        if method == "GET":
            params = kw["params"]
            pl = next((p for p in self.playlists if p["id"] == params["playlistId"]), None)
            if pl is None:
                return Resp(404, {"error": "playlistNotFound"})
            return Resp(200, {"items": [{"id": "item"}] if params["videoId"] in pl["videos"] else []})
        if self.playlist_limit:
            return limit_resp(403, "quotaExceeded")
        if self.fail_playlist_add:
            return Resp(403, {"error": "quotaExceeded"})
        snippet = json.loads(kw["data"])["snippet"]
        assert snippet["resourceId"]["kind"] == "youtube#video"
        if self.conflicts:
            self.conflicts -= 1
            if self.conflict_adds:
                next(p for p in self.playlists if p["id"] == snippet["playlistId"])["videos"].append(
                    snippet["resourceId"]["videoId"])
            return Resp(409, {"error": {"code": 409, "message": "Requested entity already exists",
                                        "errors": [{"reason": "conflict", "domain": "youtube"}]}})
        next(p for p in self.playlists if p["id"] == snippet["playlistId"])["videos"].append(snippet["resourceId"]["videoId"])
        return Resp(200, {"id": "item-new"})

    def _handle(self, method, url, **kw):
        self.calls.append((method, url, kw))
        if url.endswith("/youtube/v3/playlistItems"):
            return self._playlist_items(method, kw)
        if url.endswith("/youtube/v3/playlists"):
            return self._playlists(method, kw)
        if url.endswith("/upload/youtube/v3/thumbnails/set"):
            return self.thumbnail or Resp(200, {"kind": "youtube#thumbnailSetResponse"})
        if "oauth2.googleapis.com" in url:
            return Resp(200, {"access_token": "ya29.test"})
        if "uploadType=resumable" in url:
            body = json.loads(kw["data"])
            if self.fail_upload_of and body["snippet"]["title"] == self.fail_upload_of:
                return Resp(403, {"error": "quotaExceeded"})
            if self.uploads_left is not None:
                if self.uploads_left <= 0:
                    return limit_resp(400, "uploadLimitExceeded")
                self.uploads_left -= 1
            return Resp(200, {}, {"Location": "https://upload.youtube.test/session"})
        if "upload.youtube.test" in url:
            self.uploads += 1
            return Resp(201, {"id": f"VID{self.uploads:08d}"})
        if "/captions" in url and self.captions_limit:
            return limit_resp(403, "quotaExceeded")
        if "/captions" in url:
            return Resp(500, {"error": "boom"}) if self.fail_captions else Resp(200, {"id": "cap1"})
        raise AssertionError(f"unexpected call {method} {url}")

    def post(self, url, **kw):
        return self._handle("POST", url, **kw)

    def put(self, url, **kw):
        return self._handle("PUT", url, **kw)

    def get(self, url, **kw):
        return self._handle("GET", url, **kw)

    def playlist_calls(self):
        return [(m, u.rsplit("/", 1)[-1]) for m, u, _ in self.calls if "/playlist" in u]

    def urls(self):
        return [u for _, u, _ in self.calls]

    def bodies(self):
        return [json.loads(kw["data"]) for _, u, kw in self.calls if "uploadType=resumable" in u]


def item(key, kind="video", publish_at="2026-12-01T19:00:00+07:00", captions=True, **extra):
    name = key.split("/")[-1]
    return {"key": key, "kind": kind, "path": ("shorts/" if kind == "short" else "") + f"{name}.mp4",
            "video": f"{name}.mp4", "captions": f"{name}.srt" if captions else None,
            "title": f"Title of {name}", "description": f"About {name}.",
            "tags": ["rag", "toy example"], "language": "en", "publish_at": publish_at, **extra}


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "publish").mkdir()
    (tmp_path / "publish" / "config.yaml").write_text((ROOT / "publish" / "config.yaml").read_text())
    return tmp_path


def stage(tmp_path, items, tag=TAG, job="example"):
    assets = tmp_path / "batch"
    assets.mkdir(exist_ok=True)
    for it in items:
        (assets / it["video"]).write_bytes(b"\x00" * 1024)
        if it.get("captions"):
            (assets / it["captions"]).write_text("1\n00:00:00,000 --> 00:00:02,000\nHi\n")
    (assets / "manifest.json").write_text(json.dumps({"version": 1, "tag": tag, "job": job, "items": items}))
    return assets


def ctx_for(repo, live=True, http=None, now=NOW):
    return Context(repo, load_config(repo), dict(ENV), http or FakeHTTP(), now, live=live)


def batch():
    return [item("example.en"), item("example-1.en", kind="short", publish_at="2026-12-02T19:00:00+07:00")]


def test_dry_run_calls_nothing_and_writes_no_result(repo):
    assets = stage(repo, batch())
    ctx = ctx_for(repo, live=False)
    out = repo / "gh-output"
    assert yr.run(ctx, assets, TAG, github_output=out) == 0
    assert ctx.http.calls == []
    assert not (assets / "result.json").exists()
    assert out.read_text() == "complete=false\n"
    assert any("DRY RUN example.en" in line for line in ctx.log)


def test_live_uploads_private_with_publish_at_captions_and_logs_quota(repo):
    assets = stage(repo, batch())
    ctx = ctx_for(repo)
    out, summary = repo / "gh-output", repo / "summary.md"
    assert yr.run(ctx, assets, TAG, summary=summary, github_output=out) == 0
    bodies = ctx.http.bodies()
    assert [b["status"]["privacyStatus"] for b in bodies] == ["private", "private"]
    assert [b["status"]["publishAt"] for b in bodies] == ["2026-12-01T12:00:00.000Z", "2026-12-02T12:00:00.000Z"]
    assert bodies[0]["snippet"]["defaultLanguage"] == "en" and bodies[0]["snippet"]["categoryId"] == "28"
    assert bodies[0]["status"]["containsSyntheticMedia"] is False
    assert bodies[0]["snippet"]["tags"] == ["rag", "toy example"]
    assert sum("/captions" in u for u in ctx.http.urls()) == 2
    assert sum("oauth2" in u for u in ctx.http.urls()) == 1
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True and result["job"] == "example" and result["tag"] == TAG
    assert result["items"]["example.en"]["video_id"] == "VID00000001"
    assert result["items"]["example.en"]["url"] == "https://www.youtube.com/watch?v=VID00000001"
    assert result["items"]["example-1.en"]["url"] == "https://www.youtube.com/shorts/VID00000002"
    assert result["items"]["example-1.en"]["path"] == "shorts/example-1.en.mp4"
    assert result["quota"] == {"videos_insert": 2, "captions_insert": 2, "playlists_list": 0, "playlists_insert": 0,
                               "playlist_items_list": 0, "playlist_items_insert": 0, "units": 800}
    assert out.read_text() == "complete=true\n"
    text = summary.read_text()
    assert "VID00000001" in text and "800 units" in text and "Complete: yes" in text
    assert any("quota: videos.insert" in line for line in ctx.log)
    assert not any("ya29" in line or "refresh" in line for line in ctx.log)


def test_rerun_skips_items_already_uploaded(repo):
    assets = stage(repo, batch())
    first = FakeHTTP(fail_upload_of="Title of example-1.en")
    assert yr.run(ctx_for(repo, http=first), assets, TAG) == 1
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is False and set(result["items"]) == {"example.en"}
    second = FakeHTTP()
    out = repo / "gh-output"
    assert yr.run(ctx_for(repo, http=second), assets, TAG, github_output=out) == 0
    assert [b["snippet"]["title"] for b in second.bodies()] == ["Title of example-1.en"]
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True and result["items"]["example.en"]["video_id"] == "VID00000001"
    assert result["quota"]["videos_insert"] == 2
    assert out.read_text() == "complete=true\n"


def test_refused_captions_keep_the_video_and_count_the_quota(repo):
    assets = stage(repo, [item("example.en")])
    ctx = ctx_for(repo, http=FakeHTTP(fail_captions=True))
    assert yr.run(ctx, assets, TAG) == 0
    result = json.loads((assets / "result.json").read_text())
    assert result["items"]["example.en"]["captions"] is False and result["complete"] is True
    assert result["quota"]["units"] == 400
    assert any("WARN example.en: captions were refused" in line for line in ctx.log)


@pytest.mark.parametrize("extra, flag", [({}, False), ({"synthetic_media": False}, False),
                                         ({"synthetic_media": True}, True)])
def test_synthetic_media_is_optional_and_passed_through(repo, extra, flag):
    assets = stage(repo, [item("example.en", **extra)])
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 0
    assert [b["status"]["containsSyntheticMedia"] for b in ctx.http.bodies()] == [flag]


def test_past_publish_time_is_refused_and_publish_at_moves_the_batch(repo):
    assets = stage(repo, batch())
    late = ctx_for(repo, now=dt.datetime(2026, 12, 1, 20, 0, tzinfo=TZ))
    assert yr.run(late, assets, TAG) == 1
    assert [b["snippet"]["title"] for b in late.http.bodies()] == ["Title of example-1.en"]
    assert any("FAIL example.en: publish time" in line for line in late.log)
    (assets / "result.json").unlink(missing_ok=True)
    moved = ctx_for(repo, now=dt.datetime(2026, 12, 1, 20, 0, tzinfo=TZ))
    assert yr.run(moved, assets, TAG, publish_at="2026-12-08T19:00:00+07:00") == 0
    assert [b["status"]["publishAt"] for b in moved.http.bodies()] == ["2026-12-08T12:00:00.000Z", "2026-12-09T12:00:00.000Z"]


def test_a_stale_batch_run_by_tag_fails_and_calls_nothing(repo):
    """The queue leaves a stale batch out (youtube_queue); one started by hand must still fail."""
    assets = stage(repo, batch())
    late = ctx_for(repo, now=dt.datetime(2027, 1, 1, tzinfo=TZ))
    assert yr.run(late, assets, TAG) == 1
    assert late.http.bodies() == [] and sum("not back-posting" in line for line in late.log) == 2


@pytest.mark.parametrize("change, message", [
    ({"title": "x" * 101}, "title must be"),
    ({"title": "a <b>"}, "title must be"),
    ({"description": "x" * 5001}, "description must be"),
    ({"synthetic_media": None}, "synthetic_media must be true or false when present (got null)"),
    ({"synthetic_media": "yes"}, "synthetic_media must be true or false when present (got \"yes\")"),
    ({"synthetic_media": 1}, "synthetic_media must be true or false when present (got 1)"),
    ({"publish_at": "2026-12-01T19:00:00"}, "no UTC offset"),
    ({"video": "../x.mp4"}, "video must be"),
    ({"captions": "missing.srt"}, "missing.srt is not among the release assets"),
    ({"tags": ["a,b"]}, "tags must be"),
    ({"language": "English"}, "language must be"),
    ({"path": "/abs/x.mp4"}, "path must be"),
    ({"kind": "live"}, "kind must be"),
])
def test_manifest_problems_stop_before_any_call(repo, change, message):
    it = item("example.en")
    assets = stage(repo, [it])
    data = json.loads((assets / "manifest.json").read_text())
    data["items"][0].update(change)
    (assets / "manifest.json").write_text(json.dumps(data))
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 1
    assert ctx.http.calls == []
    assert any(message in line for line in ctx.log), ctx.log


def test_tag_mismatch_and_foreign_result_are_refused(repo):
    assets = stage(repo, [item("example.en")])
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, "yt-other-en") == 1 and ctx.http.calls == []
    (assets / "result.json").write_text(json.dumps({"tag": "yt-other-en", "job": "example", "items": {}}))
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 1 and ctx.http.calls == []
    assert any("another batch" in line for line in ctx.log)


def test_pause_file_stops_before_any_call(repo):
    assets = stage(repo, [item("example.en")])
    (repo / "PAUSE").write_text("")
    ctx = ctx_for(repo)
    out = repo / "gh-output"
    assert yr.run(ctx, assets, TAG, github_output=out) == 1
    assert ctx.http.calls == [] and out.read_text() == "complete=false\n"


def test_missing_secret_fails_without_upload_or_leak(repo):
    assets = stage(repo, [item("example.en")])
    ctx = Context(repo, load_config(repo), {}, FakeHTTP(), NOW, live=True)
    assert yr.run(ctx, assets, TAG) == 1
    assert ctx.http.calls == []
    assert any("secret YT_CLIENT_ID is not set" in line for line in ctx.log)


def test_tags_length_counts_quotes_and_commas():
    assert yr.tags_length(["a", "b c"]) == 1 + 5 + 1


# --- playlists -------------------------------------------------------------------------------------------------------

PLAYLIST = {"title": "Example playlist", "description": "Toy example videos.", "privacy": "public"}


def playlist_batch(**pl):
    block = {**PLAYLIST, **pl}
    return [item("example.en", playlist=block),
            item("example-1.en", kind="short", publish_at="2026-12-02T19:00:00+07:00", playlist=block)]


def test_playlist_found_by_exact_title_adds_both_videos(repo):
    assets = stage(repo, playlist_batch())
    http = FakeHTTP(playlists=[{"id": "PL-other", "title": "Example playlist 2", "videos": []},
                               {"id": "PL-yes", "title": "Example playlist", "videos": []}])
    ctx = ctx_for(repo, http=http)
    summary = repo / "summary.md"
    assert yr.run(ctx, assets, TAG, summary=summary) == 0
    assert http.playlists[1]["videos"] == ["VID00000001", "VID00000002"]
    assert http.playlists[0]["videos"] == [] and len(http.playlists) == 2
    # one search for the batch (the id is kept), then a membership check and an insert per video
    assert http.playlist_calls() == [("GET", "playlists"), ("GET", "playlistItems"), ("POST", "playlistItems"),
                                     ("GET", "playlistItems"), ("POST", "playlistItems")]
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True and result["playlists"] == {"Example playlist": "PL-yes"}
    assert result["items"]["example.en"]["playlist"] == {"id": "PL-yes", "title": "Example playlist", "added": True}
    q = result["quota"]
    assert (q["playlists_list"], q["playlists_insert"], q["playlist_items_list"], q["playlist_items_insert"]) == (1, 0, 2, 2)
    assert q["units"] == 800 + 1 + 2 * 1 + 2 * 50
    assert any("quota: playlists.list, 1 unit" == line.strip() for line in ctx.log)
    assert any("quota: playlistItems.insert, 50 units" == line.strip() for line in ctx.log)
    assert "Example playlist (added)" in summary.read_text()


def test_missing_playlist_is_created_once_with_its_privacy(repo):
    assets = stage(repo, playlist_batch(privacy="unlisted"))
    http = FakeHTTP(playlists=[{"id": "PL-other", "title": "Something else", "videos": []}])
    ctx = ctx_for(repo, http=http)
    assert yr.run(ctx, assets, TAG) == 0
    assert [p["title"] for p in http.playlists] == ["Something else", "Example playlist"]
    created = http.playlists[1]
    assert created["body"] == {"snippet": {"title": "Example playlist", "description": "Toy example videos.",
                                           "defaultLanguage": "en"}, "status": {"privacyStatus": "unlisted"}}
    assert created["videos"] == ["VID00000001", "VID00000002"]
    # the new playlist is empty, so the first add needs no check; the Short is checked
    assert http.playlist_calls() == [("GET", "playlists"), ("POST", "playlists"), ("POST", "playlistItems"),
                                     ("GET", "playlistItems"), ("POST", "playlistItems")]
    q = json.loads((assets / "result.json").read_text())["quota"]
    assert (q["playlists_list"], q["playlists_insert"], q["playlist_items_list"], q["playlist_items_insert"]) == (1, 1, 1, 2)
    assert q["units"] == 800 + 1 + 50 + 1 + 2 * 50
    assert any("quota: playlists.insert, 50 units" == line.strip() for line in ctx.log)


def test_privacy_defaults_to_public(repo):
    assets = stage(repo, [item("example.en", playlist={"title": "Example playlist"})])
    http = FakeHTTP()
    assert yr.run(ctx_for(repo, http=http), assets, TAG) == 0
    assert http.playlists[0]["body"]["status"] == {"privacyStatus": "public"}
    assert http.playlists[0]["body"]["snippet"]["description"] == ""


def test_video_already_in_playlist_is_not_added_again(repo):
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    http = FakeHTTP(playlists=[{"id": "PL-yes", "title": "Example playlist", "videos": ["VID00000001"]}])
    ctx = ctx_for(repo, http=http)
    assert yr.run(ctx, assets, TAG) == 0
    assert http.playlists[0]["videos"] == ["VID00000001"]
    assert http.playlist_calls() == [("GET", "playlists"), ("GET", "playlistItems")]
    assert any("already in playlist" in line for line in ctx.log)
    assert json.loads((assets / "result.json").read_text())["items"]["example.en"]["playlist"]["added"] is True


def test_rerun_after_a_failed_add_retries_only_the_playlist_step(repo):
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    first = FakeHTTP(fail_playlist_add=True)
    out = repo / "gh-output"
    assert yr.run(ctx_for(repo, http=first), assets, TAG, github_output=out) == 1
    assert out.read_text() == "complete=false\n"
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is False and result["playlists"] == {"Example playlist": "PL0001"}
    assert "playlist" not in result["items"]["example.en"]
    # the second run sees a channel where the playlist exists (YouTube kept it) and finds it in result.json
    second = FakeHTTP(playlists=first.playlists)
    out.unlink()
    assert yr.run(ctx_for(repo, http=second), assets, TAG, github_output=out) == 0
    assert second.bodies() == []  # no second upload
    assert second.playlist_calls() == [("GET", "playlistItems"), ("POST", "playlistItems")]  # no search, no new playlist
    assert len(second.playlists) == 1 and second.playlists[0]["videos"] == ["VID00000001"]
    assert out.read_text() == "complete=true\n"
    # a third run calls nothing at all
    third = FakeHTTP(playlists=second.playlists)
    assert yr.run(ctx_for(repo, http=third), assets, TAG) == 0
    assert third.calls == []



def run_new_playlist(repo, http):
    """One video into a playlist the run creates; returns (exit code, ctx, waits, result.json)."""
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    ctx, waits = ctx_for(repo, http=http), []
    code = yr.run(ctx, assets, TAG, wait=waits.append)
    return code, ctx, waits, json.loads((assets / "result.json").read_text())


def playlist_quota(result):
    q = result["quota"]
    return q["playlists_list"], q["playlists_insert"], q["playlist_items_list"], q["playlist_items_insert"], q["units"]


def test_insert_409_then_listed_counts_as_added(repo):
    http = FakeHTTP(conflicts=1, conflict_adds=True)
    code, ctx, waits, result = run_new_playlist(repo, http)
    assert code == 0 and result["complete"] is True and waits == []
    assert http.playlist_calls() == [("GET", "playlists"), ("POST", "playlists"), ("POST", "playlistItems"),
                                     ("GET", "playlistItems")]
    assert http.playlists[0]["videos"] == ["VID00000001"]
    assert result["items"]["example.en"]["playlist"] == {"id": "PL0001", "title": "Example playlist", "added": True}
    # 400 captions + 1 playlists.list + 50 playlists.insert + 50 playlistItems.insert + 1 playlistItems.list
    assert playlist_quota(result) == (1, 1, 1, 1, 502)
    assert any("answered HTTP 409; checking whether VID00000001" in line for line in ctx.log)
    assert any("is in playlist 'Example playlist' after the 409" in line for line in ctx.log)


def test_insert_409_then_not_listed_waits_and_inserts_once_more(repo):
    http = FakeHTTP(conflicts=1)
    code, ctx, waits, result = run_new_playlist(repo, http)
    assert code == 0 and result["complete"] is True
    assert waits == [yr.CONFLICT_RETRY_SECONDS]
    assert http.playlist_calls() == [("GET", "playlists"), ("POST", "playlists"), ("POST", "playlistItems"),
                                     ("GET", "playlistItems"), ("POST", "playlistItems")]
    assert http.playlists[0]["videos"] == ["VID00000001"]
    assert result["items"]["example.en"]["playlist"]["added"] is True
    assert playlist_quota(result) == (1, 1, 1, 2, 552)
    assert any(f"waiting {yr.CONFLICT_RETRY_SECONDS} s, then inserting once more" in line for line in ctx.log)
    assert any("VID00000001 added to playlist" in line for line in ctx.log)


def test_insert_409_twice_leaves_the_batch_incomplete(repo):
    http = FakeHTTP(conflicts=2)
    out = repo / "gh-output"
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    ctx, waits = ctx_for(repo, http=http), []
    assert yr.run(ctx, assets, TAG, github_output=out, wait=waits.append) == 1
    result = json.loads((assets / "result.json").read_text())
    assert waits == [yr.CONFLICT_RETRY_SECONDS] and http.conflicts == 0
    assert result["complete"] is False and out.read_text() == "complete=false\n"
    assert result["playlists"] == {"Example playlist": "PL0001"} and "playlist" not in result["items"]["example.en"]
    assert http.playlists[0]["videos"] == []
    assert playlist_quota(result) == (1, 1, 1, 2, 552)
    assert any("FAIL example.en" in line and "playlist step failed" in line for line in ctx.log)
    # the re-run retries only the playlist step, as after any failed add
    again = FakeHTTP(playlists=http.playlists)
    assert yr.run(ctx_for(repo, http=again), assets, TAG) == 0
    assert again.playlist_calls() == [("GET", "playlistItems"), ("POST", "playlistItems")]


def test_other_insert_errors_are_not_retried(repo):
    http = FakeHTTP(fail_playlist_add=True)
    code, ctx, waits, result = run_new_playlist(repo, http)
    assert code == 1 and waits == []
    assert http.playlist_calls() == [("GET", "playlists"), ("POST", "playlists"), ("POST", "playlistItems")]
    assert playlist_quota(result) == (1, 1, 0, 1, 501)

def test_rerun_without_the_playlist_id_does_not_add_twice(repo):
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    http = FakeHTTP()
    assert yr.run(ctx_for(repo, http=http), assets, TAG) == 0
    result = json.loads((assets / "result.json").read_text())
    del result["playlists"]  # an older result.json, or a lost id
    result["quota"] = {"videos_insert": 1, "captions_insert": 1, "units": 400}  # result.json before playlists
    del result["items"]["example.en"]["playlist"]
    (assets / "result.json").write_text(json.dumps(result))
    again = FakeHTTP(playlists=http.playlists)
    assert yr.run(ctx_for(repo, http=again), assets, TAG) == 0
    assert again.playlist_calls() == [("GET", "playlists"), ("GET", "playlistItems")]
    assert len(again.playlists) == 1 and again.playlists[0]["videos"] == ["VID00000001"]


def test_playlist_search_follows_every_page(repo):
    others = [{"id": f"PL-{n:03d}", "title": f"Other {n}", "videos": []} for n in range(120)]
    target = {"id": "PL-last", "title": "Example playlist", "videos": []}
    assets = stage(repo, [item("example.en", playlist=PLAYLIST)])
    http = FakeHTTP(playlists=[*others, target])
    ctx = ctx_for(repo, http=http)
    assert yr.run(ctx, assets, TAG) == 0
    pages = [kw["params"].get("pageToken") for m, u, kw in http.calls if m == "GET" and u.endswith("/playlists")]
    assert pages == [None, "50", "100"]
    assert target["videos"] == ["VID00000001"] and len(http.playlists) == 121
    assert json.loads((assets / "result.json").read_text())["quota"]["playlists_list"] == 3


def test_items_without_playlist_make_no_playlist_call(repo):
    assets = stage(repo, batch())
    http = FakeHTTP()
    assert yr.run(ctx_for(repo, http=http), assets, TAG) == 0
    assert http.playlist_calls() == []
    result = json.loads((assets / "result.json").read_text())
    assert "playlist" not in result["items"]["example.en"] and result["quota"]["units"] == 800


def test_dry_run_prints_the_playlist_plan_and_calls_nothing(repo):
    assets = stage(repo, playlist_batch())
    ctx = ctx_for(repo, live=False)
    assert yr.run(ctx, assets, TAG) == 0
    assert ctx.http.calls == [] and not (assets / "result.json").exists()
    plans = [line for line in ctx.log if "playlist 'Example playlist': find it by title" in line]
    assert len(plans) == 2 and "create it as public if missing" in plans[0]


@pytest.mark.parametrize("playlist, message", [
    ("Example playlist", "playlist must be an object"),
    ({"description": "no title"}, "playlist.title must be"),
    ({"title": " padded "}, "playlist.title must be"),
    ({"title": "x" * 151}, "playlist.title must be"),
    ({"title": "a <b>"}, "playlist.title must be"),
    ({"title": "ok", "description": "x" * 5001}, "playlist.description must be"),
    ({"title": "ok", "privacy": "secret"}, "playlist.privacy must be one of"),
    ({"title": "ok", "id": "PL1"}, "unknown field(s) id"),
])
def test_bad_playlist_block_stops_before_any_call(repo, playlist, message):
    assets = stage(repo, [item("example.en", playlist=playlist)])
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 1
    assert ctx.http.calls == []
    assert any(message in line for line in ctx.log), ctx.log


def test_kept_playlist_id_that_was_deleted_is_searched_again(repo):
    assets = stage(repo, playlist_batch())
    first = FakeHTTP(fail_playlist_add=True)
    assert yr.run(ctx_for(repo, http=first), assets, TAG) == 1  # PL0001 created and kept, nothing added
    # the playlist was deleted in Studio before the re-run; a same-titled one exists under a new id
    second = FakeHTTP(playlists=[{"id": "PL-new", "title": "Example playlist", "videos": []}])
    ctx = ctx_for(repo, http=second)
    assert yr.run(ctx, assets, TAG) == 0
    assert second.playlists[0]["videos"] == ["VID00000001", "VID00000002"] and len(second.playlists) == 1
    assert json.loads((assets / "result.json").read_text())["playlists"] == {"Example playlist": "PL-new"}
    assert any("no longer exists" in line for line in ctx.log)


# --- daily limits ----------------------------------------------------------------------------------------------------


def three():
    return [item("example.en"), item("example-1.en", kind="short", publish_at="2026-12-02T19:00:00+07:00"),
            item("example-2.en", kind="short", publish_at="2026-12-03T19:00:00+07:00")]


def test_upload_limit_stops_green_and_the_next_run_continues(repo):
    assets = stage(repo, three())
    first = FakeHTTP(uploads_left=1)
    out, summary = repo / "gh-output", repo / "summary.md"
    ctx = ctx_for(repo, http=first)
    assert yr.run(ctx, assets, TAG, summary=summary, github_output=out) == yr.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n"
    # one upload went through, the second was refused, the third was never tried
    assert [b["snippet"]["title"] for b in first.bodies()] == ["Title of example.en", "Title of example-1.en"]
    assert sum("upload.youtube.test" in u for u in first.urls()) == 1
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is False and set(result["items"]) == {"example.en"}
    assert result["quota"]["videos_insert"] == 1
    assert any(line.startswith("  LIMIT example-1.en: not uploaded") for line in ctx.log)
    assert not any("FAIL" in line for line in ctx.log)
    text = summary.read_text()
    assert "uploadLimitExceeded" in text and "2 item(s) wait for the next run: example-1.en, example-2.en" in text
    # the next day
    second = FakeHTTP()
    out.unlink()
    assert yr.run(ctx_for(repo, http=second), assets, TAG, github_output=out) == 0
    assert [b["snippet"]["title"] for b in second.bodies()] == ["Title of example-1.en", "Title of example-2.en"]
    assert out.read_text() == "complete=true\n"
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True and result["items"]["example.en"]["video_id"] == "VID00000001"


def test_quota_limit_on_captions_keeps_them_pending_for_the_next_run(repo):
    assets = stage(repo, three())
    first = FakeHTTP(captions_limit=True)
    out = repo / "gh-output"
    ctx = ctx_for(repo, http=first)
    assert yr.run(ctx, assets, TAG, github_output=out) == yr.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n"
    assert len(first.bodies()) == 1  # no more uploads after the limit
    result = json.loads((assets / "result.json").read_text())
    entry = result["items"]["example.en"]
    assert entry["captions"] is False and entry["captions_pending"] is True and result["complete"] is False
    second = FakeHTTP()
    out.unlink()
    ctx = ctx_for(repo, http=second)
    assert yr.run(ctx, assets, TAG, github_output=out) == 0
    # captions for the first video, then the two remaining items in full; the first video is not uploaded again
    assert [b["snippet"]["title"] for b in second.bodies()] == ["Title of example-1.en", "Title of example-2.en"]
    assert sum("/captions" in u for u in second.urls()) == 3
    entry = json.loads((assets / "result.json").read_text())["items"]["example.en"]
    assert entry["captions"] is True and "captions_pending" not in entry
    assert any("finishing captions" in line for line in ctx.log)
    assert out.read_text() == "complete=true\n"


def test_quota_limit_in_the_playlist_step_is_not_a_failure(repo):
    assets = stage(repo, playlist_batch())
    first = FakeHTTP(playlist_limit=True)
    out = repo / "gh-output"
    assert yr.run(ctx_for(repo, http=first), assets, TAG, github_output=out) == yr.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n"
    assert len(first.bodies()) == 1
    second = FakeHTTP(playlists=first.playlists)
    second.uploads = 1  # a new id for the Short
    out.unlink()
    assert yr.run(ctx_for(repo, http=second), assets, TAG, github_output=out) == 0
    assert out.read_text() == "complete=true\n"
    ids = [e["video_id"] for e in json.loads((assets / "result.json").read_text())["items"].values()]
    assert second.playlists[0]["videos"] == ids and len(ids) == 2
    assert len(second.bodies()) == 1  # only the Short; the first video is not uploaded again


def test_limit_with_another_failure_is_still_red(repo):
    items = three()
    items[0]["publish_at"] = "2026-11-25T19:00:00+07:00"  # in the past: refused
    assets = stage(repo, items)
    out = repo / "gh-output"
    assert yr.run(ctx_for(repo, http=FakeHTTP(uploads_left=0)), assets, TAG, github_output=out) == 1
    assert out.read_text() == "complete=false\nlimit=true\n"


def test_dry_run_of_a_batch_cut_by_the_limit_shows_what_is_left(repo):
    assets = stage(repo, three())
    assert yr.run(ctx_for(repo, http=FakeHTTP(captions_limit=True)), assets, TAG) == yr.LIMIT_EXIT
    ctx = ctx_for(repo, live=False)
    assert yr.run(ctx, assets, TAG) == 0
    assert ctx.http.calls == []
    assert any("DRY RUN example.en: already uploaded as VID00000001; would finish captions" in line for line in ctx.log)
    assert any("DRY RUN example-1.en" in line for line in ctx.log)


# --- thumbnails ------------------------------------------------------------------------------------------------------

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
FORBIDDEN = Resp(403, {"error": {"code": 403, "message": "The authenticated user may not set custom thumbnails.",
                                 "errors": [{"reason": "forbidden", "domain": "youtube.thumbnail"}]}})


def thumb_stage(repo, data=PNG, name="example.en.thumb.png", **extra):
    items = batch()
    items[0].update(thumbnail=name, **extra)
    assets = stage(repo, items)
    (assets / name).write_bytes(data)
    return assets


def thumb_calls(http):
    return [(m, kw) for m, u, kw in http.calls if "/thumbnails/" in u]


def test_thumbnail_is_set_once_on_the_long_video(repo):
    assets = thumb_stage(repo)
    ctx = ctx_for(repo)
    out, summary = repo / "gh-output", repo / "summary.md"
    assert yr.run(ctx, assets, TAG, summary=summary, github_output=out) == 0
    [(method, kw)] = thumb_calls(ctx.http)
    assert method == "POST" and kw["params"] == {"videoId": "VID00000001", "uploadType": "media"}
    assert kw["data"] == PNG and kw["headers"]["Content-Type"] == "image/png"
    assert kw["headers"]["Authorization"] == "Bearer ya29.test"
    result = json.loads((assets / "result.json").read_text())
    assert result["items"]["example.en"]["thumbnail"] == {"file": "example.en.thumb.png", "set": True, "tries": 1}
    assert "thumbnail" not in result["items"]["example-1.en"]
    assert result["quota"]["thumbnails_set"] == 1 and result["quota"]["units"] == 850
    assert out.read_text() == "complete=true\n"
    text = summary.read_text()
    assert "| playlist | thumbnail |" in text and "| - | set |" in text and "1 thumbnails.set" in text


def test_refused_thumbnail_keeps_the_run_green_and_the_rerun_tries_only_it(repo):
    assets = thumb_stage(repo)
    out, summary = repo / "gh-output", repo / "summary.md"
    ctx = ctx_for(repo, http=FakeHTTP(thumbnail=FORBIDDEN))
    assert yr.run(ctx, assets, TAG, summary=summary, github_output=out) == 0
    assert len(ctx.http.bodies()) == 2  # the Short went up too
    assert out.read_text() == "complete=false\n"  # the draft stays, so a later run has the picture
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True  # finish-upload may go on: every video is up
    got = result["items"]["example.en"]["thumbnail"]
    assert got["set"] is False and got["tries"] == 1 and "HTTP 403" in got["error"]
    text = summary.read_text()
    assert "| refused |" in text and "Thumbnail of example.en (VID00000001) refused, try 1 of 3" in text
    assert "the next run tries again" in text and "Complete: yes" in text
    assert not any("FAIL" in line for line in ctx.log)
    # a dry run says what is left; the next live run, after the publish time, sets only the thumbnail
    dry = ctx_for(repo, live=False)
    assert yr.run(dry, assets, TAG) == 0 and dry.http.calls == []
    assert any("already uploaded as VID00000001; would finish thumbnail" in line for line in dry.log)
    out.unlink()
    late = ctx_for(repo, now=dt.datetime(2026, 12, 5, 9, 0, tzinfo=TZ))
    assert yr.run(late, assets, TAG, github_output=out) == 0
    assert late.http.bodies() == [] and len(thumb_calls(late.http)) == 1
    assert not any("/captions" in u for u in late.http.urls())
    result = json.loads((assets / "result.json").read_text())
    assert result["items"]["example.en"]["thumbnail"] == {"file": "example.en.thumb.png", "set": True, "tries": 2}
    assert out.read_text() == "complete=true\n"


def test_thumbnail_is_given_up_after_three_refusals(repo):
    assets = thumb_stage(repo)
    out, summary = repo / "gh-output", repo / "summary.md"
    for n in range(1, 4):
        out.unlink(missing_ok=True)
        assert yr.run(ctx_for(repo, http=FakeHTTP(thumbnail=FORBIDDEN)), assets, TAG, summary=summary, github_output=out) == 0
        assert out.read_text() == f"complete={'true' if n == 3 else 'false'}\n"
    assert "try 3 of 3" in summary.read_text() and "set it by hand in YouTube Studio" in summary.read_text()
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 0 and ctx.http.calls == []


def test_quota_limit_on_the_thumbnail_waits_without_using_a_try(repo):
    assets = thumb_stage(repo)
    out = repo / "gh-output"
    ctx = ctx_for(repo, http=FakeHTTP(thumbnail=limit_resp(403, "quotaExceeded")))
    assert yr.run(ctx, assets, TAG, github_output=out) == yr.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n" and len(ctx.http.bodies()) == 1
    assert "thumbnail" not in json.loads((assets / "result.json").read_text())["items"]["example.en"]
    out.unlink()
    second = FakeHTTP()
    assert yr.run(ctx_for(repo, http=second), assets, TAG, github_output=out) == 0
    assert [b["snippet"]["title"] for b in second.bodies()] == ["Title of example-1.en"]
    assert len(thumb_calls(second)) == 1 and out.read_text() == "complete=true\n"


def test_limit_when_only_the_thumbnail_is_left(repo):
    assets = thumb_stage(repo)
    yr.run(ctx_for(repo, http=FakeHTTP(thumbnail=FORBIDDEN)), assets, TAG)
    out = repo / "gh-output"
    ctx = ctx_for(repo, http=FakeHTTP(thumbnail=limit_resp(403, "quotaExceeded")))
    assert yr.run(ctx, assets, TAG, github_output=out) == yr.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n"
    result = json.loads((assets / "result.json").read_text())
    assert result["complete"] is True and result["items"]["example.en"]["thumbnail"]["tries"] == 1


def test_too_many_thumbnails_is_a_refusal_not_a_daily_limit(repo):
    assets = thumb_stage(repo)
    ctx = ctx_for(repo, http=FakeHTTP(thumbnail=limit_resp(429, "uploadRateLimitExceeded")))
    assert yr.run(ctx, assets, TAG) == 0 and len(ctx.http.bodies()) == 2


def test_dry_run_prints_the_thumbnail_step(repo):
    assets = thumb_stage(repo)
    ctx = ctx_for(repo, live=False)
    assert yr.run(ctx, assets, TAG) == 0 and ctx.http.calls == []
    assert any("thumbnail example.en.thumb.png: set it after the upload (thumbnails.set, 50 units)" in x for x in ctx.log)


def test_manifest_without_a_thumbnail_behaves_as_before(repo):
    assets = stage(repo, batch())
    ctx = ctx_for(repo)
    summary = repo / "summary.md"
    assert yr.run(ctx, assets, TAG, summary=summary) == 0
    assert thumb_calls(ctx.http) == [] and "thumbnail" not in summary.read_text()
    assert "thumbnail" not in (assets / "result.json").read_text()


@pytest.mark.parametrize("data, name, extra, message", [
    (b"GIF89a" + b"\x00" * 64, "t.png", {}, "not a PNG or JPEG"),
    (PNG + b"\x00" * (2 * 1024 * 1024), "t.png", {}, "at most 2,097,152"),
    (PNG, "t.gif", {}, "must be a .png or .jpg asset name"),
    (PNG, "t.png", {"kind": "short"}, "only a long video"),
])
def test_bad_thumbnail_stops_before_any_call(repo, data, name, extra, message):
    assets = thumb_stage(repo, data, name, **extra)
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 1 and ctx.http.calls == []
    assert any(message in line for line in ctx.log), ctx.log


def test_missing_thumbnail_asset_stops_before_any_call(repo):
    assets = thumb_stage(repo)
    (assets / "example.en.thumb.png").unlink()
    ctx = ctx_for(repo)
    assert yr.run(ctx, assets, TAG) == 1 and ctx.http.calls == []
    assert any("example.en.thumb.png is not among the release assets" in line for line in ctx.log)


def test_other_refusals_are_not_a_daily_limit():
    from publish import youtube as yt
    assert yt.limit_reason(limit_resp(400, "uploadLimitExceeded")) == "uploadLimitExceeded"
    assert yt.limit_reason(limit_resp(403, "quotaExceeded")) == "quotaExceeded"
    assert yt.limit_reason(limit_resp(403, "rateLimitExceeded")) is None
    assert yt.limit_reason(Resp(403, {"error": "quotaExceeded"})) is None
    assert yt.limit_reason(Resp(500, {})) is None
