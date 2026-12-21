import datetime as dt
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import post_status as ps  # noqa: E402

TZ = dt.timezone(dt.timedelta(hours=7))
CFG = {"channels": {"linkedin": "api", "facebook": "api", "telegram": False, "x": "manual"}, "post_time": "08:30"}


def make(tmp_path, posts, state):
    (tmp_path / "publish").mkdir()
    (tmp_path / "publish" / "config.yaml").write_text(yaml.safe_dump(CFG))
    for d, status in posts:
        folder = tmp_path / "content" / "2026-W47" / f"{d}-demo"
        folder.mkdir(parents=True)
        meta = {"date": dt.date.fromisoformat(d), "status": status,
                "channels": ["linkedin", "facebook", "telegram", "x_manual"]}
        (folder / "post.md").write_text("---\n" + yaml.safe_dump(meta) + "---\n\n## linkedin\n\ntext\n")
    path = tmp_path / "state.json"
    path.write_text(json.dumps(state))
    return path


def run(tmp_path, state_path, now, *extra):
    return ps.main(["--root", str(tmp_path), "--state", str(state_path), *extra], now=now)


def test_all_channels_recorded_passes(tmp_path, capsys):
    full = {"linkedin": {"url": "u"}, "facebook": {"url": "u"}, "x": {"url": "u"}}
    state = make(tmp_path, [("2026-11-19", "approved"), ("2026-11-20", "approved")],
                 {"2026-11-19": full, "2026-11-20": full})
    assert run(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ)) == 0
    out = capsys.readouterr().out
    assert "2 post(s) due" in out and "telegram" not in out   # off channels are skipped


def test_a_missing_manual_record_is_a_gap_with_the_record_steps(tmp_path, capsys):
    state = make(tmp_path, [("2026-11-19", "approved")],
                 {"2026-11-19": {"linkedin": {"url": "u"}, "facebook": {"url": "u"}}})
    assert run(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ)) == 1
    out = capsys.readouterr().out
    assert "GAP: 2026-11-19 2026-11-19-demo x: open the live profile" in out
    assert "record_manual check --key 2026-11-19 --channel x" in out


def test_a_missing_api_record_points_to_the_publish_workflow(tmp_path, capsys):
    state = make(tmp_path, [("2026-11-19", "approved")], {"2026-11-19": {"x": {"url": "u"}, "facebook": {"url": "u"}}})
    assert run(tmp_path, state, dt.datetime(2026, 11, 19, 12, 0, tzinfo=TZ)) == 1
    assert "linkedin: dispatch the publish workflow" in capsys.readouterr().out


def test_today_before_post_time_drafts_and_old_posts_are_not_due(tmp_path):
    state = make(tmp_path, [("2026-11-20", "approved"), ("2026-11-19", "draft"), ("2026-11-02", "approved")], {})
    assert run(tmp_path, state, dt.datetime(2026, 11, 20, 8, 0, tzinfo=TZ)) == 0
    assert run(tmp_path, state, dt.datetime(2026, 11, 20, 8, 30, tzinfo=TZ)) == 1


def test_today_flag_and_window(tmp_path):
    state = make(tmp_path, [("2026-11-16", "approved")], {})
    assert ps.main(["--root", str(tmp_path), "--state", str(state), "--today", "2026-11-18"]) == 1
    assert ps.main(["--root", str(tmp_path), "--state", str(state), "--today", "2026-11-18", "--days", "2"]) == 0


# --dispatch: a fake gh and a fixed clock. Today is 2026-11-20, post_time 08:30, dispatch from 08:45.

class FakeGh:
    """Stands in for subprocess.run of gh: answers run list and workflow run, records every call."""

    def __init__(self, runs=None, after_dispatch=None):
        self.runs = runs or []
        self.after_dispatch = after_dispatch
        self.calls, self.envs = [], []
        self.fail_list_after_dispatch = False

    def __call__(self, cmd, capture_output=True, text=True, env=None):
        import subprocess
        self.calls.append(cmd)
        self.envs.append(env)
        if cmd[1:3] == ["workflow", "run"]:
            if self.after_dispatch:
                self.runs = [self.after_dispatch, *self.runs]
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if cmd[1:3] == ["run", "list"]:
            if self.fail_list_after_dispatch and self.dispatches():
                return subprocess.CompletedProcess(cmd, 1, "", "HTTP 502")
            runs = self.runs
            if "--event" in cmd:
                runs = [r for r in runs if r.get("event") == cmd[cmd.index("--event") + 1]]
            if "--created" in cmd:   # ">=YYYY-MM-DD", a UTC date as GitHub reads it
                since = cmd[cmd.index("--created") + 1].removeprefix(">=")
                runs = [r for r in runs if r["createdAt"][:10] >= since]
            limit = int(cmd[cmd.index("-L") + 1])
            return subprocess.CompletedProcess(cmd, 0, json.dumps(runs[:limit]), "")
        return subprocess.CompletedProcess(cmd, 1, "", "unexpected call")

    def dispatches(self):
        return [c for c in self.calls if c[1:3] == ["workflow", "run"]]


