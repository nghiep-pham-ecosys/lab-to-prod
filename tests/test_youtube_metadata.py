"""publish/youtube_metadata.py and tools/youtube_apply_asset.py: approved copy goes onto videos and playlists.

Every HTTP call goes to a fake client; no network, no real token. All data is a toy example.
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import youtube_apply_asset as conv  # noqa: E402
from publish import youtube_metadata as ym  # noqa: E402
from publish.common import Context, load_config  # noqa: E402

NOW = dt.datetime(2026, 12, 11, 20, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
ENV = {"YT_CLIENT_ID": "cid", "YT_CLIENT_SECRET": "csecret", "YT_REFRESH_TOKEN": "refresh"}
TAG = "ytmeta-example"
V1, V2, V3 = "AAAAAAAAAA1", "AAAAAAAAAA2", "AAAAAAAAAA3"
PL_A, PL_B = "Acme notes — toy example", "Example Co lab"


class Resp:
    def __init__(self, status=200, body=None):
        self.status_code, self._body, self.headers = status, body if body is not None else {}, {}
        self.text = json.dumps(self._body)

    def json(self):
        return self._body


def quota_resp():
    return Resp(403, {"error": {"code": 403, "message": "quota", "errors": [{"reason": "quotaExceeded"}]}})


class FakeYT:
    """A toy channel: videos with snippets and status, playlists with items. ``quota_after`` answers quotaExceeded
    to every write call after that many writes."""

    def __init__(self, videos=None, playlists=None, quota_after=None, conflicts=0):
        self.videos = videos if videos is not None else {
            V1: {"snippet": {"title": "Old 1", "description": "Old one.", "categoryId": "28", "tags": ["toy"],
                             "defaultLanguage": "en", "defaultAudioLanguage": "en"},
                 "status": {"privacyStatus": "private", "publishAt": "2026-12-20T12:00:00Z"}},
            V2: {"snippet": {"title": "Old 2", "description": "Old two.", "categoryId": "27"},
                 "status": {"privacyStatus": "public"}}}
        self.playlists = playlists if playlists is not None else [
            {"id": "PLA", "snippet": {"title": PL_A, "description": "old A", "defaultLanguage": "en"}, "items": [V2]},
            {"id": "PLB", "snippet": {"title": PL_B, "description": "old B"}, "items": [V1]}]
        self.calls, self.writes, self.quota_after, self.conflicts = [], 0, quota_after, conflicts

    def _pl(self, pid):
        return next((p for p in self.playlists if p["id"] == pid), None)

    def _write(self):
        if self.quota_after is not None and self.writes >= self.quota_after:
            return quota_resp()
        self.writes += 1
        return None

    def request(self, method, url, **kw):
        self.calls.append((method, url.split("?")[0].rsplit("/", 1)[-1], kw))
        params = kw.get("params") or {}
        if "oauth2.googleapis.com" in url:
            return Resp(200, {"access_token": "ya29.secret"})
        if url.endswith("/videos") and method == "GET":
            assert params["part"] == "snippet"
            ids = params["id"].split(",")
            assert len(ids) <= 50
            return Resp(200, {"items": [{"id": i, "snippet": json.loads(json.dumps(self.videos[i]["snippet"]))}
                                        for i in ids if i in self.videos]})
        if url.endswith("/videos") and method == "PUT":
            refused = self._write()
            if refused:
                return refused
            body = json.loads(kw["data"])
            assert params == {"part": "snippet"} and set(body) == {"id", "snippet"}
            self.videos[body["id"]]["snippet"] = body["snippet"]
            return Resp(200, body)
        if url.endswith("/playlists") and method == "GET":
            assert params["mine"] == "true"
            return Resp(200, {"items": [{"id": p["id"], "snippet": dict(p["snippet"])} for p in self.playlists]})
        if url.endswith("/playlists") and method == "PUT":
            refused = self._write()
            if refused:
                return refused
            body = json.loads(kw["data"])
            assert params == {"part": "snippet"}
            self._pl(body["id"])["snippet"] = body["snippet"]
            return Resp(200, body)
        if url.endswith("/playlistItems"):
            if method == "GET":
                pl = self._pl(params["playlistId"])
                return Resp(200, {"items": [{"id": f"{pl['id']}:{v}"} for v in pl["items"] if v == params["videoId"]]})
            refused = self._write()
            if refused:
                return refused
            if method == "DELETE":
                pid, vid = params["id"].split(":")
                self._pl(pid)["items"].remove(vid)
                return Resp(204)
            snippet = json.loads(kw["data"])["snippet"]
            if self.conflicts:
                self.conflicts -= 1
                return Resp(409, {"error": {"code": 409, "errors": [{"reason": "conflict"}]}})
            self._pl(snippet["playlistId"])["items"].append(snippet["resourceId"]["videoId"])
            return Resp(200, {"id": "new"})
        raise AssertionError(f"unexpected call {method} {url}")

    def get(self, url, **kw):
        return self.request("GET", url, **kw)

    def put(self, url, **kw):
        return self.request("PUT", url, **kw)

    def post(self, url, **kw):
        return self.request("POST", url, **kw)

    def delete(self, url, **kw):
        return self.request("DELETE", url, **kw)

    def api_calls(self):
        return [(m, name) for m, name, _ in self.calls if name != "token"]


def video(vid, title, description="New copy. Made with AI voice.", add=(), remove=(), kind="short"):
    return {"type": "video", "id": vid, "kind": kind, "job": "example", "title": title, "description": description,
            "playlist_add": list(add), "playlist_remove": list(remove)}


def apply_file(items, tag=TAG):
    return {"version": 1, "tag": tag, "approved": "2026-12-11", "items": items}


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "publish").mkdir()
    (tmp_path / "publish" / "config.yaml").write_text((ROOT / "publish" / "config.yaml").read_text())
    return tmp_path


def stage(repo, items, tag=TAG):
    assets = repo / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "apply.json").write_text(json.dumps(apply_file(items, tag), ensure_ascii=False))
    return assets


def ctx_for(repo, http=None, live=True):
    return Context(repo, load_config(repo), dict(ENV), http or FakeYT(), NOW, live=live)


def result_of(assets):
    return json.loads((assets / "result.json").read_text())


def standard():
    return [{"type": "playlist", "title": PL_A, "description": "New A. Toy example."},
            video(V1, "New 1 #Shorts", add=[PL_A], remove=[PL_B]),
            video(V2, "New 2", kind="video")]


def test_dry_run_calls_nothing_and_lists_every_change_with_the_estimate(repo):
    assets = stage(repo, standard())
    ctx = ctx_for(repo, live=False)
    summary, out = repo / "summary.md", repo / "out"
    assert ym.run(ctx, assets, TAG, summary=summary, github_output=out) == 0
    assert ctx.http.calls == [] and not (assets / "result.json").exists()
    log = "\n".join(ctx.log)
    assert f"DRY RUN playlist {PL_A!r}" in log and f"DRY RUN {V1} (short): title 'New 1 #Shorts'" in log
    assert f"DRY RUN {V1}: add to playlist {PL_A!r}" in log and f"DRY RUN {V1}: remove from playlist {PL_B!r}" in log
    # videos.list 1 + videos.update 2x50 + playlists.list 1 + playlists.update 50 + playlistItems list 2 + insert 50
    # + delete 50
    assert "Estimate: 254 units" in log
    assert "| videos.update | 2 | 100 |" in summary.read_text()
    assert out.read_text() == "complete=false\n"


def test_live_updates_snippet_resends_fields_and_never_touches_status(repo):
    assets = stage(repo, standard())
    http = FakeYT()
    ctx = ctx_for(repo, http)
    out = repo / "out"
    assert ym.run(ctx, assets, TAG, github_output=out) == 0
    v1 = http.videos[V1]
    assert v1["snippet"] == {"title": "New 1 #Shorts", "description": "New copy. Made with AI voice.",
                             "categoryId": "28", "tags": ["toy"], "defaultLanguage": "en",
                             "defaultAudioLanguage": "en"}
    assert v1["status"] == {"privacyStatus": "private", "publishAt": "2026-12-20T12:00:00Z"}
    assert http.videos[V2]["snippet"]["categoryId"] == "27" and "tags" not in http.videos[V2]["snippet"]
    for method, name, kw in http.calls:
        if method == "PUT" and name == "videos":
            assert kw["params"] == {"part": "snippet"} and "status" not in json.loads(kw["data"])
    # one videos.list for both ids
    lists = [kw for m, n, kw in http.calls if (m, n) == ("GET", "videos")]
    assert len(lists) == 1 and lists[0]["params"]["id"] == f"{V1},{V2}"
    pla = http.playlists[0]
    assert pla["snippet"] == {"title": PL_A, "description": "New A. Toy example.", "defaultLanguage": "en"}
    assert V1 in pla["items"] and V1 not in http.playlists[1]["items"]
    res = result_of(assets)
    assert res["complete"] is True and res["playlists"] == {PL_A: "PLA", PL_B: "PLB"}
    assert res["items"][V1]["snippet"] == "updated" and res["items"][V1]["playlists_added"] == [PL_A]
    assert res["items"][V1]["playlists_removed"] == [PL_B]
    assert res["items"][f"playlist:{PL_A}"]["description"] == "updated"
    assert res["quota"] == {"videos_list": 1, "videos_update": 2, "playlists_list": 1, "playlists_update": 1,
                            "playlist_items_list": 2, "playlist_items_insert": 1, "playlist_items_delete": 1,
                            "units": 254}
    assert out.read_text() == "complete=true\n"
    assert any("quota: videos.update, 50 units" in line for line in ctx.log)
    assert not any("ya29" in line or "refresh" in line or "csecret" in line for line in ctx.log)


def test_already_applied_copy_needs_no_update_and_a_rerun_calls_nothing(repo):
    items = [{"type": "playlist", "title": PL_B, "description": "old B"}, video(V2, "Old 2", "Old two.")]
    assets = stage(repo, items)
    http = FakeYT()
    assert ym.run(ctx_for(repo, http), assets, TAG) == 0
    assert ("PUT", "videos") not in http.api_calls() and ("PUT", "playlists") not in http.api_calls()
    res = result_of(assets)
    assert res["items"][V2]["snippet"] == "unchanged"
    assert res["items"][f"playlist:{PL_B}"]["description"] == "unchanged"
    assert res["quota"]["units"] == 2
    again = FakeYT()
    ctx = ctx_for(repo, again)
    assert ym.run(ctx, assets, TAG) == 0
    assert again.calls == []
    assert sum("already applied, skipped" in line for line in ctx.log) == 2


def test_description_differing_only_in_line_endings_counts_as_applied(repo):
    http = FakeYT()
    http.videos[V2]["snippet"]["description"] = "Line one.\r\nLine two.  \n"
    assets = stage(repo, [video(V2, "Old 2", "Line one.\nLine two.")])
    assert ym.run(ctx_for(repo, http), assets, TAG) == 0
    assert ("PUT", "videos") not in http.api_calls()


def test_playlist_add_skips_a_video_already_there_and_remove_skips_one_not_there(repo):
    assets = stage(repo, [video(V2, "Old 2", "Old two.", add=[PL_A], remove=[PL_B])])
    http = FakeYT()
    ctx = ctx_for(repo, http)
    assert ym.run(ctx, assets, TAG) == 0
    assert ("POST", "playlistItems") not in http.api_calls() and ("DELETE", "playlistItems") not in http.api_calls()
    assert http.playlists[0]["items"] == [V2]
    log = "\n".join(ctx.log)
    assert f"already in playlist {PL_A!r}" in log and f"already not in playlist {PL_B!r}" in log


def test_playlist_add_recovers_from_a_409(repo):
    assets = stage(repo, [video(V1, "Old 1", "Old one.", add=[PL_A])])
    http = FakeYT(conflicts=1)
    waits = []
    assert ym.run(ctx_for(repo, http), assets, TAG, wait=waits.append) == 0
    assert waits == [5] and V1 in http.playlists[0]["items"]
    assert result_of(assets)["quota"]["playlist_items_insert"] == 2


def test_missing_or_doubled_playlist_fails_that_step_and_never_creates_one(repo):
    http = FakeYT()
    http.playlists.append({"id": "PLA2", "snippet": {"title": PL_A}, "items": []})
    assets = stage(repo, [video(V1, "New 1", add=["No such playlist"]), video(V2, "New 2", add=[PL_A])])
    ctx = ctx_for(repo, http)
    assert ym.run(ctx, assets, TAG) == 1
    assert ("POST", "playlists") not in http.api_calls() and ("POST", "playlistItems") not in http.api_calls()
    log = "\n".join(ctx.log)
    assert "'No such playlist' is not on the channel" in log and f"{PL_A!r} exists twice" in log
    res = result_of(assets)
    assert res["complete"] is False and res["items"][V1]["snippet"] == "updated"  # the copy still went on


def test_unknown_video_fails_that_entry_and_the_rest_goes_on(repo):
    assets = stage(repo, [video(V3, "New 3"), video(V2, "New 2")])
    http = FakeYT()
    ctx = ctx_for(repo, http)
    assert ym.run(ctx, assets, TAG) == 1
    assert http.videos[V2]["snippet"]["title"] == "New 2"
    assert any(f"FAIL {V3}: copy: video {V3} is not on the channel" in line for line in ctx.log)
    assert V3 not in result_of(assets)["items"]


def test_quota_stop_then_resume_finishes_without_repeating(repo):
    assets = stage(repo, standard())
    first = FakeYT(quota_after=2)  # playlists.update and the first videos.update go through
    out = repo / "out"
    ctx = ctx_for(repo, first)
    assert ym.run(ctx, assets, TAG, github_output=out) == ym.LIMIT_EXIT
    assert out.read_text() == "complete=false\nlimit=true\n"
    assert any("LIMIT" in line and "quotaExceeded" in line for line in ctx.log)
    res = result_of(assets)
    assert res["items"][V1]["snippet"] == "updated" and "playlists_removed" not in res["items"][V1]
    assert V2 not in res["items"] and res["complete"] is False
    # next day: the channel holds what the first run changed
    second = FakeYT(videos=first.videos, playlists=first.playlists)
    assert ym.run(ctx_for(repo, second), assets, TAG) == 0
    assert ("PUT", "playlists") not in second.api_calls()
    assert [kw["params"]["id"] for m, n, kw in second.calls if (m, n) == ("GET", "videos")] == [V2]
    assert sum(1 for c in second.api_calls() if c == ("PUT", "videos")) == 1
    res = result_of(assets)
    assert res["complete"] is True and res["quota"]["videos_update"] == 2


def test_budget_stops_before_the_call_that_would_pass_it_and_resumes(repo):
    assets = stage(repo, [video(V1, "New 1"), video(V2, "New 2")])
    http = FakeYT()
    ctx = ctx_for(repo, http)
    assert ym.run(ctx, assets, TAG, max_units=60) == ym.LIMIT_EXIT  # 1 list + 1 update = 51; the next update waits
    assert http.videos[V1]["snippet"]["title"] == "New 1" and http.videos[V2]["snippet"]["title"] == "Old 2"
    assert any("budget of 60 units is reached" in line for line in ctx.log)
    assert result_of(assets)["quota"]["units"] == 51
    assert ym.run(ctx_for(repo, http), assets, TAG, max_units=60) == 0
    assert http.videos[V2]["snippet"]["title"] == "New 2"


def test_changed_copy_is_applied_again(repo):
    assets = stage(repo, [video(V2, "New 2")])
    http = FakeYT()
    assert ym.run(ctx_for(repo, http), assets, TAG) == 0
    stage(repo, [video(V2, "Newer 2")])
    ctx = ctx_for(repo, http)
    assert ym.run(ctx, assets, TAG) == 0
    assert http.videos[V2]["snippet"]["title"] == "Newer 2"
    assert any("the copy changed since the last run" in line for line in ctx.log)


def test_pause_file_stops_before_any_call(repo):
    assets = stage(repo, standard())
    (repo / "PAUSE").write_text("")
    ctx = ctx_for(repo)
    assert ym.run(ctx, assets, TAG) == 1
    assert ctx.http.calls == [] and not (assets / "result.json").exists()


@pytest.mark.parametrize("change, message", [
    ({"title": "x" * 101}, "title must be 1-100"),
    ({"title": "a <b>"}, "title must be"),
    ({"title": ""}, "title must be"),
    ({"description": "x" * 4999 + "é"}, "description must be text of at most 5000 bytes"),
    ({"description": "a > b"}, "description must be"),
    ({"id": "short"}, "11-character"),
    ({"kind": "live"}, "kind must be"),
    ({"status": "public"}, "unknown field(s) status"),
    ({"playlist_add": [PL_A], "playlist_remove": [PL_A]}, "both added and removed"),
    ({"playlist_add": "x"}, "playlist_add must be a list"),
    ({"type": "comment"}, "type must be video or playlist"),
])
def test_apply_file_problems_stop_before_any_call(repo, change, message):
    assets = stage(repo, [{**video(V1, "New 1"), **change}])
    ctx = ctx_for(repo)
    assert ym.run(ctx, assets, TAG) == 1
    assert ctx.http.calls == []
    assert any(message in line for line in ctx.log), ctx.log


def test_file_level_problems():
    assert any("listed twice" in p for p in ym.check_apply(apply_file([video(V1, "a"), video(V1, "b")]), TAG))
    assert any("release is" in p for p in ym.check_apply(apply_file([video(V1, "a")]), "ytmeta-other"))
    assert any("tag must match" in p for p in ym.check_apply(apply_file([video(V1, "a")], "yt-x"), "yt-x"))
    pl = {"type": "playlist", "title": PL_A, "description": "x"}
    assert any("listed twice" in p for p in ym.check_apply(apply_file([pl, pl]), TAG))
    assert ym.check_apply(apply_file([pl, video(V1, "a")]), TAG) == []


def test_result_of_another_apply_file_is_refused(repo):
    assets = stage(repo, [video(V1, "New 1")])
    (assets / "result.json").write_text(json.dumps({"tag": "ytmeta-other", "items": {}}))
    ctx = ctx_for(repo)
    assert ym.run(ctx, assets, TAG) == 1 and ctx.http.calls == []


# --- converter -------------------------------------------------------------------------------------------------------

PLAYLISTS_MD = """# Playlists (draft)

