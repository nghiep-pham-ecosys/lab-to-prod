# Operations

## The switches

| Switch | Where | Effect |
| --- | --- | --- |
| `PUBLISH_LIVE` = `true` | repository variable | `publish.yml` really posts. Anything else, or unset: dry run |
| `PUBLISH_LIVE_CHANNELS` = `facebook` | repository variable, comma list | only these channels really post; the others stay a dry run (used while the other channels have no tokens) |
| `AUTOMERGE_ENABLED` = `true` | repository variable | `automerge.yml` may merge the weekly pull request on Sunday 22:00. Unset: it does nothing |
| `PAUSE` file | repository root | every publishing run exits without posting; silent approval stops too |
| label `hold` | on the weekly pull request | silent approval skips it |
| label `weekly` | on the weekly pull request | marks the pull request that silent approval looks at |
| `channels:` | `publish/config.yaml` | per channel: `api`, `manual` or `off` |
| `LINKEDIN_TOKEN_ISSUED` | repository variable, `YYYY-MM-DD` | lets `metrics.yml` warn 7 days before the 60-day token expires |

Repository variables: Settings → Secrets and variables → Actions → Variables.
To pause from a phone: GitHub app → repository → "+" → create a file named `PAUSE` on `main`.

`main` only accepts pull requests, so bot runs never push there. `tools/state_sync.py pull` merges the
`publish-state` branch into the checkout before a run, and `push` saves `published.json` and `metrics.csv`
back to that branch. The full record of what is live: `published.json` on `publish-state`.

## The workflows

| Workflow | Runs | Does |
| --- | --- | --- |
| `validate` | every pull request, pushes to main | tests, validation, Java samples |
| `blog` | merge to main, daily 08:10 (early runs that wait, plus fallbacks at 08:20 and 09:05), pull requests (build only) | builds and deploys the blog |
| `publish` | merge to main, Mon-Sat 08:15 (early runs that wait, plus fallbacks at 08:15 and 09:00), pull requests (dry run only), manual | posts or schedules; keeps `published.json` on the `publish-state` branch |
| `metrics` | daily 22:00, manual | writes `metrics/metrics.csv` to the `publish-state` branch; red when a token needs attention |
| `automerge` | Sunday 22:00, manual; only when enabled | holds failing posts, merges the rest, starts `publish` and `blog` |
| `youtube-upload` | daily 15:07 (08:07 UTC, after YouTube's midnight-Pacific reset) and a backup run at 19:37 (12:37 UTC), manual | uploads the staged motion-studio batches, oldest first; sets the long video's thumbnail when the batch has one (a refused one is in the summary, not a red run); reads every item back from YouTube, and a difference from the staged batch is a red run that keeps the draft (`publish/README.md`, "Live check"); stops green at the daily upload limit, the rest waits for the next day (`publish/README.md`) |
| `youtube-metadata` | manual only | applies approved titles, descriptions and playlist moves from `apply.json` on a draft `ytmeta-<name>` release; dry run unless `live`; at most `max_units` (5,000) units a run, then green, the next run continues (`publish/README.md`) |

All times are Asia/Ho_Chi_Minh. GitHub starts scheduled runs hours late in this repository: every run measured on
12-17 Nov 2026 started 4.5-8.5 h after its cron, and a backup cron 45 min later was just as late (lab-to-prod#32).
So `publish` and `blog` also have early crons at 00:30 and 03:30. Their first job, `wait`, runs
`tools/wait_until.py`: it sleeps until the target time (blog 08:10, publish 08:15), skips when another scheduled run
of the same workflow is already waiting, and skips when the wait would be longer than 5.5 h (a job may run at most
6 h). The fallback crons go at once when they start; `published.json` keeps them from posting twice. A run's
`wait` step summary says what it decided. If a morning post is still missing at 09:30, run the workflow by hand.
`tools/post_status.py --fetch` finds such gaps: it checks every channel of the last 7 days' posts against
`published.json` on the `publish-state` branch and exits 1 on a gap.
`tools/post_status.py --fetch --dispatch` also dispatches `publish` once (`event=daily`) when a `daily` API channel
of today's approved post is still missing at `post_time` + 15 min (08:45; approved rule, 15 Dec 2026). It does not
dispatch earlier, while a `publish` run is queued or in progress, after a dispatch earlier the same day, or under a
`PAUSE` file; manual channels and older gaps are listed, not dispatched. Exit 0 = dispatched and nothing else
missing, 1 = a gap left that it did not dispatch for, 2 = a gh error.

### Applying approved YouTube copy

New titles, descriptions and playlist moves for videos already up go through `youtube-metadata`, never through
Studio by hand, so `result.json` records what changed. Steps, with commands, in `publish/README.md` ("Titles,
descriptions and playlists of videos already up"):

1. `tools/youtube_apply_asset.py` builds `apply.json` from the approved copy.
2. `gh release create ytmeta-<name> apply.json --draft` stages it.
3. Run the workflow without `live` and read the summary: every change and the quota estimate.
4. Run it with `live=true`. A file of about 150 videos needs about 10,000 units, the whole daily quota, and the upload
   queue uses the same quota. So the default `max_units=5000` spreads it over 2 days: run it again the next day,
   after the 08:30 UTC upload run has ended. Both workflows share one concurrency group: a run waits for the one in
   progress, but a second waiting run cancels the first waiting one, so start it when no upload run is waiting.
5. On `Complete: yes`, spot-check in Studio and delete the draft release.

## Metrics

| Channel | How the numbers arrive |
| --- | --- |
| Facebook | API, every `metrics` run. A scheduled photo's id is turned into its post id (`page_story_id`); reactions, comments, shares and views (`post_media_view`) are read on the post |
| YouTube, DEV | API, every `metrics` run |
| LinkedIn, X | by hand: CSV files in `metrics/inbox/`, filled by the main session once a week and on the last working day of the month (`metrics/inbox/README.md`) |

A Facebook post that cannot be read does not stop the run. The run log and summary have one line
per post, for example `facebook 2026-11-16: no numbers, post <id>: HTTP 400 code 100: <message>`,
and a count at the end. The token is never printed. Common codes: `10` or `200` is a missing
permission (renew the Page token with `scripts/tokens/facebook_token.py`; insights need
`read_insights` and `pages_read_engagement`), `100` is an invalid parameter, such as a field the object does not have (the message names it).
A post that Facebook still holds as scheduled is skipped without a line.

Before the monthly report: merge the month's LinkedIn and X files, run `metrics` by hand, then
read its summary for Facebook lines.

## Going live, one channel at a time

1. Add the channel's secrets (`docs/setup.md`).
2. Keep `PUBLISH_LIVE` unset and read a dry run: Actions → publish → Run workflow, with `date` set
   to a day that has an approved post. The plan is printed in the run summary.
3. To test one channel for real, set every other channel to `off` in `publish/config.yaml`,
   merge that, set `PUBLISH_LIVE` to `true`, and run the workflow with `only` set to that channel.
4. Check the post on the platform, then check `published.json`.

## When something goes wrong

- **A channel is red.** The run summary has the platform's error. Fix it and re-run: channels
  that already succeeded are skipped.
- **A post is wrong.** Do not delete it. Add a correction as a comment on the platform and a note
  in the post folder. Whether to set `AUTOMERGE_ENABLED` to `false` for a while is the owner's call each time
  (2026-12-11: automerge kept on).
- **Stop everything now.** Create the `PAUSE` file. A post that Facebook or YouTube has already
  scheduled must also be cancelled on the platform itself (Meta Business Suite, YouTube Studio).
