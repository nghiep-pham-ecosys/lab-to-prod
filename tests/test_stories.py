"""The stories section: approval check, separation from the posting pipeline, fonts. Synthetic chapters only."""
import datetime as dt
import io
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "stories"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import automerge_gate as g  # noqa: E402
import validate as v  # noqa: E402
from publish import run as runner  # noqa: E402
from publish.common import Context, load_articles, load_config, load_posts  # noqa: E402

TODAY = dt.date(2026, 6, 1)


@pytest.fixture
def chapter(tmp_path):
    """A repo with one chapter: English dated 2026-01-04, Vietnamese 2026-01-05, approved on 2026-01-03."""
    folder = v.stories_dir(tmp_path) / "sample-chapter"
    shutil.copytree(FIXTURES / "sample-chapter", folder)
    approve(folder)
    return folder


def approve(folder, day=dt.date(2026, 1, 3), digest=None):
    (folder / "approval.yaml").write_text(yaml.safe_dump({"approved": day, "digest": digest or v.story_digest(folder)}))


def correct(folder, updated="2026-01-10", correction="2026-01-09", name="en.md"):
    """Correct one language after its publish date. None leaves the key out."""
    if updated is not None:
        path = folder / name
        path.write_text(re.sub(r"(?m)^(date: .*)$", rf"\1\nupdated: {updated}", path.read_text(encoding="utf-8")), encoding="utf-8")
    approve(folder)
    if correction is not None:
        with (folder / "approval.yaml").open("a") as f:
            f.write(f"correction: {correction}\n")


def errors(folder, today=TODAY):
    rep = v.Report()
    v.check_stories(folder.parents[4], rep, today)
    return rep.errors


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_an_approved_chapter_passes(chapter):
    assert errors(chapter) == []


def test_a_missing_approval_fails(chapter):
    (chapter / "approval.yaml").unlink()
    assert any("approval.yaml is missing" in e for e in errors(chapter))


@pytest.mark.parametrize("text", ["", "digest: abc\n", "approved: yes\n", "approved: 2026-01-03 10:00:00\n", "- a\n"])
def test_an_approval_without_a_date_fails(chapter, text):
    (chapter / "approval.yaml").write_text(text)
    assert any("approved must be the approval date" in e for e in errors(chapter))


def test_an_approval_in_the_future_fails(chapter):
    assert any("in the future" in e for e in errors(chapter, today=dt.date(2026, 1, 2)))
    assert errors(chapter, today=dt.date(2026, 1, 3)) == []


def test_an_approval_after_the_first_publish_date_fails(chapter):
    approve(chapter, dt.date(2026, 1, 4))      # the day the English version appears
    assert errors(chapter) == []
    approve(chapter, dt.date(2026, 1, 5))      # the Vietnamese day, one day after the English one
    assert any("after the publish date 2026-01-04" in e for e in errors(chapter))


@pytest.mark.parametrize("name", ["en.md", "vi.md"])
def test_a_missing_language_fails(chapter, name):
    (chapter / name).unlink()
    assert any(f"{name} is missing" in e for e in errors(chapter))


@pytest.mark.parametrize("name, old, new", [
    ("en.md", "Every morning", "Each morning"),
    ("vi.md", "Mỗi sáng", "Mỗi tối"),
    ("en.md", "about a kettle", "about a cup"),      # the title is approved text too
    ("vi.md", "date: 2026-01-05", "date: 2026-01-06"),
])
def test_text_changed_after_the_approval_needs_a_new_one(chapter, name, old, new):
    edit(chapter / name, old, new)
    assert any("digest does not match" in e for e in errors(chapter))
    approve(chapter)
    assert errors(chapter) == []


@pytest.mark.parametrize("updated, correction", [
    ("2026-01-10", "2026-01-09"),
    ("2026-01-10", "2026-01-10"),
    ("2026-01-04", "2026-01-03"),       # the publish date, and the day of the first approval
    ("2026-06-01", "2026-06-01"),       # today
])
def test_an_approved_correction_passes(chapter, updated, correction):
    edit(chapter / "en.md", "Every morning", "Each morning")
    correct(chapter, updated, correction)
    assert errors(chapter) == []


def test_the_newest_updated_date_limits_the_correction(chapter):
    correct(chapter, "2026-01-08", None)
    correct(chapter, "2026-01-10", "2026-01-09", name="vi.md")
    assert errors(chapter) == []


