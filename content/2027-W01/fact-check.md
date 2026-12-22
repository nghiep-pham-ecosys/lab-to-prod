# Fact-check, 2027-W01

Checked on 22 Dec 2026. Three posts (Monday, Wednesday, Friday), no Saturday article. "Ran" means the file was
executed (Python 3.12, bash 5.2) and its output matches its `.expected` file. "Done work" means the claim was found in
the merged change (diff, tests or pull request text). Merge dates are in Asia/Ho_Chi_Minh. Sources were fetched on
22 Dec 2026 and answer HTTP 200.

## 2027-01-04-sim-p7 (Twice the vapour, 1.41 times the diameter)

Work: `psl-sizing-json` (process-sim-lab PR #35, b8f8cec, merged 2026-11-25T06:38Z = 2026-11-25); read with
`gh pr view 35`, the merged `src/process_sim_lab/units/flash_drum_sizing.py`, `tests/test_flash_drum_sizing.py` and
`examples/reactor_flash_recycle.result.json` at b8f8cec. Earlier simulation parts used other work (parts 2, 4 and 5:
Rachford-Rice, Antoine and LMTD, recycle); no post used `psl-sizing-json` before.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| PR 35 adds sizes to the solved flowsheet JSON | Done work | PR body: "The solved flowsheet JSON now carries a `sizing` block per unit"; the example result has `sizing` on all four units (empty `{}` for mixer and splitter) |
| For the flash drum: a diameter, a height and a volume | Done work | example result `drum.sizing`: `diameter`, `height`, `volume` (plus velocity and density) |
| The drum is sized by the Souders-Brown velocity; faster vapour carries liquid drops out of the top | Sourced | Wikipedia "Souders-Brown equation": "maximum allowable vapor velocity", "minimizes the entrainment of any liquid droplets"; module docstring: "sized so the vapour leaves slowly enough to drop its liquid", citing Souders and Brown 1934 |
| u_max = K sqrt((rho_L - rho_V) / rho_V), A = Q_V / u_max, D = sqrt(4 A / pi) | Sourced + Done work | Wikipedia article, the same three equations; module docstring, the same three lines |
| The hand-checked test: 2.5 mol/s at 330 K and 2 bar, illustrative molar masses, liquid 800 kg/m3, K = 0.07 m/s with a demister pad, H / D = 4 | Done work | `tests/test_flash_drum_sizing.py`: flows 1.25 + 0.75 + 0.5, `temperature=330.0, pressure=200000.0`, "illustrative molar masses", `liquid_density: 800.0`, "K_SB = 0.07 m/s (demister pad)", `height_to_diameter: 4.0` |
| My code cites K = 0.07 m/s from Towler and Sinnott's Chemical Engineering Design, for a drum with a demister pad | Done work + Sourced (book named, value not read) | module docstring: "G. Towler and R. Sinnott, Chemical Engineering Design, ch. 16 (gas-liquid separators: K about 0.07 m/s with a demister pad)"; the Elsevier page in `sources` confirms the book (3rd edition, 2021, Gavin Towler and Ray Sinnott) and its chapter 16 "Separation of Fluids". The book text itself is not open, so the post says "my code cites", not "the book says" |
| u_max = 1.03 m/s, D = 0.206 m | Done work + Ran | test asserts 1.0305933741, 0.2058450630; `sizing.py`: 1.0306, 0.2058 |
| Twice the vapour: same density, same u_max, twice the area, D = 0.291 m | Ran | `sizing.py`: "D = 0.2058 m -> 0.2911 m with twice the vapour, ratio 1.41421" |
| A test checks the sqrt(2) ratio to 12 decimal places | Done work | `test_diameter_grows_with_the_square_root_of_the_vapour_flow`: `assertAlmostEqual(d2 / d1, math.sqrt(2.0), places=12)` |
| At a fixed H / D the volume grows with D cubed: 2.83 times (card: 0.0274 to 0.0775 m3) | Ran + Done work | `sizing.py`: "volume at H / D = 4: 0.02740 m3 -> 0.07750 m3 with twice the vapour, ratio 2.828", "2 ** 1.5 = 2.828"; the module computes `height = height_to_diameter * diameter` and `volume = pi D^2 / 4 * H`, and the test asserts V = 0.0274013045 m3 |
| K is empirical and references differ; K = 0.07 and 0.107 m/s both give 1.41421 | Sourced + Ran | 0.07: module docstring (Towler and Sinnott, demister pad); 0.107: Wikipedia, "k = 0.107 m/s (when the drum includes a de-entraining mesh pad)" (GPSA); `sizing.py` prints ratio 1.41421 for both |
| Left out: liquid hold-up and vessel heads; the vapour sets the diameter | Done work | module docstring: "the vapour load sets the diameter (the liquid hold-up is not checked); the vessel heads are not counted" |
| Facebook: same shape means it also gets taller, so its volume grows almost 3 times | Ran | the 2.828 line above |
| Lesson: find the flow that sets the size, and the exponent | Ran | diameter exponent 1/2 (ratio 1.41421), volume exponent 3/2 (ratio 2.828) |

Cut or softened: the MCP side of the episode is left out (it was part 6 of AI Engineering, `psl-mcp-server`); the
height is left out of the LinkedIn text; K is named as the value the code cites, not as a recommended one.

Judge round 1 (22 Dec): the old title "Twice the vapour, not twice the drum" and the headline "1.41 times the drum"
were true for the diameter and height only, while the volume grows 2.83 times. The title and card now name the diameter,
the volume line is added, "the power it enters with" became "the exponent", and the origin of K = 0.07 m/s is named.
Sources: the Elsevier page of Towler and Sinnott (a primary reference, answers 200) and the Wikipedia article. The PR
link left `sources` to keep two links; it stays the `work:` ref. The Souders-Brown paper (doi 10.1021/ie50289a025,
Crossref: Ind. Eng. Chem. 26(1), 98-103, 1934) answers 403 to scripts, and the GPSA Engineering Data Book pages answer
403 too, so neither can pass `--check-links`.

## 2027-01-06-ai-eng-p14 (input_tokens is not your context)

Work: `ecosys-context-watch` (ecosys PR #185, 7a69e0e, merged 2026-12-21T09:55Z = 2026-12-21) and
`ecosys-context-watch-400k` (PR #191, 7e63a80, 2026-12-22T00:41Z = 2026-12-22); read with `gh pr view`, the merged
`.claude/hooks/context-watch.py` and `.claude/hooks/tests/test_context_watch.py`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| With prompt caching, input_tokens counts only the tokens after the last cache breakpoint | Sourced | prompt caching docs: "The input_tokens field represents only the tokens that come after the last cache breakpoint in your request, not all the input tokens you sent." |
| Total = cache_read_input_tokens + cache_creation_input_tokens + input_tokens | Sourced | same page: "total_input_tokens = cache_read_input_tokens + cache_creation_input_tokens + input_tokens" |
| A warning when the main Claude Code session grows large, because every call re-reads the context | Done work | hook docstring: "Warns when the main thread's context grows large ... before every model call re-reads a huge prompt" |
| PR 185 adds it as a hook that runs before each prompt I send | Done work | PR body: "New UserPromptSubmit hook `context-watch.py`" |
| Toy record: input_tokens 3, cache creation 0, cache read 212,000; context 212,003 | Ran | `context_size.py`: "mostly cached: input_tokens = 3, context = 212,003"; the shape follows the test helper `reply(cache_read, inp=3, write=0)` and `reply(212_000)` |
| The hook sums the three fields of the last main-thread reply, skips subagent records | Done work | `USAGE_KEYS` and `last_context()`; docstring: "Sidechain records (`isSidechain: true`, subagents in the older layout) are skipped" |
| Warns once per 50k-token step past a threshold | Done work | `STEP = 50_000`; PR body: "Once per 50k step per session" |
| The threshold started at 150k; PR 191 moved it to 400k | Done work | PR 185 body: "at 150k+ shows a one-line warning"; PR 191 body: "150k is too low; the warning now starts at 400k"; merge dates 21 and 22 Dec |
| The hook never blocks a prompt | Done work | PR body: "Never blocks, always exits 0" |
| Not measured: whether the warning makes me compact sooner | Done work | neither PR reports a measurement of behaviour |
| Cache reads and writes are priced differently from plain input | Sourced | same page: "Cache write tokens with a 5-minute TTL are 1.25 times the base input tokens price ... Cache read tokens are 0.1 times the base input tokens price" (as of Dec 2026; some models 0.05x) |
| Facebook: "In my test example it says 3 while the model reads over 200,000 tokens" | Ran | same toy record |

Cut or softened: the narrow `lane` subagent type in the same PR (its ~63k baseline is a PR statement with no
after-merge measurement, and it is a second idea); the exact price multipliers (they differ by model). The 3 is
labelled a toy example in the post, X and image.

Judge round 1 (22 Dec): the opener is now a full sentence ("... is a mistake once prompt caching is on"); the
150k-to-400k history is one short line in parentheses; the stat label is "input_tokens; context = 212,003", which the
renderer keeps in one case.

## 2027-01-08-cloud-p9 (The exit status was cat's)

Work: `ecosys-merge-exit-status` (ecosys PR #171, e95374f, merged 2026-12-21T02:24Z = 2026-12-21); read with
`gh pr view 171`, `gh pr diff 171`, issue #159 and the lesson "Gate on the merge verdict, not on the exit status of a
background task" in `skills/lessons/lessons.md`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| My coding agent ships pull requests through a small merge tool in my ecosys repo | Done work | `tools/ship/merge` in the diff; lesson text: the merge ran from a session |
| It ran `merge org/repo 12 > log; cat log` in the background | Done work | test comment: "`merge org/repo 12 > log; cat log` exited 0 from `cat` after a usage error"; lesson: "ran in the background" |
| The tool takes the repo as --repo, so argparse refused the positional one: usage on stderr, exit 2, empty log | Done work | lesson: "argparse refused the positional repo"; How: "call `tools/ship/merge --repo <org/repo> <n>`"; issue #159: "an argparse usage error (exit 2, message on stderr, empty log)" |
| cat exited 0 and the task reported success | Done work | lesson: "the task exited 0 from `cat`, so it looked successful" |
| In a ';' list the return status is that of the last command; a pipe the same unless pipefail | Sourced | Bash manual, Lists: "The return status is the exit status of the last command executed."; Pipelines: "unless the pipefail option is enabled" |
| A hook on the agent's shell tool blocks a merge call with stdout to a file when the line ends on something else, such as cat log | Done work | PR body: "shell-guard blocks a merge-tool call whose stdout goes to a file when the line does not keep the merge status"; test `test_status_ends_on_cat_blocks` |
| Allowed: end on grep -q 'VERDICT: MERGED' log, on the merge itself, or keep $? right after the merge | Done work | PR body: "a MERGED grep on that file ..., the merge itself at the end of the && chain, or an echo or NAME=$? of $? right after it" |
| A usage error now also prints VERDICT: ERROR on stdout | Done work | PR body: "tools/ship/merge prints a VERDICT: ERROR line on stdout for an argparse usage error (exit 2 kept)"; `VerdictArgumentParser` |
| Toy: `fail > log; cat log` exits 0; `fail > log && cat log` exits 2 (&& stops at the failure); with rc=$? kept and exit $rc it exits 2; `fail \| cat` 0, with pipefail 2 | Ran + Sourced | `exit_status.py` output, lines 1, 2, 3, 5 and 6; Bash manual, Lists: "command2 is executed if, and only if, command1 returns an exit status of zero" |
| Lesson (all channels and card): a ; list or a pipe reports its last command's status | Sourced | Bash manual, Lists and Pipelines (quoted above) |
| Facebook: "one setting was given the wrong way" | Done work | the positional repo instead of `--repo` |

Cut or softened: the count of allowed and blocked forms in the PR text is left out (the test lists changed during
review); "the merge itself" is simplified from "the merge itself at the end of the && chain".

Judge round 1 (22 Dec): the lesson "A line exits with its last command's status" was too broad, because an && list
reports the last command that ran (`fail > log && cat log` exits 2). The card, LinkedIn, Facebook and Telegram now limit
it to ; lists and pipes; the card and the toy script show the && case.
