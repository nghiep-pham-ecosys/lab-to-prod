"""Turn approved YouTube copy into the apply.json asset that publish/youtube_metadata.py reads.

Inputs (written in the author's workspace when he reviews the channel copy, not kept in this repository):

- the approved apply file: ``{"status": "approved", "items": [{"id", "kind", "job", "title", "title_changed",
  "description", "playlist_now", "playlist_add", "playlist_remove"}, ...]}``;
- the playlist copy as markdown: one ``## <n>. <playlist title>`` section per playlist, holding a ``- Description``
  line (``- Description: <n> bytes``; the size is checked when given) followed by a fenced ``text`` block with
  the description.

    python tools/youtube_apply_asset.py --apply APPLY --playlists PLAYLISTS_MD --tag ytmeta-<name> --out apply.json

Playlist entries come first, then the videos in the order of the approved file. The result is checked with the same
rules as the workflow (publish/youtube_metadata.check_apply) and is not written when a problem is found. A file whose
status is not ``approved`` is refused.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from publish.youtube_metadata import VERSION, check_apply  # noqa: E402

HEADING_RE = re.compile(r"^## \d+\.\s+(?P<title>.+?)\s*$")
BYTES_RE = re.compile(r"(\d[\d,]*)\s*bytes")


def parse_playlists(text: str) -> list[dict]:
    """Playlist entries (title, description) from the markdown, in file order."""
    out, title, after_label, block, stated = [], None, False, None, None
    for line in text.splitlines():
        if block is not None:
            if line.strip() == "```":
                desc = "\n".join(block).strip()
                if stated is not None and stated != len(desc.encode("utf-8")):
                    raise ValueError(f"the description of {title!r} is {len(desc.encode('utf-8'))} bytes, "
                                     f"but its label says {stated}")
                out.append({"type": "playlist", "title": title, "description": desc})
                title, after_label, block, stated = None, False, None, None
            else:
                block.append(line)
            continue
        heading = HEADING_RE.match(line)
        if heading:
            title, after_label = heading["title"], False
        elif title and line.startswith("- Description"):
            after_label = True
            size = BYTES_RE.search(line)
            stated = int(size[1].replace(",", "")) if size else None
        elif title and after_label and line.strip() == "```text":
            block = []
    if block is not None:
        raise ValueError(f"the description block of {title!r} is not closed")
    return out


def convert(approved: dict, playlists: list[dict], tag: str) -> dict:
    if approved.get("status") != "approved":
        raise ValueError(f"status is {approved.get('status')!r}; only an approved file is converted")
    videos = []
    for it in approved.get("items") or []:
        videos.append({"type": "video", "id": it.get("id"), "kind": it.get("kind"), "job": it.get("job", ""),
                       "title": it.get("title"), "description": it.get("description"),
                       "playlist_add": list(it.get("playlist_add") or []),
                       "playlist_remove": list(it.get("playlist_remove") or [])})
    data = {"version": VERSION, "tag": tag, "approved": str(approved.get("written") or ""),
            "items": playlists + videos}
    problems = check_apply(data, tag)
    if problems:
        raise ValueError("the converted file is refused:\n" + "\n".join(f"  - {p}" for p in problems))
    return data


def unknown_playlists(data: dict) -> list[str]:
    """Titles that videos are added to or removed from but that have no playlist entry (not an error: the playlist
    must then exist on the channel under that exact title)."""
    known = {it["title"] for it in data["items"] if it["type"] == "playlist"}
    used = {t for it in data["items"] if it["type"] == "video" for t in it["playlist_add"] + it["playlist_remove"]}
    return sorted(used - known)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the apply.json release asset from the approved YouTube copy")
    ap.add_argument("--apply", type=Path, required=True, help="the approved apply file (JSON)")
    ap.add_argument("--playlists", type=Path, required=True, help="playlist copy (markdown)")
    ap.add_argument("--tag", required=True, help="tag of the draft release, ytmeta-<name>")
    ap.add_argument("--out", type=Path, required=True, help="where to write apply.json")
    args = ap.parse_args(argv)
    try:
        approved = json.loads(args.apply.read_text(encoding="utf-8"))
        playlists = parse_playlists(args.playlists.read_text(encoding="utf-8"))
        data = convert(approved, playlists, args.tag)
    except (OSError, ValueError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    videos = [it for it in data["items"] if it["type"] == "video"]
    print(f"wrote {args.out.name}: {len(data['items']) - len(videos)} playlist(s), {len(videos)} video(s), "
          f"{sum(len(it['playlist_add']) for it in videos)} playlist add(s), "
          f"{sum(len(it['playlist_remove']) for it in videos)} remove(s)")
    for title in unknown_playlists(data):
        print(f"NOTE no playlist entry for {title!r}: it must exist on the channel under that exact title")
    return 0


if __name__ == "__main__":
    sys.exit(main())
