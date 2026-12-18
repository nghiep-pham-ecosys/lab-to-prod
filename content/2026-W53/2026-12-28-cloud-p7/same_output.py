"""Compare two build folders file by file. Toy example, written fresh for this note.

lab-to-prod PR #94 checked a dependency patch by building the blog before and after and comparing the output:
42 pages, 84 files, all identical. This script is a small version of that check: hash every file under two
folders and report files that are new, missing or different.

The run below uses two made-up folders built in a temporary directory: one where the patch changed nothing, and
one where it changed one byte in one page, so you can see both answers.

Run (Python 3.12, stdlib only):  python same_output.py            (toy run)
                                 python same_output.py OLD NEW    (your own two build folders)
"""

import hashlib
import sys
import tempfile
from pathlib import Path


def digests(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def compare(old: Path, new: Path) -> str:
    a, b = digests(old), digests(new)
    changed = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
    missing, added = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
    same = len(a.keys() & b.keys()) - len(changed)
    return f"{same} of {len(a)} identical; changed {changed}, missing {missing}, new {added}"


def toy_site(root: Path, page_text: str) -> None:
    for i in range(3):
        (root / f"notes/{i}").mkdir(parents=True, exist_ok=True)
        (root / f"notes/{i}/index.html").write_text(page_text if i == 2 else f"<p>note {i}</p>")
    (root / "rss.xml").write_text("<rss/>")


if len(sys.argv) == 3:
    print(compare(Path(sys.argv[1]), Path(sys.argv[2])))
else:
    with tempfile.TemporaryDirectory() as tmp:
        old, same, diff = (Path(tmp) / n for n in ("old", "same", "diff"))
        toy_site(old, "<p>note 2</p>")
        toy_site(same, "<p>note 2</p>")
        toy_site(diff, "<p>note 2 </p>")
        print("patch that changed nothing:", compare(old, same))
        print("patch that changed a page: ", compare(old, diff))
