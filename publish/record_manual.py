"""Record a post made by hand (Chrome, Typefully, a phone) in published.json, and check before posting.

published.json is the one record of what is live. run.py writes API posts; this tool writes manual ones,
so the file is never edited by hand and a manual post can never be posted twice by mistake.

Usage:
  python -m publish.record_manual check  --key KEY --channel CHANNEL
  python -m publish.record_manual record --key KEY --channel CHANNEL --url URL [--id ID] [--via chrome] [--at ISO]

Before a hand post, `check` must say "not posted yet" and the live profile must not show the post. Right after it,
`record` with the live URL. For X and LinkedIn the post time is read from the id in the URL (or --id): X status ids
and LinkedIn activity ids hold their creation time (status URLs, feed/update/urn:li:activity URLs and the copy-link
shape /posts/<slug>-activity-<id>-<suffix>). --at may be left out there; when it is given and differs from that time
by more than MAX_SKEW, the record is refused (a record made later with --at = now reads as a late post). An x or
linkedin link with no id that holds a time needs --at. For other channels --at defaults to now.

KEY is the post date for repo posts (2026-11-16), `article:<slug>` for articles, or a stable slug for posts
made outside the weekly folders (for example `notes:en-4-agent-loop`).
Exit codes: check → 0 not posted yet, 1 already posted (prints where); record → 0 written, 1 already
recorded (nothing changed), 2 bad arguments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

from publish.common import ROOT, State

X_EPOCH_MS = 1288834974657          # Twitter snowflake epoch, 2010-11-04
MAX_SKEW = dt.timedelta(minutes=10)
_X_URL = re.compile(r"^https://(?:www\.|mobile\.)?(?:x|twitter)\.com/[^/]+/status/(\d{6,20})")
_LINKEDIN_URL = re.compile(r"urn(?::|%3A)li(?::|%3A)(?:activity|share|ugcPost)(?::|%3A)(\d{6,20})", re.IGNORECASE)
_LINKEDIN_COPY_LINK = re.compile(r"linkedin\.com/posts/[^/?#]*-activity-(\d{6,20})(?:-[^/?#]*)?", re.IGNORECASE)
TIMED_CHANNELS = ("x", "linkedin")   # their post ids hold the post time
CHANNELS = ("x", "linkedin", "facebook", "telegram", "youtube", "devto", "hashnode", "threads", "bluesky")
_KEY = re.compile(r"^[a-z0-9][a-z0-9:._-]{2,80}$")


def time_from_id(channel: str, url: str, post_id: str = "") -> dt.datetime | None:
    """The creation time held in an X status id or a LinkedIn activity id, or None for other links."""
    if channel == "x":
        m = _X_URL.match(url)
        raw, offset = (m.group(1) if m else post_id), X_EPOCH_MS
    elif channel == "linkedin":
        m = _LINKEDIN_URL.search(url) or _LINKEDIN_COPY_LINK.search(url) or _LINKEDIN_URL.search(post_id)
        raw, offset = (m.group(1) if m else post_id), 0
    else:
        return None
    if not raw or not raw.isdigit():
        return None
    ms = (int(raw) >> 22) + offset
    if ms <= offset:
        return None
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).replace(microsecond=0)


def _parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="python -m publish.record_manual", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("check", "record"):
        s = sub.add_parser(name)
        s.add_argument("--key", required=True)
        s.add_argument("--channel", required=True, choices=CHANNELS)
        s.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
        if name == "record":
            s.add_argument("--url", required=True)
            s.add_argument("--id", default="")
            s.add_argument("--via", default="manual", help="chrome, typefully, phone, ...")
            s.add_argument("--at", default="",
                           help="ISO time of the post; default: from the id for x and linkedin, else now")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if not _KEY.match(args.key):
        print(f"bad --key {args.key!r}: lower case letters, digits and : . _ - only", file=sys.stderr)
        return 2
    state = State(args.root)
    existing = state.data.get(args.key, {}).get(args.channel)

    if args.cmd == "check":
        if existing:
            print(f"ALREADY POSTED {args.key} on {args.channel}: {existing.get('url', '?')} at {existing.get('at', '?')}")
            return 1
        print(f"not posted yet: {args.key} on {args.channel}")
        return 0

    if not args.url.startswith("https://"):
        print("--url must be the https link of the live post", file=sys.stderr)
        return 2
    if existing:
        print(f"already recorded {args.key} on {args.channel}: {existing.get('url', '?')} (nothing changed)")
        return 1
    from_id = time_from_id(args.channel, args.url, args.id)
    if args.channel in TIMED_CHANNELS and not from_id and not args.at:
        print(f"no post time in this {args.channel} link or --id; give --at with the time of the post "
              "(recording now would date it to the time of recording)", file=sys.stderr)
        return 2
    try:
        when = dt.datetime.fromisoformat(args.at) if args.at else (from_id or dt.datetime.now(dt.timezone.utc))
    except ValueError:
        print(f"bad --at {args.at!r}: use ISO 8601, for example 2026-11-13T08:40+07:00", file=sys.stderr)
        return 2
    if when.tzinfo is None:
        print("--at needs a UTC offset, for example +07:00", file=sys.stderr)
        return 2
    if args.at and from_id and abs(when - from_id) > MAX_SKEW:
        print(f"--at {when.isoformat()} is not the post time {from_id.isoformat()} held in its id; "
              "leave --at out to use the id's time", file=sys.stderr)
        return 2
    if from_id and not args.at:
        print(f"post time from the id: {from_id.isoformat()}")
    result = {"url": args.url, "manual": True, "via": args.via}
    if args.id:
        result["id"] = args.id
    state.record(args.key, args.channel, result, when)
    state.save()
    print(f"recorded {args.key} on {args.channel}: {args.url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
