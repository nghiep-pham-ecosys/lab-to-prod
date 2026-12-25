"""publish/youtube_queue.py: which staged YouTube batches the daily run uploads, in which order."""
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
from publish import youtube_queue as yq  # noqa: E402


@pytest.fixture(autouse=True)
def outside_actions(monkeypatch):
    for name in ("GITHUB_REPOSITORY", "GITHUB_STEP_SUMMARY", "LIVE"):
        monkeypatch.delenv(name, raising=False)


def release(tag, created, draft=True, assets=("example.en.mp4", "example.en.srt", "manifest.json"), state="uploaded"):
    return {"tag_name": tag, "draft": draft, "created_at": created,
            "assets": [{"name": name, "state": state} for name in assets]}


def test_staged_drafts_oldest_first():
    rels = [release("yt-beta-en", "2026-11-29T10:00:00Z"),
            release("yt-alpha-vi", "2026-11-28T10:00:00Z"),
            release("yt-alpha-en", "2026-11-28T10:00:00Z")]
    assert yq.staged(rels) == ["yt-alpha-en", "yt-alpha-vi", "yt-beta-en"]


def test_published_foreign_and_half_staged_releases_are_left_out():
    rels = [release("yt-done-en", "2026-11-20T10:00:00Z", draft=False),
            release("v1.0.0", "2026-11-20T10:00:00Z"),
            release("yt-staging-en", "2026-11-21T10:00:00Z", assets=("example.en.mp4",)),
            release("yt-uploading-en", "2026-11-21T10:00:00Z", state="starter"),
            release("yt-bad tag", "2026-11-21T10:00:00Z"),
            {"draft": True, "assets": []},
            "not a release",
            release("yt-ok-en", "2026-11-22T10:00:00Z")]
    assert yq.staged(rels) == ["yt-ok-en"]


def test_a_started_batch_is_picked_again():
    rel = release("yt-started-en", "2026-11-22T10:00:00Z",
                  assets=("example.en.mp4", "manifest.json", "result.json"))
    assert yq.staged([rel]) == ["yt-started-en"]


def test_read_releases_takes_one_array_per_page():
    pages = json.dumps([release("yt-a-en", "2026-11-22T10:00:00Z")]) + "\n" \
        + json.dumps([release("yt-b-en", "2026-11-21T10:00:00Z")], indent=2)
    assert [r["tag_name"] for r in yq.read_releases(pages)] == ["yt-a-en", "yt-b-en"]
    assert yq.read_releases("  \n") == []


def test_main_prints_one_tag_per_line(tmp_path, capsys):
    path = tmp_path / "releases.json"
    path.write_text(json.dumps([release("yt-b-en", "2026-11-23T10:00:00Z"), release("yt-a-en", "2026-11-22T10:00:00Z")]))
    assert yq.main(["--releases", str(path)], root=tmp_path) == 0
    assert capsys.readouterr().out == "yt-a-en\nyt-b-en\n"


def test_pause_file_picks_nothing(tmp_path, capsys):
    path = tmp_path / "releases.json"
    path.write_text(json.dumps([release("yt-a-en", "2026-11-22T10:00:00Z")]))
    (tmp_path / "PAUSE").write_text("")
    assert yq.main(["--releases", str(path)], root=tmp_path) == 0
    captured = capsys.readouterr()
    assert captured.out == "" and "PAUSE" in captured.err


def test_unreadable_listing_fails(tmp_path, capsys):
    path = tmp_path / "releases.json"
    path.write_text("[{")
    assert yq.main(["--releases", str(path)], root=tmp_path) == 1
    assert capsys.readouterr().out == ""


# ---------------------------------------------------------------- stale batches

NOW = dt.datetime(2026, 12, 10, 8, 7, tzinfo=dt.timezone.utc)
PAST, LATER_PAST, FUTURE = "2026-12-08T19:00:00+07:00", "2026-12-09T19:00:00+07:00", "2026-12-11T19:00:00+07:00"