DAILY_CFG = {**CFG, "events": {"merge": ["facebook"], "daily": ["linkedin", "telegram"]}}
NEW_RUN = {"databaseId": 9, "status": "queued", "url": "https://github.com/o/r/actions/runs/9",
           "createdAt": "2026-11-20T01:50:00Z", "event": "workflow_dispatch"}
DONE_RUN = {"databaseId": 5, "status": "completed", "conclusion": "success", "url": "u5",
            "createdAt": "2026-11-20T01:15:00Z", "event": "schedule"}


def dispatch_setup(tmp_path, state=None, posts=(("2026-11-20", "approved"),)):
    path = make(tmp_path, list(posts), state if state is not None else {"2026-11-20": {"facebook": {"url": "u"},
                                                                                        "x": {"url": "u"}}})
    (tmp_path / "publish" / "config.yaml").write_text(yaml.safe_dump(DAILY_CFG))
    return path


def run_dispatch(tmp_path, state_path, now, gh):
    return ps.main(["--root", str(tmp_path), "--state", str(state_path), "--dispatch", "--repo", "o/r"],
                   now=now, runner=gh, sleep=lambda s: None)


def test_dispatch_waits_until_post_time_plus_15_min(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 40, tzinfo=TZ), gh) == 1
    assert gh.dispatches() == [] and gh.calls == []
    assert "run again at 08:45" in capsys.readouterr().out


def test_dispatch_threshold_follows_the_config(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    (tmp_path / "publish" / "config.yaml").write_text(yaml.safe_dump({**DAILY_CFG, "post_time": "09:00"}))
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 10, tzinfo=TZ), gh) == 1
    assert gh.dispatches() == [] and "run again at 09:15" in capsys.readouterr().out


def test_dispatch_after_0845_dispatches_once_and_prints_the_run(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 0
    assert gh.dispatches() == [["gh", "workflow", "run", "publish.yml", "-f", "event=daily", "-R", "o/r"]]
    out = capsys.readouterr().out
    assert "dispatched publish.yml -f event=daily for linkedin" in out
    assert "run: https://github.com/o/r/actions/runs/9" in out
    assert "GAP: 2026-11-20 2026-11-20-demo linkedin" in out   # the usual report comes first


def test_a_second_call_the_same_day_does_not_dispatch_again(tmp_path, capsys):
    finished = {**NEW_RUN, "status": "completed", "conclusion": "failure"}
    gh = FakeGh(runs=[finished, DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 30, tzinfo=TZ), gh) == 1
    assert gh.dispatches() == []
    assert "already dispatched today" in capsys.readouterr().out


def test_a_queued_or_running_publish_run_blocks_the_dispatch(tmp_path, capsys):
    for status in ("queued", "in_progress"):
        busy = {**DONE_RUN, "status": status, "conclusion": None, "event": "schedule"}
        gh = FakeGh(runs=[busy], after_dispatch=NEW_RUN)
        state_dir = tmp_path / status
        state_dir.mkdir()
        state = dispatch_setup(state_dir)
        assert run_dispatch(state_dir, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 1
        assert gh.dispatches() == []
        assert f"run is not finished: 5 ({status})" in capsys.readouterr().out


def test_only_manual_gaps_are_listed_and_not_dispatched(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path, {"2026-11-20": {"linkedin": {"url": "u"}, "facebook": {"url": "u"}}})
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ), gh) == 1
    assert gh.calls == []
    assert "NOT DISPATCHED: 2026-11-20 2026-11-20-demo x: manual channel" in capsys.readouterr().out