@pytest.mark.parametrize("updated, correction, message", [
    ("2026-01-10", None, "a language has updated"),
    (None, "2026-01-09", "correction needs updated"),
    ("soon", "2026-01-09", "updated must be"),
    ("", "2026-01-09", "updated must be"),
    ("2026-01-10 10:00:00", "2026-01-09", "updated must be"),
    ('"2026-01-10"', "2026-01-09", "updated must be"),
    ("2026-01-10", '"2026-01-09"', "correction must be"),
    ("2026-01-10", "soon", "correction must be"),
    ("2026-01-10", "", "correction must be"),
    ("2026-01-10", "2026-01-09 10:00:00", "correction must be"),
    ("2026-01-03", "2026-01-03", "updated 2026-01-03 is before the publish date 2026-01-04"),
    ("2026-06-02", "2026-01-09", "updated 2026-06-02 is in the future"),
    ("2026-06-02", "2026-06-02", "correction 2026-06-02 is in the future"),
    ("2026-01-10", "2026-01-02", "before the first approval 2026-01-03"),
    ("2026-01-10", "2026-01-11", "after the newest updated date 2026-01-10"),
])
def test_a_wrong_correction_fails(chapter, updated, correction, message):
    correct(chapter, updated, correction)
    assert any(message in e for e in errors(chapter))


@pytest.mark.parametrize("line", ["corrected: 2026-01-09", "note: x", "2026: x"])
def test_an_unknown_approval_key_fails(chapter, line):
    path = chapter / "approval.yaml"
    path.write_text(path.read_text(encoding="utf-8") + line + "\n", encoding="utf-8")
    assert [e for e in errors(chapter) if f"unknown key {line.split(':')[0]};" in e]


def test_a_corrected_text_still_needs_its_digest_and_first_approval(chapter):
    correct(chapter)
    edit(chapter / "en.md", "Every morning", "Each morning")
    assert any("digest does not match" in e for e in errors(chapter))
    correct(chapter, None)
    edit(chapter / "approval.yaml", "approved: 2026-01-03", "approved: 2026-01-05")
    assert [e for e in errors(chapter) if "approved 2026-01-05 is after the publish date" in e]


@pytest.mark.parametrize("ending", [b"\r\n", b"\r"])
def test_cr_characters_fail(chapter, ending):
    path = chapter / "vi.md"
    path.write_bytes(path.read_bytes().replace(b"\n", ending))
    approve(chapter)
    assert any("CR characters" in e for e in errors(chapter))


def test_a_renamed_chapter_needs_a_new_approval(chapter):
    """The folder name is the address of the page, so it is approved too."""
    renamed = chapter.rename(chapter.with_name("other-name"))
    assert any("digest does not match" in e for e in errors(renamed))


def test_a_linked_stories_folder_fails(chapter, tmp_path):
    base = chapter.parent
    base.rename(tmp_path / "elsewhere")
    base.symlink_to(tmp_path / "elsewhere")
    assert any("not a link" in e for e in errors(chapter))
    base.unlink()
    base.symlink_to(tmp_path / "nowhere")
    assert any("not a link" in e for e in errors(chapter))


def set_key(folder, key, value):
    path = folder / "en.md"
    path.write_text(re.sub(rf"(?m)^{key}: .*$", lambda _: f"{key}: {value}", path.read_text(encoding="utf-8")), encoding="utf-8")
    approve(folder)
    return [e for e in errors(folder) if key in e]


@pytest.mark.parametrize("key, low, high", [("title", 1, 70), ("description", 50, 160)])
def test_title_and_description_keep_to_the_limits(chapter, key, low, high):
    for n, ok in ((low - 1, False), (low, True), (high, True), (high + 1, False)):
        assert (set_key(chapter, key, '"' + "ế" * n + '"') == []) is ok, n
    for value in ("2026", "", "[a, b]", '"' + " " * low + '"'):
        assert set_key(chapter, key, value), value


