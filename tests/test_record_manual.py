import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publish import record_manual as rm  # noqa: E402

URL = "https://x.com/example/status/1"


def run(tmp_path, *args):
    return rm.main([*args, "--root", str(tmp_path)])


def test_check_then_record_then_check_again(tmp_path, capsys):
    assert run(tmp_path, "check", "--key", "notes:en-4-agent-loop", "--channel", "x") == 0
    assert run(tmp_path, "record", "--key", "notes:en-4-agent-loop", "--channel", "x", "--url", URL,
               "--via", "chrome", "--at", "2026-11-12T09:00+07:00") == 0
    data = json.loads((tmp_path / "published.json").read_text())
    entry = data["notes:en-4-agent-loop"]["x"]
    assert entry == {"url": URL, "manual": True, "via": "chrome", "at": "2026-11-12T02:00:00+00:00"}
    assert run(tmp_path, "check", "--key", "notes:en-4-agent-loop", "--channel", "x") == 1
    assert "ALREADY POSTED" in capsys.readouterr().out


def test_record_twice_changes_nothing(tmp_path):
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "linkedin", "--url", URL) == 0
    before = (tmp_path / "published.json").read_text()
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "linkedin",
               "--url", "https://www.linkedin.com/feed/update/other") == 1
    assert (tmp_path / "published.json").read_text() == before


def test_other_channel_same_key_is_separate(tmp_path):
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "x", "--url", URL) == 0
    assert run(tmp_path, "check", "--key", "2026-11-16", "--channel", "linkedin") == 0


def test_keeps_existing_api_records(tmp_path):
    (tmp_path / "published.json").write_text(json.dumps({"2026-11-16": {"telegram": {"id": 5, "url": "https://t.me/c/5", "at": "x"}}}))
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "x", "--url", URL) == 0
    data = json.loads((tmp_path / "published.json").read_text())
    assert set(data["2026-11-16"]) == {"telegram", "x"}


def test_bad_arguments(tmp_path):
    assert run(tmp_path, "record", "--key", "Bad Key", "--channel", "x", "--url", URL) == 2
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "x", "--url", "http://insecure") == 2
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "x", "--url", URL, "--at", "2026-11-12T09:00") == 2
    assert run(tmp_path, "record", "--key", "2026-11-16", "--channel", "myspace", "--url", URL) == 2
    assert not (tmp_path / "published.json").exists()


def _snowflake(iso, epoch_ms):
    import datetime as dt
    ms = int(dt.datetime.fromisoformat(iso).timestamp() * 1000)
    return str((ms - epoch_ms) << 22)


def test_x_post_time_comes_from_the_status_id(tmp_path, capsys):
    sid = _snowflake("2026-11-17T01:30:00+00:00", rm.X_EPOCH_MS)
    url = f"https://x.com/example/status/{sid}"
    assert run(tmp_path, "record", "--key", "2026-11-17", "--channel", "x", "--url", url) == 0
    entry = json.loads((tmp_path / "published.json").read_text())["2026-11-17"]["x"]
    assert entry["at"] == "2026-11-17T01:30:00+00:00"
    assert "post time from the id" in capsys.readouterr().out


def test_linkedin_post_time_comes_from_the_activity_id(tmp_path):
    aid = _snowflake("2026-11-18T01:15:00+00:00", 0)
    url = f"https://www.linkedin.com/feed/update/urn:li:activity:{aid}/"
    assert run(tmp_path, "record", "--key", "2026-11-18", "--channel", "linkedin", "--url", url) == 0
    entry = json.loads((tmp_path / "published.json").read_text())["2026-11-18"]["linkedin"]
    assert entry["at"] == "2026-11-18T01:15:00+00:00"


def test_at_far_from_the_id_time_is_refused(tmp_path, capsys):
    sid = _snowflake("2026-11-17T01:30:00+00:00", rm.X_EPOCH_MS)
    url = f"https://x.com/example/status/{sid}"
    # recorded a day later with --at = the time of recording: the mistake this guard stops
    assert run(tmp_path, "record", "--key", "2026-11-17", "--channel", "x", "--url", url,
               "--at", "2026-11-18T09:00+07:00") == 2
    assert "not the post time" in capsys.readouterr().err
    assert not (tmp_path / "published.json").exists()
    # an --at within a few minutes of the id time is accepted as given
    assert run(tmp_path, "record", "--key", "2026-11-17", "--channel", "x", "--url", url,
               "--at", "2026-11-17T08:32+07:00") == 0


def test_time_from_id_ignores_other_channels_and_bad_ids():
    assert rm.time_from_id("facebook", "https://www.facebook.com/1/posts/2") is None
    assert rm.time_from_id("x", "https://x.com/example/status/1") is None
    assert rm.time_from_id("x", "https://example.com/", "abc") is None
    sid = _snowflake("2026-12-01T00:00:00+00:00", rm.X_EPOCH_MS)
    assert rm.time_from_id("x", "https://example.com/", sid).isoformat() == "2026-12-01T00:00:00+00:00"
