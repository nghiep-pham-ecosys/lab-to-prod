# Fact-check, 2026-W51

Checked on 11 Dec 2026. "Ran" means the file was executed (Python 3.12) and its output matches the text and its
`.expected` file. "Sourced" means the page was fetched and the quoted words were found there. "Done work" means the
claim was found in the merged change (diff, tests or pull request text). All source repos are public.

## 2026-12-14-ai-eng-p8 (ok: true with NaN inside)

Work: `psl-runner-overflow` (process-sim-lab PR #39, merge commit 1bc957d, merged 2026-12-04 in Asia/Ho_Chi_Minh;
read with `gh pr view 39` and `gh pr diff 39`). The before/after behaviour was also run with the library itself: the
inputs of `test_non_finite_result_is_a_model_error` through `run_tool("cstr", ...)` at the parent of 1bc957d and at
1bc957d (PYTHONPATH=src).

| Claim | Outcome | Evidence |
| --- | --- | --- |
| The runner validates each call, runs it, returns ok: true with the result or a typed error | Done work | `runner.py`: `return {"ok": True, "tool": name, "result": result}` and `_error(tool, kind, ...)` with `"ok": False` (context lines of the #39 diff) |
| Test input k = 0 1/s, V = 1e308 m3, Q = 1e-300 m3/s; each passes the schema | Done work + Ran | `tests/test_runner.py::test_non_finite_result_is_a_model_error`: `"rate_constant": 0.0, "volume": 1e308, "volumetric_flow": 1e-300`; library run before #39: `True {"ok": true, ... "conversion": NaN, "space_time": Infinity, "damkohler": NaN}` (no schema error) |
| tau = V / Q = inf; Da = k * tau = 0 * inf = NaN; conversion NaN | Ran | `nan_result.py`: `result: {'space_time': inf, 'damkohler': nan, 'conversion': nan}`; the library run above gives the same three values |
| No exception; the old runner answered ok: true | Ran | library run at the parent of 1bc957d: `ok` is `True` |
| json.dumps writes NaN and Infinity by default; JSON does not permit them; a strict parser can reject | Sourced + Ran | Python docs, json: "If True (the default), their JavaScript equivalents (NaN, Infinity, -Infinity) are used"; RFC 8259 section 6: "Numeric values that cannot be represented in the grammar below (such as Infinity and NaN) are not permitted."; `nan_result.py`: `{"ok": true, "result": {"space_time": Infinity, ...}}` |
| The runner walks the result and returns model_error with the path of the first NaN or infinity | Done work + Ran | diff: `_non_finite_path(value, path="$")` "Path of the first NaN or infinity inside a result"; `return _error(name, MODEL_ERROR, f"the result is not finite at {bad}; ...")`; library run at 1bc957d: `model_error`, "the result is not finite at $.outlet.flows.A" |
| A 400-digit integer volume used to crash the validator with OverflowError; now invalid_input at $.volume | Done work + Ran | PR text: "an int too large for a float is a schema issue with its path (no more `OverflowError`)"; test `test_huge_integer_is_invalid_input` uses `"9" * 400` and asserts path `$.volume`; library run before: `raised OverflowError int too large to convert to float`, after: `invalid_input`, "$.volume: must be a number that fits in a float (about 1.8e308 at most)" |
| Not tested: how a model reacts to these errors | Done work | no model call in PR #39 (runner and schema tests only) |
| Correction to part 5: when it went out (8 Dec), the runner had 10 tools, not 9 | Ran + Done work | `len(TOOL_SCHEMAS)` = 10 at 1bc957d (merged 4 Dec, before 8 Dec); keys at that commit include `shortcut_column` besides the 9 named in PR #20 |
| Facebook: "a number too big to store became infinity" | Ran | plain-language form of tau = 1e308 / 1e-300 overflowing a 64-bit float to inf |

Judge round 1: Facebook "One test found a gap" became "A review found a gap" (process-sim-lab issue #23: a review of
PRs #20/#22 found the case; the test came with the fix); X now says "first NaN or infinity". The part-5 correction stays
in this post as one line (it is the same runner); a note on the part-5 post itself is left for a separate pull request.
Cut or softened: the Short and card say "toy example" (the script is a stand-in, the numbers are the test's). The post
quotes the toy script's lines, not the library's message, except the path idea, which is in the diff.

## 2026-12-15-cloud-p5 (Deploy permissions for one job only)

Work: `psl-demo-docs` (process-sim-lab PR #38, 30f2b12, merged 2026-11-25; read with `gh pr view 38` and the
`.github/workflows/pages.yml` part of `gh pr diff 38`).

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Last month: a docs site for process-sim-lab, mkdocs, one page per unit, deployed to GitHub Pages by a workflow | Done work | PR #38: "an mkdocs site (strict build, one page per unit) deploys to GitHub Pages through a pinned workflow"; files `docs/units/*.md`, `mkdocs.yml` |
| Two jobs. build: checkout, set up Python, pip install the package with its docs extra, mkdocs build --strict | Done work | `pages.yml`: `jobs: build:` steps `actions/checkout`, `actions/setup-python`, `python3 -m pip install ... -e '.[docs]'`, `python3 -m mkdocs build --strict --site-dir _site` |
| Its token has contents: read, the default set once for the whole workflow | Done work | `pages.yml` top level: `permissions: contents: read`; the build job sets no permissions |
| deploy: needs build, runs only on main and never on a pull request, the only job with pages: write and id-token: write | Done work | `deploy:` `if: github.event_name != 'pull_request' && github.ref == 'refs/heads/main'`, `needs: build`, `permissions: pages: write, id-token: write` |
| GitHub's Pages docs say the deploy job needs those two | Sourced | "Using custom workflows with GitHub Pages": "The job must have a minimum of `pages: write` and `id-token: write` permissions." |
| A pull request only builds, with --strict; nothing deploys | Done work | header comment "A pull request builds only; a push to main also deploys"; `upload-pages-artifact` has `if: github.event_name != 'pull_request'` |
| --strict: any mkdocs warning fails the check | Common knowledge | mkdocs `build --strict` aborts on warnings (mkdocs CLI help); kept as "any mkdocs warning" |
| Every action is pinned to a commit SHA, not a tag that can move | Done work + Sourced | `pages.yml`: all five `uses:` lines pin a 40-character SHA with the tag as a comment; GitHub "Secure use reference": "Pin references to actions to a commit SHA in your workflow files." |
| Read-only by default, raise per job | Sourced | "Secure use reference": "The permissions can then be increased, as required, for individual jobs within the workflow file." |
| Limits: one small public repo; actions not audited | Done work | nothing in PR #38 audits the actions |

Judge round 1: "runs only on a push to main" became "only on main, never on a pull request" (`workflow_dispatch` on main
also deploys); Facebook no longer says a bad package "would not get the right to publish": it would not get a token that
can write, but deploy publishes the artifact build made, so the build is still trusted (now also in the LinkedIn and
Telegram limits).
Cut or softened: the draft hook "a token that can deploy your site" became "every job gets it" (what a token can do
depends on the action and the token; the post states only where the permission is granted).

## 2026-12-16-ai-eng-p9 (A mock that hides an agent loop bug)

Work: `cfe-multistep-mock` (claude-for-everyone-vi commit 81d3b15 on main, merged 2026-11-18; read with
`git show 81d3b15` in the local clone; the repo's earlier pull requests are gone after its history rewrite).

| Claim | Outcome | Evidence |
| --- | --- | --- |
| The course runs its exercises offline against a mock of the model API | Done work | `docs/de-cuong-module-08.md` context line: "Mọi script và test chạy với `CLAUDE_MOCK=1`, không gọi mạng"; `MockAnthropic` in `shared/py/claude_vi/mock.py` |
| By default the mock asks for every tool at once, then answers when it sees tool results; any loop ends in 2 turns | Done work | outline row 1: "Mock gọi **mọi** tool ở lượt đầu, rồi trả lời ngay khi thấy `tool_result`"; `test_multi_step_off_by_default`: `goi == [["tra_aqi", "tra_gio"]] and luot == 2` |
| In November: multi_step mode, one tool with no result yet per turn, in tools order; answers when every tool has one | Done work | docstring: "multi_step=True -> ... mỗi lượt gọi MỘT tool chưa có kết quả trong lịch sử (theo thứ tự trong `tools`), đủ kết quả thì trả lời"; commit date 2026-11-18 |
| The course test checks both: 2 turns with both tools in one round, 3 turns with one per round | Done work | `test_multi_step_calls_one_tool_per_turn`: `goi == [["tra_aqi"], ["tra_gio"]] and luot == 3`; `test_multi_step_off_by_default` as above |
| Toy loop with a common bug: one round, then the next reply taken as final without reading stop_reason | Ran | `mock_turns.py::buggy_agent` |
| Default mock: that reply is end_turn, the bug passes; multi_step: tool_use, the bug shows | Ran | `mock_turns.py` output: "multi_step=False  buggy loop returns a reply with stop_reason=end_turn", "multi_step=True   buggy loop returns a reply with stop_reason=tool_use" |
| Limit: the mock picks tools in list order; a real model may ask for several at once, in any order | Done work + Common knowledge | mock docstring "theo thứ tự trong `tools`"; parallel tool use is the mock's own default (several tool_use blocks in one turn) |
| Telegram and Short: 3 turns for two tools | Ran + Done work | `mock_turns.py`: "loop: 3 turns, tool rounds [['air_quality'], ['local_time']]"; course test as above |

Judge round 1: the lesson "stop on stop_reason, never on a turn count" went too far (a turn cap is a normal safety stop,
and the course's own agent loop has one); it now says to treat only stop_reason as done and keep a turn cap as a safety
stop. The Short's last rule scene says the same.
Cut or softened: the thread lock and the 8-thread test of the same commit are left out (a second idea). The card and the
Short say "toy example".

## 2026-12-17-cloud-p6 (A green test over an empty glob)

Work: `psl-source-convention-test` (process-sim-lab PR #18, f32d295, merged 2026-11-18; read with `gh pr view 18` and
`gh pr diff 18`). The real test was also run at f32d295 (`git archive`, PYTHONPATH=src): green as merged; with
`Source:` changed to `Sorce:` in `units/cstr.py`, `FAILED (failures=1)`; with the glob folder renamed to `unit`, the two
per-module tests pass and `test_modules_found` fails with "AssertionError: 2 not greater than or equal to 7".

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Rule: every model module names its source in its docstring and has its own test file | Done work | `tests/test_conventions.py` docstring: "every model module states a source and has a test file" |
| In November I added a test: globs units/*.py, adds antoine.py and flowsheet.py, checks a "Source:" line and tests/test_<module>.py | Done work | `model_modules()`: `(PACKAGE / "units").glob("*.py")` without `__init__.py`, `+ [PACKAGE / "antoine.py", PACKAGE / "flowsheet.py"]`; the two per-module tests |
| The first test asserts at least 7 modules; there were 8 | Done work + Ran | `test_modules_found`: `assertGreaterEqual(len(model_modules()), 7)`; `git ls-tree f32d295`: 6 unit modules (cstr, flash, heat_exchanger, mixer, pfr, splitter) + antoine + flowsheet = 8 |
| Wrong folder: 0 units, the 2 fixed modules pass, only the count fails: "2 not greater than or equal to 7" | Ran | the run of the real test at f32d295 above; `empty_glob.py` prints the same message |
| Before merging, "Source:" to "Sorce:" in the stirred-tank module gave "cstr.py: no 'Source:' line in the module docstring", FAILED (failures=1); then reverted | Done work | PR #18: "I changed `Source:` to `Sorce:` in `units/cstr.py` and got `AssertionError: cstr.py: no 'Source:' line in the module docstring` (`FAILED (failures=1)`). I then reverted the change." |
| Toy script replays the three cases | Ran | `empty_glob.py` output matches `empty_glob.expected` |
| Limit: 7 is a floor; it catches an empty glob, not one missing module | Ran | 8 (now 10 on main) modules against a floor of 7 |

Cut or softened: the draft said "I renamed the folder" as if done in the PR; the PR shows only the typo, so the
wrong-folder case is written as what the test does ("Point the glob at a folder that does not exist").

## 2026-12-18-ai-eng-p10 (No merged work, no post)

Work: `l2p-work-ledger` (lab-to-prod PR #41, d492a8f, merged 2026-11-17) and `l2p-work-link-checks` (PR #43, e539d35,
merged 2026-11-17); read with `gh pr view` and `git show` in this repo.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| These notes are drafted each week by an agent in this repo, from a content calendar | Done work | `.claude/commands/draft-week.md` on main; PR #43 edits the drafting skills (`fact-check`, `judge`, `write-blog`) |
| When the check landed, none of the 66 planned items from week 48 on had merged work behind it; all moved to a parked list without dates in the same PR | Done work + Ran | PR #41: "every item from W48 on had no merged work behind it, so all of them move to a new `parked:` list (series and topic only)"; `git show d492a8f -- content/calendar.yaml`: 66 removed `- date:` lines, 66 added `parked:` entries |
| Ledger: one entry per piece of merged work, merge date and one sentence; 11 entries at first | Done work | PR #41: "`content/work.yaml`: 11 entries"; `git show d492a8f:content/work.yaml`: 11 `- id:` lines with `merged` and `what` |
| validate.py, which gates every pull request, now fails: no work: ref from week 48; id not in the ledger; work merged after the post date; work: differs from the calendar item | Done work | PR #41 list; diff messages "from 2026-W48 every item needs work: <id> from content/work.yaml", "work ... is not in content/work.yaml", "was merged on ..., after ...", "work is ... but the calendar says ..."; CLAUDE.md: "A red `validate` check blocks the merge" |
| PR #43 also put the rule into the review: fact-check "Done work" outcome: a claim about built, measured or fixed work must show in the diff, a test or the PR text, or it is cut; the judge opens each merged change | Done work | PR #43: "A fifth outcome, **Done work**: a claim about what the author built, measured or fixed must show in the diff, a test or the PR text. If it does not, it is cut."; "The judging subagent reads `content/work.yaml` and opens each merged change" |
| The cost: a week with less merged work gets fewer posts | Done work | CLAUDE.md (PR #41 layout lines and rule): "No merged work, no post: a week posts fewer times rather than fill a day with a topic nobody built" |
| Toy check: three items fail, one passes | Ran | `ledger_check.py` output matches `ledger_check.expected` |

Judge round 1: X said "every post points to a merged pull request, merged before the post date"; the ledger also takes
commit URLs (this week's part 9) and allows work merged on the post date, so it now says "a ledger entry of merged work,
dated on or before the post". "All 66 failed it" (a counterfactual) became "none had merged work behind it", and "moved
the rule into the review" became "also put the rule into the review" (the rule stayed in validate.py).
Cut or softened: the proposal's "W49 posted 3 times, not 5" was cut (not in the merged change). The private entries of
the first ledger are not mentioned.
