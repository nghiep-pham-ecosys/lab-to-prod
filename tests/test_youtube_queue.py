"""publish/youtube_queue.py: which staged YouTube batches the daily run uploads, in which order."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publish import youtube_queue as yq  # noqa: E402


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