class FakeGitHub:
    """Draft releases whose assets have ids and text; ``run`` is one queue run."""

    def __init__(self, tmp_path, monkeypatch):
        self.tmp, self.monkeypatch, self.drafts, self.calls = tmp_path, monkeypatch, {}, []
        self.next_id, self.upload_fails, self.read_fails, self.states = 1, False, False, {}

    def put(self, tag, name, doc):
        self.drafts.setdefault(tag, {})[name] = (self.next_id, json.dumps(doc))
        self.next_id += 1

    def stage(self, tag, **times):
        self.put(tag, "manifest.json", {"version": 1, "tag": tag, "job": "example", "items": [
            {"key": key, "kind": "short", "publish_at": at} for key, at in times.items()]})

    def result(self, tag, live_check="waiting", **items):
        doc = {"version": 1, "tag": tag, "job": "example", "complete": False, "items": items}
        if live_check:
            doc["live_check"] = {"status": live_check}
        self.put(tag, "result.json", doc)

    def marks(self, tag):
        return [name for name in self.drafts[tag] if name.startswith("stale-")]

    def gh(self, *args):
        self.calls.append(args)
        if args[0] == "api":
            if self.read_fails:
                raise subprocess.CalledProcessError(1, "gh")
            wanted = int(args[-1].rsplit("/", 1)[1])
            return next(text for assets in self.drafts.values() for i, text in assets.values() if i == wanted)
        assert args[:2] == ("release", "upload")
        if self.upload_fails:
            raise subprocess.CalledProcessError(1, "gh")
        self.put(args[2], Path(args[3]).name, json.loads(Path(args[3]).read_text()))
        return ""

    def run(self, capsys, live=True):
        """(picked tags, stderr, job summary) of one run."""
        listing, summary = self.tmp / "releases.json", self.tmp / "summary.md"
        listing.write_text(json.dumps([
            {"tag_name": tag, "draft": True, "created_at": "2026-12-01T00:00:00Z",
             "assets": [{"name": name, "id": i, "state": self.states.get((tag, name), "uploaded")}
                        for name, (i, _) in assets.items()]}
            for tag, assets in self.drafts.items()]))
        summary.write_text("")
        self.monkeypatch.setenv("GITHUB_REPOSITORY", "example/repo")
        self.monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
        self.monkeypatch.setenv("LIVE", "true" if live else "false")
        assert yq.main(["--releases", str(listing)], root=self.tmp, now=NOW, gh=self.gh) == 0
        out = capsys.readouterr()
        return out.out.split(), out.err, summary.read_text()


@pytest.fixture
def github(tmp_path, monkeypatch):
    return FakeGitHub(tmp_path, monkeypatch)


def up(at, **more):
    return {"video_id": "VID", "publish_at": at, **more}


def test_a_stale_batch_is_reported_once_and_does_not_hold_the_others(github, capsys):
    github.stage("yt-old-en", a=PAST, b=LATER_PAST)
    github.stage("yt-ok-en", a=FUTURE)
    tags, err, summary = github.run(capsys)
    assert tags == ["yt-ok-en"]
    assert err.count("::warning::") == 1 and "yt-old-en is stale" in summary
    assert len(github.marks("yt-old-en")) == 1 and not github.marks("yt-ok-en")
    assert "result.json" not in github.drafts["yt-old-en"]  # stage-upload refuses a draft that holds one
    for _ in range(2):
        tags, err, summary = github.run(capsys)
        assert tags == ["yt-ok-en"] and "::warning::" not in err and summary == ""
    assert len(github.marks("yt-old-en")) == 1


def test_a_batch_that_is_partly_past_or_in_time_is_picked_as_before(github, capsys):
    github.stage("yt-part-en", a=PAST, b=FUTURE)
    github.stage("yt-time-en", a=FUTURE)
    tags, err, _ = github.run(capsys)
    assert tags == ["yt-part-en", "yt-time-en"] and err == ""
    assert all(call[0] == "api" for call in github.calls)


def test_a_restaged_batch_is_picked_and_reported_again_when_it_goes_stale_again(github, capsys):
    github.stage("yt-old-en", a=PAST)
    github.run(capsys)
    github.stage("yt-old-en", a=FUTURE)
    assert github.run(capsys)[0] == ["yt-old-en"]
    github.stage("yt-old-en", a=PAST)
    tags, err, _ = github.run(capsys)
    assert tags == [] and "::warning::" in err


def test_a_dry_run_reports_and_marks_nothing(github, capsys):
    github.stage("yt-old-en", a=PAST)
    tags, err, _ = github.run(capsys, live=False)
    assert tags == [] and "::warning::" in err and not github.marks("yt-old-en")


@pytest.mark.parametrize("live_check, done, picked", [
    ("waiting", up(PAST), False),                          # only b is left, and it is past
    ("passed", up(PAST), False),
    ("failed", up(PAST), True),                            # the next run must check again
    ("not_checked", up(PAST), True),
    (None, up(PAST), True),
    ("waiting", up(PAST, captions_pending=True), True),    # a step the next run finishes
    ("waiting", up(FUTURE), True),                         # moved by publish_at: not public yet
])
def test_a_partly_uploaded_batch_is_stale_only_when_nothing_else_is_left(github, capsys, live_check, done, picked):
    github.stage("yt-half-en", a=PAST, b=PAST)
    github.result("yt-half-en", live_check, a=done)
    tags, err, _ = github.run(capsys)
    assert tags == (["yt-half-en"] if picked else [])
    if not picked:
        assert "publish time of b has passed" in err