def test_old_and_merge_channel_gaps_are_not_dispatched(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path, {"2026-11-19": {"x": {"url": "u"}, "facebook": {"url": "u"}},
                                      "2026-11-20": {"linkedin": {"url": "u"}, "x": {"url": "u"}}},
                           posts=(("2026-11-19", "approved"), ("2026-11-20", "approved")))
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ), gh) == 1
    assert gh.calls == []
    out = capsys.readouterr().out
    assert "2026-11-19 2026-11-19-demo linkedin: a daily run posts only today's items" in out
    assert "2026-11-20 2026-11-20-demo facebook: not a channel of the daily event" in out


def test_dispatch_with_a_manual_gap_left_exits_1(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path, {"2026-11-20": {"facebook": {"url": "u"}}})
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 1
    assert len(gh.dispatches()) == 1
    assert "NOT DISPATCHED: 2026-11-20 2026-11-20-demo x" in capsys.readouterr().out


def test_no_gap_no_gh_call(tmp_path):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    full = {"linkedin": {"url": "u"}, "facebook": {"url": "u"}, "x": {"url": "u"}}
    state = dispatch_setup(tmp_path, {"2026-11-20": full})
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ), gh) == 0
    assert gh.calls == []


def test_pause_file_blocks_the_dispatch(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    (tmp_path / "PAUSE").write_text("")
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ), gh) == 1
    assert gh.calls == [] and "PAUSE" in capsys.readouterr().out


def test_gh_runs_without_tokens_in_its_env(tmp_path, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "fake-token")
    monkeypatch.setenv("GITHUB_TOKEN", "fake-token")
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 0
    assert gh.envs and all(env is not None for env in gh.envs)
    assert not any("GH_TOKEN" in env or "GITHUB_TOKEN" in env for env in gh.envs)


def test_a_gh_error_exits_2(tmp_path, capsys):
    import subprocess

    def broken(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, "", "HTTP 401")

    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), broken) == 2
    assert "HTTP 401" in capsys.readouterr().err


def test_dispatch_refuses_the_today_flag(tmp_path):
    state = dispatch_setup(tmp_path)
    assert ps.main(["--root", str(tmp_path), "--state", str(state), "--dispatch", "--today", "2026-11-20"]) == 2


def test_a_dispatch_earlier_today_blocks_even_behind_many_newer_runs(tmp_path, capsys):
    morning = {**NEW_RUN, "databaseId": 7, "status": "completed", "conclusion": "success",
               "createdAt": "2026-11-20T01:46:00Z"}
    pr_runs = [{"databaseId": 100 + i, "status": "completed", "conclusion": "success", "url": f"u{i}",
                "createdAt": "2026-11-20T03:00:00Z", "event": "pull_request"} for i in range(25)]
    yesterday = {**morning, "databaseId": 6, "createdAt": "2026-11-19T02:00:00Z"}
    gh = FakeGh(runs=[*pr_runs, morning, yesterday], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 11, 0, tzinfo=TZ), gh) == 1
    assert gh.dispatches() == []
    out = capsys.readouterr().out
    assert "already dispatched today: 7" in out and "daily or a merge dispatch" in out


def test_a_dispatch_yesterday_does_not_block_today(tmp_path):
    yesterday = {**NEW_RUN, "databaseId": 6, "status": "completed", "createdAt": "2026-11-19T02:00:00Z"}
    gh = FakeGh(runs=[yesterday], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 0
    assert len(gh.dispatches()) == 1
    listed = [c for c in gh.calls if "--created" in c]
    assert listed and listed[0][listed[0].index("--created") + 1] == ">=2026-11-19"   # 00:00 +07 is 17:00 UTC


def test_a_published_status_gap_is_not_dispatched(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    state = dispatch_setup(tmp_path, posts=(("2026-11-20", "published"),))
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 9, 0, tzinfo=TZ), gh) == 1
    assert gh.calls == []
    assert "linkedin: status published; a publish run posts only approved posts" in capsys.readouterr().out


def test_a_missing_gh_exits_2(tmp_path, capsys):
    def missing(cmd, **kwargs):
        raise FileNotFoundError("gh")

    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), missing) == 2
    assert "dispatch:" in capsys.readouterr().err


def test_a_poll_failure_after_the_dispatch_is_not_an_error(tmp_path, capsys):
    gh = FakeGh(runs=[DONE_RUN], after_dispatch=NEW_RUN)
    gh.fail_list_after_dispatch = True
    state = dispatch_setup(tmp_path)
    assert run_dispatch(tmp_path, state, dt.datetime(2026, 11, 20, 8, 50, tzinfo=TZ), gh) == 0
    assert len(gh.dispatches()) == 1
    assert "dispatched; run not confirmed" in capsys.readouterr().err