| # | Playlist |
|---|---|
| 1 | Acme notes |

## 1. Acme notes — toy example

- Language of the videos: en
- Description: 23 bytes

```text
Toy example.

Ví dụ.
```

## 2. Example Co lab

- Description: 4 bytes

```text
Lab.
```
"""


def approved_file(status="approved"):
    return {"version": 1, "status": status, "written": "2026-12-11", "note": "toy", "items": [
        {"id": V1, "kind": "short", "job": "example", "title": "New 1", "title_changed": True,
         "description": "Toy.", "playlist_now": None, "playlist_add": [PL_A], "playlist_remove": []}]}


def test_converter_builds_a_checked_apply_file(tmp_path):
    playlists = conv.parse_playlists(PLAYLISTS_MD)
    assert playlists == [{"type": "playlist", "title": PL_A, "description": "Toy example.\n\nVí dụ."},
                         {"type": "playlist", "title": PL_B, "description": "Lab."}]
    src, md, out = tmp_path / "approved.json", tmp_path / "playlists.md", tmp_path / "apply.json"
    src.write_text(json.dumps(approved_file()))
    md.write_text(PLAYLISTS_MD)
    assert conv.main(["--apply", str(src), "--playlists", str(md), "--tag", TAG, "--out", str(out)]) == 0
    data = json.loads(out.read_text())
    assert [it["type"] for it in data["items"]] == ["playlist", "playlist", "video"]
    assert data["items"][2] == video(V1, "New 1", "Toy.", add=[PL_A])
    assert ym.check_apply(data, TAG) == []


def test_converter_refuses_unapproved_or_wrong_size(tmp_path):
    with pytest.raises(ValueError, match="only an approved file"):
        conv.convert(approved_file("draft"), [], TAG)
    with pytest.raises(ValueError, match="label says 99"):
        conv.parse_playlists(PLAYLISTS_MD.replace("23 bytes", "99 bytes"))
    bad = approved_file()
    bad["items"][0]["title"] = "x" * 101
    with pytest.raises(ValueError, match="title must be"):
        conv.convert(bad, [], TAG)
