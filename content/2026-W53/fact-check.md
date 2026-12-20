# Fact-check, 2026-W53

Checked on 18 Dec 2026. Only the Monday post is planned so far. "Ran" means the file was executed (Python 3.12) and
its output matches its `.expected` file. "Done work" means the claim was found in the merged change (diff, tests or
pull request text). Merge dates are in Asia/Ho_Chi_Minh.

## 2026-12-28-cloud-p7 (84 of 84 files identical)

Work: `l2p-gitleaks-pr-title` (lab-to-prod PR #91, 772a81d, merged 2026-12-16T23:45Z = 2026-12-17),
`l2p-render-short-patches` (PR #92, 134e4ef, 2026-12-16T23:47Z = 2026-12-17) and `l2p-blog-xml-parser-patch`
(PR #94, ce2a0e0, 2026-12-17T02:17Z = 2026-12-17); read with `gh pr view`, `gh pr diff` and `gh pr checks`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| lab-to-prod builds my blog and renders the short videos for these posts | Done work | repo layout: `blog/` (Astro site), `render/short/` (Remotion) |
| On 17 December I merged three changes | Done work | merge times above, all on 2026-12-17 in Asia/Ho_Chi_Minh |
| PR 91: a gitleaks job scans the full history (151 commits, no leaks); ci-result fails unless validate and gitleaks pass; a pr-title check came with it | Done work | `validate.yml` diff: `gitleaks git --redact --no-banner -v .` with `fetch-depth: 0`; `ci-result` `needs: [validate, gitleaks]` and `all(.[]; .result == "success")`; new `pr-title.yml`; PR body: "gitleaks finds no leaks in 151 commits" |
| Then two patches for Dependabot alerts went through that gate, green | Done work | `gh pr checks 92` and `gh pr checks 94`: `ci-result pass`, `gitleaks pass`, `validate pass`, `pr-title pass` |
| PR 94: fast-xml-parser 5.12.0 to 5.12.1 in the blog; built before and after: 42 pages, all 84 output files identical | Done work | PR body: "Moves `fast-xml-parser` from 5.12.0 to 5.12.1"; "the site builds 42 pages before and after the change, and all 84 output files are identical" |
| PR 92 closed six alerts in the video renderer: 1 critical, 3 high, 2 medium | Done work | PR body: "Closes out the six Dependabot alerts in `render/short` (1 critical, 3 high, 2 medium)" |
| Remotion 4.0.543 to 4.0.550, with an override for semver | Done work | PR body: "Remotion moves from 4.0.543 to 4.0.550. It pins an old semver, so an override sets `^7.8.6`"; `package.json` diff: `"overrides": {"semver": "^7.8.6"}` |
| A published Short rendered again: SSIM mean 0.99997 over 1,320 frames, lowest 0.9998 | Done work | PR body: "matches the original over 1,320 frames (SSIM mean 0.99997, lowest 0.9998)" |
| I have not looked at which pixels moved | Done work | the PR reports only SSIM numbers |
| Three css-what alerts stay open; their fix is 8.1.0 and the newest svgo still asks for ^7 | Done work | PR #94 body: "The three `css-what` alerts stay open. Their patch is 8.1.0, and the newest `svgo` (4.1.0) still asks for ^7" (as of 17 Dec) |
| Green checks say the tests pass, the blog builds and no secret leaked | Done work | `gh pr checks 94`: `build pass` (blog workflow), `validate pass`, `gitleaks pass` |
| Both numbers come from my local runs and are in the pull request text (sources: PR #94 and #92) | Done work | PR #94: "Checked locally on node 24"; PR #92: "Checked locally"; both links answer 200 |
| Facebook: "another tool the blog uses does not accept their fix yet" | Done work | PR #94: "the newest `svgo` (4.1.0) still asks for ^7" |
| Facebook: "an automatic check runs on each one, and it was green" | Done work | the `gh pr checks` lines above |
| The compare-the-output idea as code | Ran | `same_output.py` (toy folders): `4 of 4 identical` and `3 of 4 identical; changed ['notes/2/index.html']` |

Cut or softened: the pr-title check's injection-safe design (title only through an environment variable) is left out
to keep one idea; "Dependabot patches" became "patches for Dependabot alerts" (PR #94 was written by hand); the card
says "svgo blocks the fix" instead of "no fix upstream".

Judge round 1 (passed, 4.2 mean): "the tests pass" now also says the blog builds (PR #94's run built the site);
the Facebook line on open alerts names svgo's range as the blocker; the severity split and the semver override left
the LinkedIn text to keep one idea; PRs #94 and #92 are listed in `sources` and the post says the numbers come from
local runs in the pull request text. Judged again after these edits.

## 2026-12-30-ai-eng-p13 (Block what a file can prove)

Checked on 19 Dec 2026. Work: `ecosys-lane-brief-guard` (ecosys PR #157, merged 2026-12-19T06:21Z = 2026-12-19);
read with `gh pr view 157`, `gh pr diff 157` and the three commit messages of the pull request.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| I hand coding tasks to AI agents, one task each, in its own git worktree; the brief has the task, the folder, the test command and "do not push" | Done work | `.claude/hooks/README.md` diff: a lane brief is "`Task: <repo>#<n>`, `Worktree:` and an `Ending:` line that says not to push"; the Block list names the `Test:` line |
| Twice, a brief had a test command that did not fit the repo, such as "just ci" in a repo with no justfile | Done work | `skills/lessons/guards.md` diff, lesson "Copy a lane's test command from the repo README or CI": "Seen: process-sim-lab lane, 2026-11-18; S15 2026-11-25 (brief said `just ci` in a repo with no justfile)" |
| Pull request 157 in my ecosys repo added a Claude Code hook that reads the brief before the agent starts | Done work | PR body: "New PreToolUse hook `lane-brief-guard` on the Agent tool"; README: "checks a lane brief before the lane starts" |
| The first version blocked any test command it could not find in the repo's justfile, package.json, README or CI files | Done work | commit 1 message: "blocked when its Test command is not a just recipe, package.json script or README/CI/justfile command of the target repo" |
| Review pushed back: a repo may run a command in a way the hook does not read | Done work | commit 2 "fix: address review on the lane brief guard": "It now blocks only certain cases ... and warns on a command no README or CI holds"; README Warn bullet: "the repo may run it in a way the hook does not read" |
| After three review passes | Done work | PR body: "Review: three correctness passes (9 points, then npm subfolders, explicit justfile mapping and bare tool names); all fixed" |
| Block list: no Test line, a just recipe the justfile does not define, an npm script missing from package.json, a feat or fix brief without a Checked line | Done work | PR body "Blocks only what files on disk decide:" list; README "Block (certain)" bullet. Simplified: the post leaves out `just` with no justfile and the `--justfile` form |
| Checked line = how I searched the repo first | Done work | README: "a `Checked:` line of 3+ words that names the check (`git log`, grep, `rg`, `ls-files` or an issue/PR search)" |
| Warn: any other command no README or CI holds | Done work | PR body: "Warns otherwise (a command no README or CI holds, ...)" |
| 95 stored prompts, 24 agent briefs, 20 would block: 16 only for the new Checked line, 4 for a missing Test line; none blocked on its test command | Done work | PR body: "Replay of 95 stored briefs: 24 lane briefs, 20 block (16 only for the new Checked line, 4 for a missing Test line), none on a real Test command"; README: "the other 71 are not lane briefs", "3 for a missing Test line and a missing `Checked:` line, and 1 for a missing Test line only" |
| 16 only for a line that did not exist when I wrote them / a line I had just added to the template | Done work | README: "16 only for a missing `Checked:` line (all written before the line existed)"; commit 2: "Both brief templates carry a Checked line" |
| Facebook: "20 of 24 would stop, mostly for a line I had just added" | Done work | same replay numbers (16 of 20) |

Cut or softened: a planned line, "the first version blocked 24 of 26 stored briefs", is not in the pull request, its commits or
its diff, so the post does not say it; the replay numbers are those of the merged rules (the README states the replay in
the third commit), so the post does not claim the replay came before the block-or-warn choice. "95 stored briefs" is
written "95 stored prompts", since 71 of them are not lane briefs by the hook's rule.

## 2027-01-01-cloud-p8 (The symlink that walked past /tmp)

Checked on 19 Dec 2026. Work: `nms-tmp-guard-upload-count` (nghiep-motion-studio PR #126, merged
2026-12-19T05:58Z = 2026-12-19); read with `gh pr view 126`, `gh pr diff 126` and the patch of each commit
(`gh api .../commits/cab16d3`, `9dafe02`). The post uses only the /tmp half of the pull request.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| nghiep-motion-studio renders my lesson videos on a WSL machine | Done work | `guard.py` docstring and spec: WSL restart, `/dev/dxg`; `lesson` and `explainer` commands |
| A WSL restart after an out-of-memory stop wiped /tmp in the middle of a multi-hour render, with its venv and inputs | Done work | `guard.py` diff: "a WSL restart after an out-of-memory stop wiped ``/tmp`` in the middle of a multi-hour render, with its venv and inputs" |
| Long jobs refuse any input, venv or output folder under /tmp (exit 3) | Done work | `docs/spec.md` diff: "a long job refuses (exit 3) any input, venv or output folder under `/tmp`" |
| The first commit resolved each path, then asked if it lay under /tmp | Done work | commit cab16d3 `guard.py`: `resolved = Path(path).expanduser().resolve()` then `root in resolved.parents` |
| A venv's bin/python is a symlink to the system python, so /tmp/venv/bin/python resolves outside /tmp | Done work + Ran | `guard.py` final: "a venv's ``bin/python`` is a link out of the venv"; test comment: "a venv in /tmp: bin/python links to the system python"; `tmp_check.py`: resolved only = False |
| The commit that addressed review checks each path twice, as written and resolved | Done work | commit 9dafe02 "fix: address review on the upload count and tmp guard": `return _inside(raw, roots) or _inside(raw.resolve(), roots)` |
| Resolved catches a link elsewhere that points into /tmp | Done work + Ran | `under_tmp` docstring: "resolved (a link elsewhere that points into /tmp)"; `tmp_check.py` row 2: True, True |
| A test builds both links and expects a refusal for each | Done work | `tests/test_guard.py` `test_links_are_checked_as_written_and_resolved`: two `symlink_to` calls and two `assertRaisesRegex(GuardError, ...)` |
| Toy example: False when resolved only, True when checked as written too | Ran | `python tmp_check.py` output equals `tmp_check.expected` (Python 3.12) |
| Tests set MOTION_STUDIO_ALLOW_TMP_INPUTS=1 because their work folder is temporary; only "1" opts out | Done work | `guard.py`: "Tests, whose work dir is a temporary folder, set ``MOTION_STUDIO_ALLOW_TMP_INPUTS=1``"; test: `{guard.ALLOW_TMP_ENV: "yes"}` still raises, "only \"1\" opts out" |
| Card code lines | Ran | each line is in `tmp_check.py`; `# False` and `# True` are its output for the venv row |

Cut or softened: "review found the symlink" became "the commit that addressed review", because the pull request text
does not say who found it; the post leaves out /var/tmp and $TMPDIR (also added in the fix commit) and the
upload-count half of the pull request, to keep one idea. The toy script makes paths absolute by construction; the
pull request also calls `os.path.abspath` first (said in the script).

## Shorts (added 20 Dec 2026)

The author turned the Tuesday and Thursday Shorts back on on 20 Dec. Each Short restates claims of its post that
are checked above; nothing new is claimed. Durations from `ffprobe`: 49 s and 56 s, 1080x1920. Frames from the
middle of every scene were opened and read.

### 2026-12-28-cloud-p7 Short (29 Dec 19:00)

| Caption or screen text | Outcome | Evidence |
| --- | --- | --- |
| 84 of 84 build files identical, before and after; that is how I checked a dependency patch | Done work | rows for PR #94 above (42 pages, 84 of 84 identical) |
| Two patches for Dependabot alerts went through my CI gate (validate + gitleaks: both must pass), green | Done work | rows for PR #91 (ci-result needs validate and gitleaks) and PRs #92, #94 above |
| Green says the tests pass and gitleaks found no secrets; it does not say readers see the same thing | Opinion | the post's own argument ("Green checks say ... The output diff says readers will see the same thing") |
| Blog: parser patch, 42 pages, all 84 output files identical | Done work | PR #94 row above (fast-xml-parser 5.12.0 to 5.12.1) |
| Toy (labelled on screen): `patch that changed a page:`, `3 of 4 identical`, `notes/2/index.html`; one added space shows up by name | Ran | `same_output.expected`: `patch that changed a page:  3 of 4 identical; changed ['notes/2/index.html'] ...`; the toy adds one space (`"<p>note 2 </p>"`) |
| Video renderer patch: a published Short rendered again, SSIM mean 0.99997 over 1,320 frames; close, not identical | Done work | PR #92 row above |
| Compare the build output before and after, not only the tests | Advice | the post's lesson |

### 2026-12-30-ai-eng-p13 Short (31 Dec 19:00)

| Caption or screen text | Outcome | Evidence |
| --- | --- | --- |
| 20 of my 24 old agent briefs would be blocked by my new guard (screen: "20 of 24 would block") | Done work | replay row above (PR #157 body) |
| Each agent task gets a written brief with a test command (screen: task, folder, test command, do not push) | Done work | the post's description of a brief, rows above |
| Twice, the test command did not fit the repo, like just ci in a repo with no justfile | Done work | "Twice ..." row above (lesson "Seen" line) |
| The first version blocked any command it could not find | Done work | rows above on the first version and the three review passes |
| It now blocks only what a file decides: no Test line, a missing recipe or script, or a feat or fix brief with no Checked line | Done work | block-list row above (simplified as in the post) |
| A command the hook cannot place only warns; the repo may run it in a way the hook does not read | Done work | warn row above |
| 95 stored prompts, 24 agent briefs, 20 would block (16 for the new Checked line, 4 for no Test line), none on its test command | Done work | replay row above |
| Block only what a file can prove, and replay old inputs | Advice | the post's lesson |

Judge round 1 of the Shorts (20 Dec): ai-eng-p13 passed (4.4); cloud-p7 got 3.8 (technical_accuracy 3). Fixed in
the Short and its YouTube text: "Two Dependabot patches" became "two patches for Dependabot alerts" (both pull
requests were opened by the author); "the blog builds" left the Short (only PR #94 built the blog); SSIM keeps
"mean"; the toy screen says "toy example" and the caption says "one added space". ai-eng-p13's title screen now says
"20 of 24 would block" (a replay, not a block). Both re-rendered, frames read again, judged again. Not changed: the
post body's "no secret leaked" (LinkedIn), which the judge also noted; it was approved and judged on 19 Dec.

Cut or softened: the Shorts name no pull request numbers and leave out the svgo alerts (cloud-p7) and the review
details (ai-eng-p13); they are in the posts.
