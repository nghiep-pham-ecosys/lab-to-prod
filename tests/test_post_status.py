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
