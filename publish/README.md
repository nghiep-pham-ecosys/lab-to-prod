# Publish

`run.py` posts approved content through each platform's free official API and records every
success in `published.json` at the repository root. It is a dry run unless `--live` is given.

| Channel | Mode | Trigger | What happens | Secrets |
| --- | --- | --- | --- | --- |
| Facebook Page | api | merge | photo post, scheduled by Facebook for 08:30 on the post's day | `FB_PAGE_ID`, `FB_PAGE_TOKEN` |
| YouTube | api | merge | Short uploaded as private with `publishAt`, then the SRT as captions | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` |
| YouTube (long videos) | api | daily queue | staged batches from draft releases, uploaded as private with `publishAt`, then the SRTs as captions (see below) | the same three |
| LinkedIn | api | daily | post with image, or a document post when the folder has `linkedin.pdf`; then the blog link as first comment (best effort) | `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_PERSON_URN` |
| Telegram | api | daily | image with caption and blog link | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL` |
| DEV | api | daily | Saturday article with `canonical_url` to the blog | `DEVTO_API_KEY` |
| Hashnode | manual | export | `hashnode-<slug>.md` to paste; the API needs a paid plan since 13 May 2026 | none |
| X | manual | export | `x.md` per post and `x-schedule.md` per week; the API is pay-per-use | none |

Switch a channel between `api`, `manual` and `off` in `config.yaml`.

## Commands

```bash
uv run --with-requirements tools/requirements.txt python -m publish.run --event merge
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.run --event daily --date 2026-11-16
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.run export --week 2026-W47
```

Add `--only telegram` to limit a run to one channel. Add `--live` to really post; never do
that without the author's go-ahead for that channel.

## Long videos from nghiep-motion-studio

Long videos (10-20 minutes) and their Shorts do not live in this repository. `motion-studio stage-upload` checks
that the video passed its quality gate, builds the metadata (title, description with chapter timestamps, tags,
language, publish time, optional `synthetic_media`) and stages the mp4s, their SRTs and `manifest.json` as assets of a
**draft** release here. Draft releases are visible only to people with push access, so nothing is public yet.
Videos carry no AI label: no "made with AI" text in the description, title or video (decided 2026-12-23). YouTube
does not ask creators to disclose their own cloned voice or clearly unrealistic animation (YouTube Help answer
14328491, "Disclosing use of GenAI content", read 2026-12-23). `publish.youtube_release` passes `synthetic_media`
through as YouTube's altered or synthetic content flag (`containsSyntheticMedia`), defaults it to `false` and
refuses a value that is not `true` or `false`. AI-generated music still must be disclosed: such a video sets
`synthetic_media: true`.