def test_the_limits_are_those_of_the_astro_schema():
    text = (ROOT / "blog" / "src" / "content.config.ts").read_text(encoding="utf-8")
    block = re.search(r"const stories = .*?z\.object\(\{(.*?)\}\)\.strict\(\)", text, re.S).group(1)
    keys = dict(re.findall(r"(?m)^\s*(\w+): (z\..*?),(?:\s*//.*)?$", block))
    assert set(keys) == v.STORY_KEYS | {v.STORY_UPDATED} and keys[v.STORY_UPDATED].endswith(".optional()")
    schema = {k: re.fullmatch(r"z\.string\(\)\.min\((\d+)\)\.max\((\d+)\)", rule) for k, rule in keys.items() if k in v.STORY_LIMITS}
    assert {k: tuple(map(int, m.groups())) for k, m in schema.items()} == v.STORY_LIMITS


def test_text_moved_between_the_files_changes_the_digest(chapter):
    before = v.story_digest(chapter)
    en, vi = (chapter / "en.md").read_bytes(), (chapter / "vi.md").read_bytes()
    (chapter / "en.md").write_bytes(en + vi[:4])
    (chapter / "vi.md").write_bytes(vi[4:])
    assert v.story_digest(chapter) != before


def test_only_the_three_files_are_allowed(chapter):
    (chapter / "photo.png").write_bytes(b"x")
    (chapter.parent / "loose.md").write_text("x")
    assert len([e for e in errors(chapter) if "holds only" in e or "only chapter folders" in e]) == 2


def test_decomposed_vietnamese_fails(chapter):
    path = chapter / "vi.md"
    path.write_text(unicodedata.normalize("NFD", path.read_text(encoding="utf-8")), encoding="utf-8")
    approve(chapter)
    assert any("NFC" in e for e in errors(chapter))


def test_front_matter_is_checked(chapter):
    edit(chapter / "en.md", "date: 2026-01-04", 'date: "soon"\nslug: other')
    found = errors(chapter)
    assert any("exactly the keys" in e for e in found) and any("date must be" in e for e in found)


def test_the_full_run_refuses_a_bad_chapter_even_for_one_week(chapter):
    root = chapter.parents[4]
    (root / "content").mkdir()
    (root / "content" / "calendar.yaml").write_text("{}")
    now = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
    assert v.validate(root, now=now).errors == []
    (chapter / "approval.yaml").unlink()
    assert v.validate(root, now=now).errors and v.validate(root, week="2026-W47", now=now).errors


def test_the_digest_command(chapter, capsys):
    assert v.main(["--story-digest", str(chapter)]) == 0
    assert capsys.readouterr().out.strip() == v.story_digest(chapter)
    (chapter / "vi.md").unlink()
    assert v.main(["--story-digest", str(chapter)]) == 1


def test_samples_are_not_in_the_public_folder():
    public = v.stories_dir(ROOT)
    names = {p.name for p in FIXTURES.iterdir()}
    assert names and not (public.is_dir() and names & {p.name for p in public.iterdir()})


# ---------------------------------------------------------------- the posting pipeline

class NoHTTP:
    def __getattr__(self, name):
        raise AssertionError("the pipeline made a call")


def test_the_pipeline_ignores_stories(chapter):
    """The publisher, the calendar and the automerge gate give the same answers with and without a chapter."""
    root = chapter.parents[4]
    for rel in ("content", "publish/config.yaml", "tools/banned_terms.yaml", "blog/src/content/posts", "published.json"):
        src, dst = ROOT / rel, root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.mp4", "*.pdf")) if src.is_dir() else shutil.copy(src, dst)
    weeks = sorted(p.parent.name for p in (root / "content").glob("*/judge.json"))

    def answers():
        logs = []
        # The story days, and a day of real posts, so that the comparison is not between two empty runs.
        for day in (dt.date(2026, 1, 4), dt.date(2026, 1, 5), dt.date(2026, 12, 14)):
            now = dt.datetime.combine(day, dt.time(8, 15), tzinfo=v.LOCAL_TZ)
            for event in ("merge", "daily"):
                ctx = Context(root, load_config(root), {}, NoHTTP(), now, live=False)
                code = runner.run(ctx, event, date=day)
                logs.append((code, ctx.log))
        return {
            "posts": [p.folder.name for p in load_posts(root)],
            "articles": [a.key for a in load_articles(root)],
            "run": logs,
            "calendar": sorted(v.check_calendar(v.load_calendar(root), v.Report(), root)),
            "gate": [g.gate(root, week) for week in weeks],
        }

    with_story = answers()
    shutil.rmtree(chapter.parent)
    assert with_story == answers()
    assert with_story["posts"] and with_story["articles"] and weeks and any(log for _, log in with_story["run"])
    assert "sample-chapter" not in str(with_story)


