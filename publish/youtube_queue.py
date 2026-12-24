"""Pick the staged YouTube batches that the daily youtube-upload run drains, oldest first.

``motion-studio stage-upload`` stages each batch as a DRAFT release tagged ``yt-<job>-<lang>`` and uploads
``manifest.json`` last, so a draft without it is still being staged and waits. The workflow lists the releases with
GITHUB_TOKEN (drafts are listed only for push access) and runs:

    gh api --paginate "repos/$GITHUB_REPOSITORY/releases" > releases.json
    python -m publish.youtube_queue --releases releases.json

It prints one tag per line: draft releases whose tag starts with ``yt-``, that hold ``manifest.json``, oldest first
(``created_at``, then tag). A batch whose upload has started (``result.json`` on the release) is picked again, so the
next run continues it; so is a complete batch whose live check (youtube_live_check) has not passed: nothing is uploaded
again, only the check runs. With a ``PAUSE`` file at the repository root it prints nothing and says why on stderr.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .common import ROOT, paused

TAG_RE = re.compile(r"yt-[A-Za-z0-9][A-Za-z0-9._-]*")
MANIFEST = "manifest.json"


def read_releases(text: str) -> list[dict]:
    """Releases from the GitHub API output: one JSON array, or several (``gh api --paginate`` prints one per page)."""
    decoder, pos, out = json.JSONDecoder(), 0, []
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            return out
        value, pos = decoder.raw_decode(text, pos)
        for rel in value if isinstance(value, list) else [value]:
            if isinstance(rel, dict):
                out.append(rel)


def staged(releases: list[dict]) -> list[str]:
    """Tags of the staged batches, oldest first. Published releases, other tags and half-staged drafts are left out."""
    picked = {}
    for rel in releases:
        if not isinstance(rel, dict):
            continue
        tag = rel.get("tag_name")
        if rel.get("draft") is not True or not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
            continue
        names = {a.get("name") for a in rel.get("assets") or []
                 if isinstance(a, dict) and a.get("state", "uploaded") == "uploaded"}
        if MANIFEST not in names:
            continue
        created = str(rel.get("created_at") or "")
        picked[tag] = min(picked.get(tag, created), created)  # two drafts with one tag: the older one counts
    return sorted(picked, key=lambda tag: (picked[tag], tag))


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description="Print the tags of the staged YouTube batches, oldest first")
    ap.add_argument("--releases", type=Path, required=True, help="output of gh api --paginate repos/<repo>/releases")
    args = ap.parse_args(argv)
    if paused(root):
        print("PAUSE file present: no batch is picked.", file=sys.stderr)
        return 0
    try:
        tags = staged(read_releases(args.releases.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        print(f"cannot read {args.releases}: {exc}", file=sys.stderr)
        return 1
    for tag in tags:
        print(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