Staging is the author's approval of a batch. The `youtube-upload` workflow (`.github/workflows/youtube-upload.yml`)
drains the queue every day at 08:07 UTC (00:07 or 01:07 Pacific, after YouTube's daily reset at midnight Pacific
time), with a backup run at 12:37 UTC; GitHub may start either hours late (lab-to-prod#32), still after the reset:

1. `python -m publish.youtube_queue` picks the staged batches: draft releases tagged `yt-<job>-<lang>` that hold
   `manifest.json` (stage-upload adds it last, so a draft still being staged waits), oldest first. A batch whose
   upload has started is picked again and continues.
2. For each batch, in that order: download, `python -m publish.youtube_release --live`, keep `result.json` on the
   draft release, read the batch back from YouTube (`python -m publish.youtube_live_check`, see "Live check" below),
   keep `result.json` again with the outcome, delete the release when the batch is complete and the check passed.
3. When YouTube answers `uploadLimitExceeded` (the channel's daily uploads) or `quotaExceeded` (the project's daily
   units), the run makes no more calls. The job summary lists the batches that wait, the run ends **green**, and the
   next day's run continues from `result.json`. A video whose captions or playlist step was stopped by the limit is
   not uploaded again; the next run finishes only that step.
4. A batch that fails (bad manifest, some publish times in the past, release not a draft) turns the run red, but the
   batches after it still go up. Fix it, or run it by hand with `publish_at`, or delete its draft.
5. A **stale** batch does not turn the queue red. A batch is stale when every item is past its publish time and the only
   thing left is items that were never uploaded. The queue leaves it out, with one warning and one line in the job
   summary. A live run then puts the asset `stale-<hash>.json` on the draft, and later runs only log that they leave
   the batch out. To bring it back:
   - run it by hand with `publish_at`, or
   - stage it again with new times. If the draft holds `result.json`, `stage-upload` refuses it: delete the draft first
     when nothing of the batch is uploaded, else use `publish_at`.

   When some items are uploaded, never delete the draft and stage the batch again: the video ids would be lost and those
   items would go up twice. The warning then offers only `publish_at`.

   The mark counts only for the same `manifest.json` and `result.json` assets and the same missing items, so a batch
   that is staged again, or run by hand without finishing, is reported again when it is stale. It is its own
   asset because `stage-upload` refuses a draft with `result.json`, and because the video ids in that file must not be
   rewritten for a notice. A batch started by hand
   with its tag skips this check and still fails when its times are past. So does a batch whose last publish time
   passes between the queue's pick and its upload; the next run reports it as stale.

By hand, dispatch through the helper. It refuses while another `youtube-upload` run is queued or in progress (the
concurrency group keeps one pending run, so a second dispatch cancels the first) and when the videos uploaded today
plus the batch pass the daily upload limit (10; restage with tomorrow's times instead). Without `--go` it only prints
the command; with `--go` it dispatches and watches the run to its end:

```bash
uv run --with-requirements tools/requirements.txt python -m publish.youtube_dispatch --tag <tag> --live --go
```

The raw commands it runs:

```bash
gh workflow run youtube-upload.yml
```

```bash
gh workflow run youtube-upload.yml -f tag=<tag> -f live=true
```

The first is a dry run of the whole queue: it downloads every staged batch, checks `manifest.json` and prints the
plan without calling Google (`-f live=true` drains the queue now). The second uploads one batch now; without
`live=true` it is a dry run of that batch. `python -m publish.youtube_release` uploads every item as **private** with
`publishAt` (YouTube makes it public then), adds the SRT as captions and logs the quota of every call.
`-f publish_at=<ISO time>` (with `tag`) moves the whole batch, keeping the spacing between the video and its Shorts.
A publish time in the past is refused: when a batch waited in the queue past its first publish time, move it by hand.
Exit codes of `youtube_release`: 0 complete (or a clean dry run), 1 something failed, 3 stopped at a daily limit.

- `result.json` (video ids, links, quota) is written after every upload and kept on the draft release, so a re-run
  skips what is already up; a job cut short by its timeout keeps it too. It also goes to the job summary and to an
  artifact: `youtube-upload-<tag>` for a run by tag, which `motion-studio finish-upload` reads to write its upload
  record and free the disk, or `youtube-upload-queue` with `<tag>/result.json` per batch for a queue run (pass that
  file to `finish-upload --result`).
- An item with a `playlist` block (`title`, optional `description`, optional `privacy`: `public` by default,
  `unlisted` or `private`) lands in that playlist. The playlist is found by exact title among the channel's own
  playlists (`playlists.list` with `mine=true`, every page), created when missing (`playlists.insert`), and the video
  is added (`playlistItems.insert`) unless `playlistItems.list` shows it is already there. The playlist id is kept in
  `result.json`, so a re-run neither creates a second playlist nor adds a video twice. When `playlistItems.insert`
  answers HTTP 409 (seen on the first insert into a playlist created seconds before), one `playlistItems.list` checks
  whether the video is there anyway; if not, the run waits 5 s and inserts once more. A failed playlist step leaves
  the batch incomplete; the re-run retries only that step. Quota: 1 unit per list call, 50 per insert. The dry run
  prints the playlist plan and calls nothing.
- A long video with a `thumbnail` (the name of a PNG or JPEG asset, at most 2 MiB; `motion-studio stage-upload
  --thumbnail`) gets it as its custom thumbnail after the upload, captions and playlist (`thumbnails.set`, 50 units). A
  refused thumbnail does not fail the upload: the run stays green, `result.json` keeps the reason
  (`thumbnail: {"set": false, "error": ...}`) and the job summary shows it. The draft release stays, and the next run
  tries only the thumbnail again. After 3 refusals the summary asks for it to be set in YouTube Studio, and the live
  check fails until it is. `quotaExceeded` stops the run as above and does not use up a try. `403 forbidden` usually means the channel
  may not set custom thumbnails: check that its phone number is verified (`docs/setup.md`, section 5). A Short takes no
  thumbnail here: the API accepts one only after the Short is processed.
- The draft release is deleted only when every item is uploaded (and added to its playlist, when it has one), no
  thumbnail waits for another try and the live check passed.
- The YouTube secrets are the same three as for Shorts; they reach only the upload step, and `gh` runs there
  without them (the Python upload runs without `GH_TOKEN`).
- The `PAUSE` file stops the run before any call. A scheduled run checks out the head of `main`, and the queue asks
  `main` for `PAUSE` again before every batch, so a pause merged during a long run stops it at the next batch.

### Live check

`publish/youtube_live_check.py` runs after every live batch, while the draft release is still there. It is read-only:
one `videos.list` per 50 items and one `playlistItems.list` per 50 playlist entries, 1 unit each, with the scope the
token already has (`youtube.force-ssl`). For every uploaded item it checks:

| Check | Fails when |
| --- | --- |
| `found` | YouTube does not return the video |
| `schedule` | before the publish time: not private, or another `publishAt`; after it (15 minutes of grace): not public |
| `title` | a Short's title has no `#Shorts` at its end, or is a chapter name of the batch's long video or a word such as "Intro"; a long video's title is such a word or has `#Shorts` |
| `description` | a long video lacks a part of the channel template (hook, In this video, Tiếng Việt, Chapters from 0:00, Links or Sources, Credits, Playlist); a Short lacks its `Full video:` or `Tiếng Việt:` line |
| `staged_title`, `staged_description` | the live text is not the staged text and breaks the rule above. A different text that keeps the rule is a `warning`: shown, not failed. The text staged for another item of the batch always fails (swapped items) |
| `playlist` | the video is not in the playlist it was added to |
| `thumbnail` | a long video staged with a thumbnail has no custom one (`contentDetails.hasCustomThumbnail`) and no upload try is left |

- Titles and descriptions may be improved on YouTube while the draft is kept: a changed text that keeps the rules is only
  a warning. When the staged text itself breaks a rule, the corrected text on YouTube passes without one.
- The publish time is the one the upload sent (`publish_at` in `result.json`), so a batch moved with `publish_at` passes.
- What a daily limit left for the next run, and a thumbnail with tries left, is `waiting`: not a failure.
- YouTube may lag right after an insert, so a failed read is repeated after 10, 20 and 40 s. When the check before it already
  failed in the same checks, one read without waits is enough.
- When the answer has no `hasCustomThumbnail` at all although `thumbnails.set` succeeded, the check is `unknown`: shown,
  not failed. A long video staged without a thumbnail has no `thumbnail` check.
- **A failed check turns the run red and keeps the draft release** with its `result.json`. The next run uploads
  nothing (every item has its video id) and only checks again. Correct the video in Studio or through
  `youtube-metadata`; the next check then passes and the draft goes. To end the checks without a correction, delete
  the draft.
- `result.json` goes to the draft twice: right after the upload, so the video ids are safe, and after the check. Each
  upload has three tries, because `gh release upload --clobber` deletes the old asset first. When no copy with the
  video ids is left on the draft, the run is red and the draft is made safe against a second upload: a complete batch's
  draft is deleted, and an unfinished one loses its `manifest.json`, so nothing picks it up.
- **Repair of a draft without `manifest.json`.** Do not stage this batch again: a new draft has no video ids, so every
  video would go up twice. Put two files back with `gh release upload <tag> <file>`, in this order:
  1. `result.json` from the run's artifact (in a queue run's artifact it is `<tag>/result.json`). Add `--clobber`, since
     an older copy may still be on the draft.
  2. The `manifest` object of motion-studio's `<job>.<lang>.staged.json`, saved as a file named exactly `manifest.json`.
     The next run then continues the batch.
- When the quota is used up before the check, it is `not_checked`: the run stays green, the draft stays and the next
  run checks. Exit codes: 0 passed or waiting, 1 failed (or the calls failed), 3 left for the next run.

The job summary shows a table, and the outcome is the `live_check` block of `result.json`, which is also in the run's
artifact. `motion-studio finish-upload` can copy the block as it is:

```json
"live_check": {
  "version": 1, "status": "failed", "checked_at": "2026-12-24T08:20:00+00:00", "attempts": 4,
  "items": {
    "rag.en": {"video_id": "<id>", "status": "failed",
               "checks": {"found": "ok", "schedule": "ok", "playlist": "failed"},
               "problems": ["playlist: the video is not in its playlist"], "warnings": []}}}
```

The check never changes the top-level `complete` of `result.json`. The two fields together say what happened:

| `complete` | `live_check.status` | Meaning |
| --- | --- | --- |
| `true` | `passed` | every item is uploaded and as staged, or changed with a warning (`live_check.items.<key>.warnings`) |
| `true` | `failed` | every item is uploaded, but at least one is not right on YouTube (`live_check.items.<key>.problems`) |
| `true` | `waiting` or `not_checked`, or no `live_check` | every item is uploaded; a thumbnail or the check itself waits |
| `false` | any | the upload is not finished: an item, its captions or its playlist step failed or waits for the next run |

The run is red in the second row as well as after a failed upload, so read these fields, not the run's conclusion.

- `status` of the block: `passed` (every item of the batch), `failed`, `waiting` (nothing failed, but an item or step is
  not done yet) or `not_checked` (`error` says why). Only `passed` means the batch is live and complete.
- `items` holds the uploaded items by manifest key, each `passed`, `failed` or `waiting`; a check is `ok`, `warning`,
  `failed`, `waiting` or `unknown`.

## Titles, descriptions and playlists of videos already up

The author approves new copy for the channel as data: one apply file with an entry per video (new title, new
description, playlists to join or leave) and per playlist (new description). `publish/youtube_metadata.py` applies
it, and the `youtube-metadata` workflow (`.github/workflows/youtube-metadata.yml`, started by hand only) runs it.

- A video: `videos.list` reads the current snippet (50 ids a call). When the title or description differs,
  `videos.update` with `part=snippet` sends the new ones and resends the current `categoryId`, `tags`,
  `defaultLanguage` and `defaultAudioLanguage`. Only the snippet goes out: privacy and a scheduled `publishAt` stay
  as they are.
- A playlist: found by exact title (`playlists.list`, `mine=true`, every page), then `playlists.update` sends the new
  description with the current title. The run never renames or creates a playlist: a missing or doubled title fails
  that step.
- `playlist_remove`: `playlistItems.list`, then `playlistItems.delete`. `playlist_add`: `playlistItems.list`, then
  `playlistItems.insert` unless the video is there, with the same HTTP 409 recovery as the upload.
- Copy that already matches is recorded as `unchanged` with no update call. `result.json` is written after every
  step and kept on the draft release, so a re-run skips what is done. Copy edited after a run is applied again.
- Quota: list calls 1 unit; `videos.update`, `playlists.update`, `playlistItems.insert` and `playlistItems.delete`
  50 units each. The dry run prints an upper bound. `max_units` (default 5,000) caps one run, so the upload queue
  keeps room in the same 10,000-unit day; YouTube's `quotaExceeded` stops a run too. Either way the run ends green
  with a notice and the next run continues. Exit codes of `youtube_metadata`: 0 complete (or a clean dry run),
  1 something failed, 3 stopped at the quota or at `max_units`.
- The checks on the file are the upload's limits: title 1-100 characters, description at most 5,000 bytes, no `<`
  or `>`, 11-character video ids, each video and playlist once. A bad file stops the run before any call.
- `PAUSE` stops the run before any call. The workflow shares the concurrency group `youtube-upload`, so it never runs
  next to an upload. A run waits for the one in progress, but a second waiting run cancels the first waiting one
  (GitHub keeps one pending run per group), so start it when no upload run is waiting.

How to run it (the main session, after the author's approval of the copy):

1. Build the asset from the approved copy (the approved JSON and the playlist markdown stay in the workspace):

   ```bash
   python tools/youtube_apply_asset.py --apply <approved.json> --playlists <playlists.md> --tag ytmeta-2026-12-11 --out apply.json
   ```

2. Stage it on a draft release (`--draft` keeps it visible only with push access):

   ```bash
   gh release create ytmeta-2026-12-11 apply.json --draft --title "YouTube metadata 2026-12-11" --notes "Approved copy" --repo nghiep-pham-ecosys/lab-to-prod
   ```

3. Dry run, then read the job summary (every change, calls and units):

   ```bash
   gh workflow run youtube-metadata.yml -f tag=ytmeta-2026-12-11 --repo nghiep-pham-ecosys/lab-to-prod
   ```

4. Live, day 1 and again on day 2 (after midnight Pacific time; the second run continues from `result.json`):

   ```bash
   gh workflow run youtube-metadata.yml -f tag=ytmeta-2026-12-11 -f live=true --repo nghiep-pham-ecosys/lab-to-prod
   ```

5. When the summary says `Complete: yes`, check a few videos in Studio, keep the artifact `youtube-metadata-<tag>`,
   then delete the draft release (`gh release delete ytmeta-2026-12-11 --yes`).

## Comments

`comments.py` lists the comments on every public video of our YouTube channel and on our Facebook Page posts that we
have not answered yet, and posts the replies the author approved. LinkedIn and X comments are read and answered by hand
in the browser. The daily flow is one approval a day:

1. The main session runs the `comments` workflow (`.github/workflows/comments.yml`, started by hand only) in `list`
   mode. The job summary and the artifact `comments-list` hold only the channel, post URL, comment id and time
   (`--redact`).
2. It reads each comment in private (see "Read the text in private" below), drafts one reply per comment and asks
   the author. Nothing is posted before his yes. A reply never names or quotes the commenter: the reply text
   is public in the run log.
3. It runs the workflow in `reply` mode with the approved replies as a JSON string.

```bash
gh workflow run comments.yml -f mode=list -f days=7
```

```bash
gh workflow run comments.yml -f mode=reply -f replies='[{"channel":"youtube","comment_id":"<id>","text":"<reply>"}]'
```

Locally (`reply` prints the plan and calls nothing without `--live`):

```bash
uv run --with-requirements tools/requirements.txt python -m publish.comments list --days 7
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.comments reply --file replies.json
```

- **Which posts.** YouTube: every video of the channel, old or new, in one scan (`commentThreads.list` with
  `allThreadsRelatedToChannelId`), so the daily videos outside `published.json` are covered. Such a video has the post key
  `video:<video id>`. Comments on unlisted or private videos are left out and only counted, because their links must not
  reach a public log. Facebook: the `facebook` entries of `published.json` (merged with the `publish-state` branch in
  the workflow, read only) that are public and at most `--post-days` old (default 60).
- **Which comments.** Top-level comments from the last `--days` days (default 7), not written by us, without a
  reply from our own channel (YouTube) or Page (Facebook). YouTube answers only top-level comments. Output, one entry
  per comment: `channel`, `post_key`, `post_url`, `comment_id`, `author`, `text`, `at` (UTC).
- **Idempotent.** Before each reply the tool reads the comment's replies again; one from our channel or Page means
  `skipped`. A comment listed twice in one file is posted once.
- **Refused scope.** Facebook replies need `pages_manage_engagement` (with `pages_read_user_content`). A Page token
  made before 27 Nov 2026 lacks it, so every Facebook reply is `refused` until the author renews the token
  (`docs/setup.md`, section 4, steps 3 and 6). YouTube uses `youtube.force-ssl`, already in the token.
- **Quota.** YouTube: 1 unit per `commentThreads.list` (100 comments a page, at most 20 pages, then the run fails),
  `comments.list`, `channels.list` and `videos.list` call, 50 per `comments.insert`. A quiet day costs 2 or 3 units. The run
  prints the units used.
- **Log.** Every reply (channel, comment id, status, reply id, text) goes to the job summary and to the artifact
  `comments-reply`. The `PAUSE` file stops a reply run before any call.
- **Public logs.** This repository is public, so its run logs and artifacts are too. Names and comment text are
  left out of the summary, stdout and artifacts (`--redact`, always on in the workflow); the author reads them on
  the post itself. Never drop `--redact` from the workflow. `list` also redacts by itself when `GITHUB_ACTIONS` is set.
- **Read the text in private.** Two ways, neither through GitHub Actions:
  1. In the browser, signed in as the channel: open `post_url` with `&lc=<comment_id>` added (`?lc=` on a
     `/shorts/` link) to land on the comment, or read the Comments page of YouTube Studio. For Facebook open `post_url`.
     This needs no token. The `lc` parameter is not in the API documentation; if it stops working, use Studio.
  2. On the author's own machine, with the `YT_*` secrets already in the environment of that shell: run `list` without
     `--redact` and with `--out` pointing outside this repository. The output holds names and text, so delete the file
     after the replies are posted, and never commit it or paste it into an issue or pull request.

```bash
uv run --with-requirements tools/requirements.txt python -m publish.comments list --channel youtube --days 7 --out "$HOME/comments-private.json"
```

## Follow-up comments

`followup.py` plans one comment from the author 7 days after a post, and a second one 14 days after it only when the
post earned it. Never more than 2 per post and channel. The channels are LinkedIn, the Facebook Page, YouTube and X.
The daily flow sits in the same approval as replies (ecosys skill daily-start, step "Bình luận"):

1. The main session runs the `followup` workflow (`.github/workflows/followup.yml`, started by hand only) in `due`
   mode, or `followup.py due` locally. It reads `published.json` and `metrics/metrics.csv` and calls no API.
2. On the day a follow-up is due, it drafts the text from facts only: the post, its blog note, a later merged change
   in `content/work.yaml`, or the next part of the series. A follow-up never names or quotes a commenter, and never
   asks for engagement. The author approves the drafts in the daily comment batch. Nothing is posted before his yes.
3. It runs the workflow in `plan` mode (a dry run of the approved list), then in `post` mode with the same JSON.
4. X is posted by hand in Chrome and recorded with `record_manual` under the follow-up key (see below). So is any
   LinkedIn follow-up that LinkedIn refuses.

```bash
gh workflow run followup.yml -f mode=due
```

```bash
gh workflow run followup.yml -f mode=post -f approved='[{"channel":"linkedin","post_key":"2026-11-20","number":1,"text":"<approved text>"}]'
```

Locally (`post` prints the plan and calls nothing without `--live`):

```bash
uv run --with-requirements tools/requirements.txt python -m publish.followup due --date 2026-11-27
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.followup post --file approved.json
```

- **When.** Follow-up 1 is due 7 days after the day the post went public (its `scheduled_for`, else its `at`, in
  local time) and stays due for 2 more days. Follow-up 2 is due on day 14 (and 2 more days) when follow-up 1 is
  recorded and the post has comments from other people (the latest `comments` count minus our own first comment and
  follow-up 1) or reach above the median of that channel's posts (`impressions`, or `views` for YouTube) in the latest
  metrics. X has no metrics, so it only ever gets follow-up 1. A held-back follow-up 2 is noted on stderr.
- **Output of `due`.** One entry per follow-up: `channel`, `post_key`, `post_url`, `number`, `key`, `due_on`,
  `mode` (`api` or `manual`), `metrics` (latest counts) and `comments`. Counts only, no names, no comment text.
- **Approved file.** A JSON list of `{channel, post_key, number, text}`. `post` checks again: the post is in
  `published.json`, the number is 1 or 2, follow-up 1 comes before 2, the day has come, and the key is not recorded.
- **Record.** A posted follow-up goes into `published.json` at once under `<post key>:followup1` or
  `<post key>:followup2` (`id` = the new comment, `post_id`, `url` of the post). A re-run skips it. In the workflow the
  file is pushed to the `publish-state` branch. `comments.py` and `metrics/collect.py` skip these keys.
- **Calls.** LinkedIn: `POST /v2/socialActions/{post URN}/comments`, the same call as the first comment, which works
  live with the self-serve token; a refusal is reported and the comment goes by hand. Facebook:
  `POST /{post-id}/comments`, needs `pages_manage_engagement` (lab-to-prod#61). YouTube: `commentThreads.insert` on
  our own video (50 units, `youtube.force-ssl`).
- **X by hand.** `post` never calls X. The item comes back as `manual` with the two commands:

```bash
uv run --with-requirements tools/requirements.txt python -m publish.record_manual check --key 2026-11-20:followup1 --channel x
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.record_manual record --key 2026-11-20:followup1 --channel x --url https://x.com/<handle>/status/<id> --via chrome
```

- **Public logs.** The job summary and the artifacts `followup-due`, `followup-plan` and `followup-post` hold channels, keys, counts,
  statuses and our own approved text only. The `PAUSE` file stops a `post` run before any call.

## Manual posts

X and Hashnode are posted by hand, and any channel can be. Record every manual post so `published.json`
stays the single answer to "is it live?":

```bash
uv run --with-requirements tools/requirements.txt python -m publish.record_manual check --key 2026-11-16 --channel x
```

```bash
uv run --with-requirements tools/requirements.txt python -m publish.record_manual record --key 2026-11-16 --channel x --url https://x.com/<handle>/status/<id> --via chrome
```

`check` exits 1 when the post is already recorded. `record` refuses a second entry for the same key and channel.
For X and LinkedIn, `record` takes the post time from the id in the URL (an X status id and a LinkedIn activity id
hold their creation time; the LinkedIn copy-link shape `/posts/<slug>-activity-<id>-<suffix>` works too), so `--at`
can be left out; an `--at` more than 10 minutes from that time is refused, and an X or LinkedIn link with no such id
needs `--at`.

Each morning, `python tools/post_status.py --fetch` lists every channel of the last 7 days' posts against the record
on the `publish-state` branch and exits 1 on a gap, with the next step for each one.
With `--dispatch` it also runs `gh workflow run publish.yml -f event=daily` once, from `post_time` + 15 min, when a
`daily` API channel of today's post is missing and no `publish` run is queued, running or already dispatched today
(`docs/operations.md`).
Posts made outside the weekly folders use a stable slug key, for example `notes:en-4-agent-loop`.

## Guarantees

- **Approved only.** Posts with `status: draft` are ignored.
- **Idempotent.** A success is written to `published.json` immediately; a re-run skips it. DEV is
  also checked by canonical URL in case the file was lost.
- **Isolated failures.** One channel failing does not stop the others; the exit code is 1 so
  the workflow goes red and GitHub sends the email.
- **No back-posting.** A date in the past is skipped, not posted late.
- **`PAUSE` file** at the repository root stops everything.
- **No token in logs.** Errors print the platform's message, never a secret or a URL holding one.

## What the API documentation says (checked 12 Nov 2026)

| Platform | Finding that shaped the code |
| --- | --- |
| LinkedIn | The self-serve "Share on LinkedIn" product documents `/v2/ugcPosts` + `/v2/assets?action=registerUpload` with scope `w_member_social`. Tokens last 60 days; refresh tokens are for selected partners only. The comments documentation lists a different scope, so the first comment may be refused: the post is kept and the link is added by hand. A folder with `linkedin.pdf` uses `/rest/documents?action=initializeUpload` + `/rest/posts` instead (same scope, `LinkedIn-Version` header; person-authored document posts not yet verified live). |
| Facebook | Graph API v27.0. `/{page-id}/photos` with `published=false` and `scheduled_publish_time`, between 10 minutes and 30 days ahead. PNG uploads are capped at 1 MB, so images go up as JPEG. Long-lived Page tokens do not expire by date. Comments (checked 27 Nov 2026): `GET /{object-id}/comments` with `filter=stream` returns every level; `POST /{comment-id}/comments` replies and needs `pages_manage_engagement` and the MODERATE task; comment ids are hidden from tokens without MODERATE. |
| YouTube | `publishAt` needs `privacyStatus: private`. `videos.insert` has its own quota of 100 calls a day; `captions.insert` costs 400 units. The 2 Nov 2026 revision says uploads from unverified projects are no longer locked to private. There is no Shorts flag. Playlists (checked 26 Nov 2026): `playlists.list` and `playlistItems.list` cost 1 unit, `playlists.insert` and `playlistItems.insert` 50; list pages hold at most 50 items; the inserts accept the `youtube.force-ssl` scope. Thumbnails (checked 17 Dec 2026): `thumbnails.set` costs 50 units and accepts `youtube.upload` or `youtube.force-ssl`, both in the token; PNG or JPEG up to 50 MiB, but 2 MiB in a single-part multipart upload and for Movies; too many in 24 hours is `429 uploadRateLimitExceeded`. Comments (checked 27 Nov 2026): `commentThreads.list` and `comments.list` cost 1 unit and return at most 100 items a page; a thread carries only some of its replies; `comments.insert` costs 50 units, replies only to top-level comments and needs `youtube.force-ssl`. |
| Telegram | `sendPhoto`, caption up to 1,024 characters, photo up to 10 MB. No method returns channel view counts. |
| DEV | `POST /api/articles` with the `api-key` header; at most 4 tags, sent as a comma-separated string. |
| Hashnode | Free API access was retired on 13 May 2026; every request needs a Pro plan. Not used. |
