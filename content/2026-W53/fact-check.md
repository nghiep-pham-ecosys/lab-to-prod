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
