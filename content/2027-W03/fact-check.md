# Fact-check, 2027-W03

Checked on 2 Jan 2027. Three posts (Monday, Wednesday, Friday), no Saturday article, no Shorts. "Ran" means the file
was executed (Python 3.12) and its output matches its `.expected` file, or the merged code was run in a copy. "Done
work" means the claim was found in the merged change (diff, tests or pull request text). Merge dates are in
Asia/Ho_Chi_Minh. Sources were fetched on 2 Jan 2027 and answer HTTP 200.

## 2027-01-18-physical-ai-p2 (A turn factor tuned on one drive)

Work: `pai-odometry-error` (physic-ai-for-everyone PR #25, ca22e4d, merged 2026-12-29T03:34Z = 2026-12-29); read with
`gh pr view 25` and `git show`. No earlier post used it; part 1 covers coordinate frames.

**Not measured again:** the Gazebo numbers come from the merged design note
(`site/src/content/docs/project/pai-bot-design.md`, "What the odometry showed", measured on 2026-12-29). The simulation
was not run for this post.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| 0.01 m is a computed error, on the same recorded drive that chose 0.93; the controller had not run with 0.93 yet | Done work | phase-2 plan in the PR: "We had computed that from recorded wheel angles, on the same drive on which we chose 0.93"; the line it replaced: "The controller itself has not run with 0.93 yet"; design note: "It fitted one recorded drive to 0.01 m" (the old plan table: 0.006 to 0.008 m) |
| Really driven with 0.93, on other drives: 0.12 to 0.15 m off | Done work | design note: "With 0.93 really in the controller, other drives around the box and the cylinder ended 0.12 to 0.15 m and 4.4 to 8.2° off" |
| forward = (left + right) / 2, turn = (right - left) / wheel separation | Done work + Sourced | `odometry.py`, `advance()`; ros2_control "Wheeled Mobile Robot Kinematics", differential drive forward kinematics, the same two formulas with speeds |
| Facebook: "from how far its two wheels have rolled" | Done work | `advance()` takes the way of each wheel |
| The robot turned further than its wheels reported | Done work | design note: "The robot turns further than its odometry says" |
| The controller has a correction factor for the wheel separation | Done work + Sourced | `controllers.yaml`: `wheel_separation_multiplier: 0.92`; diff_drive_controller documentation: "Correction factor when the actual wheel separation differs from the nominal value" |
| Ten drives around two obstacles, best factor 0.909 to 0.930 | Done work | design note: "For ten such drives, the factor with the smallest heading error lay between 0.909 and 0.930" ("such": around the box and the cylinder) |
| 0.89 to 0.90 of the true angle in steady turns, up to all of it while the turn rate changed at low speed | Done work | design note, the same paragraph |
| 0.92 is a compromise | Done work | design note, `separation_factor`: "A compromise: the best factor depends on the drive" |
| Three routes with no part in the choice: 0.02 to 0.07 m, against 0.58 to 0.94 m without a factor | Done work | design note table: 0.022, 0.029, 0.064, 0.065, 0.058, 0.060 m; without the factor 0.944, 0.584, 0.678 m |
| One or two runs per route | Done work | table header: "two runs" with the factor, "one run" without |
| The cause is not confirmed | Done work | design note: "We do not know the cause for certain" |
| A factor tuned on one drive is exact there and wrong on the next | Ran | `factor.py`, toy example: 0.00 m on drive A, 0.27 m on drive B. The same two drives through the merged `advance()` give the same numbers |

Found in the review of 2 Jan and corrected: the first draft said the robot was 0.01 m off "on the drive I used to tune
it", as if it had driven with 0.93. That number was computed afterwards, so every channel, the card and the alt text now
say "on paper" or "recalculated". The draft also said that the error limits were set before driving. That holds for the
runs with 0.92, but the earlier limits (0.05 m and 1°) had been widened to 0.15 m and 6° after the result with 0.93, and
they belong to the lesson's rectangle test; the claim is cut.

Cut or softened: the two factors were driven on different routes, so the post says it is no head-to-head test. The
result of the rectangle alone (1.02 m without the factor) and the factor from turns on the spot (0.898) are left out.
The toy numbers are not in the post; its shares are made up.

## 2027-01-20-ai-eng-p16 (A new setting, and no cached line lost)

Work: `nms-voice-seed-cache-key` (nghiep-motion-studio PR #165, c15b827, merged 2026-12-27T05:18Z = 2026-12-27) and
`nms-voice-seed-in-talks` (PR #171, 560d894, merged 2026-12-27T07:27Z = 2026-12-27); read with `gh pr view`, `git show`
and issues #131 and #163. Part 15 covered finding a bad line; this part is about the cache key.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| 9,912 line names, none changed; checked on the first commit of the pull request | Done work, not run again | PR body: "A second agent compared 9,912 line names between main and the first commit: identical." The PR has two commits; for the merged code the pinned test below was run |
| The file name holds a hash of text, engine, voice, language and settings, with one seed, 1234 | Done work | `_line_key()` hashes `[engine, tag, voice, lang, text]`; `cache_tag()` holds `seed=`; `docs/voices.md`: "the engine's seed (1234)" |
| Deleting the file gives the same take; changing the seed makes every line again | Done work | issue #131: "deleting its file gives the same take, and changing the seed remakes every line" |
| A new field in the hash, even null, changes every old name: 3 of 3 | Ran | `cache_key.py`, toy example |
| Seed in its old place: 0 of 3, and 1 of 3 when one scene uses it (3 scenes of one line) | Ran | `cache_key.py`; the same in the PR's test `test_voice_seed_retakes_one_line_and_a_rebuild_keeps_the_take`, also 3 scenes of one line: 1 made, 2 reused |
| The seed is per scene and takes the place of 1234; the other scenes keep their files | Done work | `_seeded()` and `narrate()`; `docs/voices.md`: "Every sentence and language of the scene is retaken" |
| The tool narrates my talk videos with a clone of my voice | Done work | README: explainers can be "narrated by the owner's clone", from a talk file; `docs/spec.md` on lessons: "voices are preset Kokoro voices, never the clone" |
| The daily talk files could not carry the seed until pull request 171 | Done work | PR #165: "Lesson and explainer jobs generate their scenes file and do not carry it yet"; PR #171 adds the `[seed N]` mark; issue #163: "Every daily video is one of these two kinds" |
| One test holds three file names made by the old code | Done work + Ran | `PINNED` and `test_line_names_without_voice_seed_never_change`: "Made by the code before voice_seed (8cb7560)" |
| With a null in the hash, 1 of 147 tests fails, the pinned one | Ran | copy of c15b827, `_line_key` changed to hash `[engine, tag, voice, lang, text, None]`; `tests.test_tts`, `test_voice_mix`, `test_pipeline` and `test_repairs`: 147 tests, 1 skipped. Unchanged copy: all pass. Changed copy: that one failure. The rest of the suite was not run |
| No real voice model ran in the pull request | Done work | PR body: "No real voice model was run in the tests, so a real retake has not been heard" |

Found in the review of 2 Jan and corrected: the first draft called the seed "per-line" on X and promised a retake of one
line alone on Telegram and Facebook; it said that the clone reads my lesson videos (lessons use preset voices); and it did
not say that the 9,912-name check ran on the first commit, or that talk files needed a second pull request.

Cut or softened: lesson files read the seed mark of PR #171 but refuse it today, because lessons use preset voices; the
post speaks of talk files only. No claim that the
same seed gives the same sound on another device.

## 2027-01-22-cloud-p11 (The redirect that hid a merge)

Work: `ecosys-guard-redirects` (ecosys PR #227, 8b67be6, merged 2026-12-26T06:32Z = 2026-12-26); read with
`gh pr view 227`, `git show` and issue #224. Part 9 covered the exit status of a redirected merge, a different guard.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| `gh >/dev/null pr merge 1` got past the guard; so did `gh pr 2>&1 merge 1` (card); `gh pr merge 1` was blocked | Done work + Ran | issue #224 for the first; all three given to `ship-guard.py` as hook input: the version before the PR allows the first two and blocks the plain form, the PR's version blocks all three |
| A redirect may come before, inside or after a simple command | Sourced | bash(1): "may precede or appear anywhere within a simple command or may follow a command" |
| The shell takes it out and runs the rest | Sourced | POSIX, Shell Command Language: "removes redirection operators and their operands from the parameter list" |
| The shared reader moves redirects to the end; moved, not dropped | Done work | `_redirects_last()`; PR body: "They are moved, not dropped, so write-target checks still see the files" |
| 9,000 random lines in real shells with stub programs: old hooks missed about 2,760 merges, new ones 5, 4 fixed since | Done work, not run again | PR body: "the old hooks missed about 2,760 merge runs, the new ones 5. Four of those 5 are the `echo` case, fixed since"; the run was on the first commit of the PR |
| The pull request describes this run; its script is not in the repo | Done work | no file of the PR or of `main` holds it. The repo has a smaller seeded test of the same kind, `test_walker_fuzz.py`, with a fake git, commits and 250 lines by default |
| 42,219 past commands through 7 guards, nothing new blocked | Done work, not run again | PR body: "A replay of 42,219 past commands through 7 guards blocks nothing new"; it did not cover `public-safe-guard` |
| A few rare shell forms are still misread | Done work | PR body and hooks README, known gaps |
| The method: bash says which lines merge, a first-words guard misses some | Ran | `redirects.py`, toy example with a stub `gh`: first words miss 12 of 20, redirects skipped miss 0 of 20, no false alarm |

Also run: the PR's `test_redirects.py` passes on the merged hooks (22 tests) and fails on the hooks before it.

Changed after the review of 2 Jan: the post and this file no longer describe the forms that are still misread, and the
post says that the script of the 9,000-line run is not in the repo.

Cut or softened: a redirect in front of `gh` is not shown as a bypass, because the old hook blocked it (a second check
caught it); only a redirect between `gh`, `pr` and `merge` got past. The toy guard has no second check, so it misses the
leading form too. The remaining fifth miss is not explained in the pull request, so the post only says 4 are fixed. The
post adds that a text guard stops slips and not a person who wants around it; that is the author's view. The toy
numbers are not in the post.