def test_a_complete_batch_whose_live_check_failed_is_picked(github, capsys):
    github.stage("yt-up-en", a=PAST)
    github.result("yt-up-en", "failed", a=up(PAST))
    assert github.run(capsys)[0] == ["yt-up-en"]


def test_an_upload_after_the_report_makes_a_new_report(github, capsys):
    github.stage("yt-old-en", a=PAST, b=PAST)
    github.run(capsys)
    github.result("yt-old-en", a=up(LATER_PAST))  # a run by hand with publish_at stopped at the daily limit
    tags, err, _ = github.run(capsys)
    assert tags == [] and "publish time of b has passed" in err and len(github.marks("yt-old-en")) == 2


def test_a_moved_run_stopped_before_any_upload_makes_a_new_report(github, capsys):
    github.stage("yt-old-en", a=PAST)
    github.run(capsys)
    github.result("yt-old-en", "waiting")  # a run by hand with publish_at met the daily limit at once
    tags, err, _ = github.run(capsys)
    assert tags == [] and "::warning::" in err
    assert "::warning::" not in github.run(capsys)[1]


def test_the_warning_never_suggests_a_step_that_uploads_twice(github, capsys):
    github.stage("yt-half-en", a=PAST, b=PAST)
    github.result("yt-half-en", a=up(PAST))
    _, _, summary = github.run(capsys)
    assert "Some items are already uploaded: run it by hand with a new publish_at. Do not delete the draft" in summary
    assert "stage it again, or delete its draft" not in summary


def test_the_warning_offers_every_way_out_when_nothing_is_uploaded(github, capsys):
    github.stage("yt-old-en", a=PAST)
    _, _, summary = github.run(capsys)
    assert "Run it by hand with a new publish_at, stage it again, or delete its draft." in summary
    assert "already uploaded" not in summary


@pytest.mark.parametrize("state", ["starter", "open"])
def test_a_half_kept_result_leaves_the_batch_to_the_upload_step(github, capsys, state):
    github.stage("yt-half-en", a=PAST)
    github.result("yt-half-en")
    github.states["yt-half-en", "result.json"] = state
    tags, err, _ = github.run(capsys)
    assert tags == ["yt-half-en"] and "cannot tell" in err and not github.marks("yt-half-en")


def test_an_unreadable_batch_is_picked(github, capsys):
    github.stage("yt-old-en", a=PAST)
    github.stage("yt-bad-en", a="soon")
    github.stage("yt-other-en", a=PAST)
    github.result("yt-other-en")
    github.put("yt-other-en", "result.json", {"tag": "yt-else-en", "job": "example", "items": {}})
    assert github.run(capsys)[0] == ["yt-bad-en", "yt-other-en"]
    github.read_fails = True
    assert github.run(capsys)[0] == ["yt-bad-en", "yt-old-en", "yt-other-en"]


def test_a_mark_that_cannot_be_kept_does_not_fail_the_run(github, capsys):
    github.stage("yt-old-en", a=PAST)
    github.upload_fails = True
    for _ in range(2):
        tags, err, _ = github.run(capsys)
        assert tags == [] and "::warning::" in err and "could not be kept" in err


def test_outside_actions_nothing_is_called(github, tmp_path, capsys):
    path = tmp_path / "releases.json"
    path.write_text(json.dumps([release("yt-a-en", "2026-11-22T10:00:00Z")]))
    assert yq.main(["--releases", str(path)], root=tmp_path, now=NOW, gh=github.gh) == 0
    assert capsys.readouterr().out == "yt-a-en\n" and github.calls == []


def test_a_run_by_tag_never_asks_the_queue(tmp_path):
    """So a stale batch started by hand reaches youtube_release, which refuses its past times and fails."""
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "youtube-upload.yml").read_text(encoding="utf-8"))
    script = next(s["run"] for s in doc["jobs"]["upload"]["steps"] if s.get("name") == "Pick the batches")
    for name in ("gh", "python"):
        stub = tmp_path / name
        stub.write_text("#!/bin/bash\nexit 9\n")
        stub.chmod(0o755)
    env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "TAG": "yt-old-en", "LIVE": "true", "PUBLISH_AT": "",
           "RUNNER_TEMP": str(tmp_path), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")}
    subprocess.run(["bash", "-e", "-c", script], env=env, cwd=tmp_path, check=True, capture_output=True)
    assert (tmp_path / "tags.txt").read_text() == "yt-old-en\n"
