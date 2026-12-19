"""A "not under /tmp" check that resolves symlinks first misses a venv in /tmp. Toy example, written fresh.

nghiep-motion-studio PR #126 makes long jobs refuse inputs, venvs and output folders under /tmp, because a WSL
restart after an out-of-memory stop emptied /tmp in the middle of a multi-hour render. Its first commit resolved
each path and then asked whether it lay under /tmp. The commit that addressed review checks each path as written
and resolved: a venv's bin/python is a link to the system python, and a link elsewhere can point into /tmp.

No real /tmp here. Two temporary folders stand in: `tmp` for /tmp and `usr` for the system python's folder.

Run (Python 3.12, stdlib only):  python tmp_check.py
"""

import tempfile
from pathlib import Path


def inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def resolved_only(p: Path, tmp: Path) -> bool:
    return inside(p.resolve(), tmp)


def as_written_too(p: Path, tmp: Path) -> bool:
    # p is absolute here; the PR makes a path absolute (os.path.abspath) before both checks
    return inside(p, tmp) or inside(p.resolve(), tmp)


with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
    # toy example: tmp stands in for /tmp
    tmp, usr = Path(a).resolve(), Path(b).resolve()
    (usr / "python3.12").write_text("")
    (tmp / "venv" / "bin").mkdir(parents=True)
    p = tmp / "venv" / "bin" / "python"
    p.symlink_to(usr / "python3.12")  # what a venv's bin/python is: a link out of the venv
    (tmp / "scenes.json").write_text("{}")
    link_into_tmp = usr / "scenes.json"
    link_into_tmp.symlink_to(tmp / "scenes.json")  # the other case: a link elsewhere that points into tmp

    cases = [
        ("tmp/venv/bin/python (venv in tmp)", p),
        ("usr/scenes.json (link into tmp)", link_into_tmp),
        ("usr/python3.12 (outside tmp)", usr / "python3.12"),
    ]
    print(f"{'path':36} {'resolved only':>14} {'as written too':>15}")
    for label, path in cases:
        print(f"{label:36} {str(resolved_only(path, tmp)):>14} {str(as_written_too(path, tmp)):>15}")
