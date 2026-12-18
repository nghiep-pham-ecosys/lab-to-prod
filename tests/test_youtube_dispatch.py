import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publish import youtube_dispatch as yd  # noqa: E402

UTC = dt.timezone.utc
# 2026-12-03 20:00 UTC = 12:00 Pacific on 2026-12-03
NOW = dt.datetime(2026, 12, 3, 20, 0, tzinfo=UTC)


def result(*items):
    return {"items": {f"k{i}": {"video_id": vid, "uploaded_at": at} for i, (vid, at) in enumerate(items)}}


class FakeGh:
    def __init__(self, runs=(), results=None, manifest=None, other=None, state=None):
        self._runs = list(runs)
        self._other = other or {}
        self._state = state or {}
        self._results = results or {}
        self._manifest = manifest or {"items": [{"key": "a"}]}
        self.dispatched = []
        self.watched = []

    def runs(self, since=None, workflow=yd.WORKFLOW):
        return self._runs if workflow == yd.WORKFLOW else self._other.get(workflow, [])

    def state(self):
        return self._state

    def results(self, run_id):
        return self._results.get(run_id, [])

    def manifest(self, tag):
        return self._manifest

    def dispatch(self, fields):
        self.dispatched.append(fields)
        self._runs.insert(0, {"databaseId": 99, "status": "queued", "event": "workflow_dispatch",
                              "createdAt": NOW.isoformat()})

    def watch(self, run_id):
        self.watched.append(run_id)
        return 0


def run(gh, *argv, root=None, tmp_path=None):
    return yd.main(list(argv), gh=gh, now=NOW, root=root or tmp_path, sleep=lambda s: None)


def test_refuses_while_another_run_is_queued_or_running(tmp_path, capsys):
    gh = FakeGh(runs=[{"databaseId": 7, "status": "in_progress", "createdAt": "2026-12-03T19:00:00Z"}])
    assert run(gh, "--tag", "yt-demo-en", "--go", tmp_path=tmp_path) == 1
    out = capsys.readouterr().out
    assert "REFUSED" in out and "7 (in_progress)" in out
    assert gh.dispatched == []


def test_refuses_when_the_batch_would_pass_the_daily_limit(tmp_path, capsys):
    today = [(f"v{i}", "2026-12-03T17:00:00Z") for i in range(8)]   # 09:00 Pacific, same day
    yesterday = [("old", "2026-12-03T07:00:00Z")]                    # 23:00 Pacific on 2 Dec: another day
    gh = FakeGh(runs=[{"databaseId": 5, "status": "completed", "createdAt": "2026-12-03T16:00:00Z"}],
                results={5: [result(*today, *yesterday), result(today[0])]},
                manifest={"items": [{"key": "a"}, {"key": "b"}, {"key": "c"}]})
    assert run(gh, "--tag", "yt-demo-en", "--go", tmp_path=tmp_path) == 1
    out = capsys.readouterr().out
    assert "8 done, 3 in this batch" in out and "restage" in out
    assert gh.dispatched == []


def test_prints_the_command_without_go(tmp_path, capsys):
    gh = FakeGh(runs=[{"databaseId": 5, "status": "completed", "createdAt": "2026-12-03T16:00:00Z"}])
    assert run(gh, "--tag", "yt-demo-en", "--live", tmp_path=tmp_path) == 0
    assert "would run: gh workflow run youtube-upload.yml -f tag=yt-demo-en -f live=true" in capsys.readouterr().out
    assert gh.dispatched == []


def test_go_dispatches_then_watches_the_run(tmp_path):
    gh = FakeGh(runs=[{"databaseId": 5, "status": "completed", "createdAt": "2026-12-03T16:00:00Z"}])
    assert run(gh, "--tag", "yt-demo-en", "--go", tmp_path=tmp_path) == 0
    assert gh.dispatched == [["-f", "tag=yt-demo-en", "-f", "live=false"]]
    assert gh.watched == [99]


def test_pause_and_bad_arguments(tmp_path):
    assert run(FakeGh(), "--publish-at", "2026-12-04T19:00+07:00", tmp_path=tmp_path) == 2
    assert run(FakeGh(), "--tag", "bad tag", tmp_path=tmp_path) == 2
    (tmp_path / "PAUSE").write_text("")
    assert run(FakeGh(), "--tag", "yt-demo-en", "--go", tmp_path=tmp_path) == 1


def test_pacific_day_and_counting():
    assert yd.pacific_day(dt.datetime(2026, 12, 4, 7, 59, tzinfo=UTC)) == dt.date(2026, 12, 3)
    assert yd.pacific_day(dt.datetime(2026, 12, 4, 8, 1, tzinfo=UTC)) == dt.date(2026, 12, 4)
    docs = [result(("a", "2026-12-03T20:00:00Z"), ("b", "bad")), {"items": {"x": {"uploaded_at": "2026-12-03T20:00:00Z"}}}]
    assert yd.uploads_on(docs, dt.date(2026, 12, 3)) == 1
    assert yd.busy_runs([{"status": "queued"}, {"status": "completed"}, {"status": "waiting"}]) == [
        {"status": "queued"}, {"status": "waiting"}]


def test_gh_runs_without_a_session_token():
    env = yd.gh_env({"GH_TOKEN": "t", "GITHUB_TOKEN": "u", "PATH": "/bin"})
    assert env == {"PATH": "/bin"}


def test_group_workflows_reads_the_concurrency_group(tmp_path):
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "youtube-metadata.yml").write_text("concurrency:\n  group: youtube-upload\n  cancel-in-progress: false\n")
    (wf / "metrics.yml").write_text("concurrency:\n  group: metrics\n")
    (wf / "plain.yml").write_text("concurrency: youtube-upload\n")
    assert yd.group_workflows(tmp_path) == ["plain.yml", "youtube-metadata.yml", "youtube-upload.yml"]
    assert "youtube-metadata.yml" in yd.group_workflows(ROOT)


def test_refuses_while_a_metadata_run_in_the_same_group_is_queued(tmp_path, capsys):
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "youtube-metadata.yml").write_text("concurrency:\n  group: youtube-upload\n")
    gh = FakeGh(other={"youtube-metadata.yml": [{"databaseId": 11, "status": "queued"}]})
    assert run(gh, "--tag", "yt-demo-en", "--go", tmp_path=tmp_path) == 1
    out = capsys.readouterr().out
    assert "youtube-metadata.yml run is not finished: 11 (queued)" in out
    assert gh.dispatched == []


def test_post_shorts_in_the_state_count_towards_the_limit(tmp_path, capsys):
    state = {f"2026-12-0{i}": {"youtube": {"id": f"s{i}", "at": "2026-12-03T18:00:00+00:00"}} for i in range(1, 10)}
    state["2026-11-30"] = {"youtube": {"id": "old", "at": "2026-12-02T18:00:00+00:00"}}
    gh = FakeGh(runs=[{"databaseId": 5, "status": "completed"}],
                results={5: [result(("s1", "2026-12-03T18:00:00Z"), ("v9", "2026-12-03T18:30:00Z"))]},
                manifest={"items": [{"key": "a"}]}, state=state)
    assert run(gh, "--tag", "yt-demo-en", tmp_path=tmp_path) == 1   # 9 Shorts + v9 (s1 once) + 1 > 10
    assert "10 done, 1 in this batch" in capsys.readouterr().out
