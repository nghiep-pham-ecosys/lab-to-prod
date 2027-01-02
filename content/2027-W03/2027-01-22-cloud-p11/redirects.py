"""Toy example: a guard that reads the first words of a shell line, checked against the real shell.

A small rewrite of the idea of ecosys PR 227. Each line calls `gh` with one redirect at one of five positions. Bash runs
every line with a stub `gh` (nothing real is called), so bash itself says which lines ask for a merge. Two guards read
the same lines as text.
Simpler than the real hooks: every redirect here is one plain word, and a quoted `>` would be misread. The old hook also
had a second check that caught a redirect in front of `gh`; the first guard here has none.

Run: python redirects.py   (output: redirects.expected; needs bash)
"""

import os
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

REDIRECTS = [">/dev/null", "2>/dev/null", "</dev/null", "2>&1"]
REDIRECT = re.compile(r"[0-9]*[<>]+&?[^<>&]+")


def lines(words):
    """The words with one redirect before, between or after them."""
    return [" ".join(words[:k] + [r] + words[k:]) for r in REDIRECTS for k in range(len(words) + 1)]


def reads_first_words(line):
    return shlex.split(line)[:3] == ["gh", "pr", "merge"]


def skips_redirects(line):
    return [w for w in shlex.split(line) if not REDIRECT.fullmatch(w)][:3] == ["gh", "pr", "merge"]


def bash_merges(line, folder):
    """Run the line with the stub first on PATH; the stub writes down its arguments."""
    log = Path(folder) / "log"
    log.write_text("")
    env = {"PATH": f"{folder}:{os.environ['PATH']}", "STUB_LOG": str(log)}
    subprocess.run(["bash", "--norc", "-c", line], env=env, check=True, capture_output=True)
    return log.read_text().startswith("pr merge ")


with tempfile.TemporaryDirectory() as folder:
    stub = Path(folder) / "gh"
    stub.write_text('#!/bin/sh\necho "$@" > "$STUB_LOG"\n')
    stub.chmod(0o755)
    merges = [x for x in lines(["gh", "pr", "merge", "1"]) if bash_merges(x, folder)]
    others = [x for x in lines(["gh", "pr", "view", "1"]) if not bash_merges(x, folder)]

print(f"bash: {len(merges)} lines merge, {len(others)} lines do not")
for name, guard in (("first words", reads_first_words), ("redirects skipped", skips_redirects)):
    missed = [x for x in merges if not guard(x)]
    wrong = [x for x in others if guard(x)]
    print(f"{name + ':':<18} missed {len(missed):>2} of {len(merges)} merges, {len(wrong)} false alarms")
print("one that got past:", next(x for x in merges if x.startswith("gh >") and not reads_first_words(x)))