def test_a_story_does_not_start_the_publish_workflow():
    cfg = yaml.safe_load((ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8"))
    on = cfg[True]      # YAML reads the key `on` as true
    paths = on["push"]["paths"]
    assert paths and not any(p.startswith(("blog/**", "blog/src/**", "blog/src/content/**", "blog/src/content/stories"))
                             or p in ("**", "*") for p in paths)


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=cwd, check=True, capture_output=True)


@pytest.mark.parametrize("change, stops", [
    ("content/2026-W47/post.md", False),
    ("blog/src/content/posts/a.md", False),
    ("blog/src/content/stories/one/en.md", True),
    ("delete a chapter", True),
])
def test_automerge_stops_on_a_story(tmp_path, change, stops):
    """The step of automerge.yml itself, on a branch of a small repository."""
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "automerge.yml").read_text(encoding="utf-8"))
    steps = doc["jobs"]["automerge"]["steps"]
    names = [s.get("name") for s in steps]
    assert names.index("Check out the pull request branch") < names.index("Refuse stories") < names.index("Gates")
    step, gates = steps[names.index("Refuse stories")], steps[names.index("Gates")]
    assert step["if"] == gates["if"] and "continue-on-error" not in step
    old = tmp_path / "blog" / "src" / "content" / "stories" / "old" / "en.md"
    old.parent.mkdir(parents=True)
    old.write_text("x")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    if change == "delete a chapter":
        old.unlink()
    else:
        (tmp_path / change).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / change).write_text("y")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "change")
    done = subprocess.run(["bash", "-eo", "pipefail", "-c", step["run"]], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == (1 if stops else 0), done.stderr
    assert ("always needs a manual merge" in done.stdout) is stops


def test_pull_requests_build_the_sample_chapters():
    doc = yaml.safe_load((ROOT / ".github" / "workflows" / "blog.yml").read_text(encoding="utf-8"))
    step = next(s for s in doc["jobs"]["build"]["steps"] if s.get("run") == "npm run check:stories")
    assert step["if"] == "github.event_name == 'pull_request'" and step["working-directory"] == "blog"


# ---------------------------------------------------------------- fonts

VIETNAMESE = sorted({c for base in "aăâeêioôơuưyAĂÂEÊIOÔƠUƯY" for tone in ("", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323")
                     for c in unicodedata.normalize("NFC", base + tone)} | set("đĐ"))


def font_faces():
    brand = yaml.safe_load((ROOT / "brand" / "brand.yaml").read_text(encoding="utf-8"))
    return sorted({f for o in brand["options"].values() for f in o["fonts"].values()})


def draw(font, ch):
    im = Image.new("L", (80, 90))
    ImageDraw.Draw(im).text((15, 15), ch, font=font, fill=255)
    return im.tobytes()


@pytest.mark.parametrize("name", font_faces())
def test_the_web_fonts_draw_every_vietnamese_letter(name):
    """Letters in the range of StoryFonts.astro come from <name>-vi.woff2, the others from the site font."""
    css = (ROOT / "blog" / "src" / "components" / "StoryFonts.astro").read_text(encoding="utf-8")
    spans = [(int(a, 16), int(b or a, 16)) for a, b in re.findall(r"U\+([0-9A-F]{4})(?:-([0-9A-F]{4}))?", css)]
    files = {True: ROOT / "blog" / "src" / "assets" / "fonts" / f"{name}-vi.woff2",
             False: ROOT / "blog" / "public" / "fonts" / f"{name}.woff2"}
    fonts = {k: ImageFont.truetype(io.BytesIO(p.read_bytes()), 40) for k, p in files.items()}
    blank = {k: draw(f, "\u4e00") for k, f in fonts.items()}      # a letter none of them has: the "missing" box
    assert len(VIETNAMESE) == 146
    missing = []
    for ch in VIETNAMESE:
        k = any(a <= ord(ch) <= b for a, b in spans)
        if draw(fonts[k], ch) in (blank[k], draw(fonts[k], " ")):
            missing.append(ch)
    assert missing == []
