# Fact-check, 2027-W02

Checked on 26 Dec 2026. Three posts (Monday, Wednesday, Friday), no Saturday article, no Shorts. "Ran" means the file
was executed (Python 3.12) and its output matches its `.expected` file. "Done work" means the claim was found in the
merged change (diff, tests or pull request text). Merge dates are in Asia/Ho_Chi_Minh. Sources were fetched on
26 Dec 2026 and answer HTTP 200.

## 2027-01-11-sim-p8 (Two minimums, no column at either)

Work: `psl-shortcut-column` (process-sim-lab PR #33, dc031bb, merged 2026-11-25T05:04Z = 2026-11-25); read with
`gh pr view 33` and `gh pr diff 33`. No earlier post used it; the earlier simulation parts cover reactors, flash,
Antoine and LMTD, recycle, float limits and drum sizing.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| PR 33 adds a shortcut column with three classic methods | Done work | PR body: "Fenske minimum stages, Underwood minimum reflux and Gilliland actual stages" |
| Minimum 4.38 stages | Done work + Ran | test `test_minimum_stages`: 4.3804; `shortcut.py`: "N_min = 4.3804 stages (total reflux)" |
| Fenske assumes total reflux, where no product leaves | Sourced | Wikipedia "Fenske equation": "operated at total reflux (i.e., which means that no overhead product distillate is being withdrawn from the column)" |
| R_min = 0.666; R is the liquid sent back per unit of distillate | Done work + Ran | `minimum_reflux`: "R_min = (L / D)_min from Underwood"; the test allows 0.1 % around the book's printed 0.6663; `shortcut.py`: 0.6661 |
| At minimum reflux the column needs infinitely many stages | Done work | module: at R close to R_min "infinitely many stages"; test: Y(0) = 1, so N = (N_min + Y) / (1 - Y) diverges |
| The test case is benzene, toluene and cumene from Wankat's Separation Process Engineering | Done work + Sourced (book named, pages not read) | test docstring: "5th ed., Examples 7-1 and 7-2"; the InformIT page confirms the 5th edition by Wankat and its chapter "Approximate Shortcut Methods for Multicomponent Distillation" |
| 15.0, 11.8, 9.5 and 6.5 stages at 1.05, 1.2, 1.5 and 3 times R_min | Ran | `shortcut.py`; the merged `shortcut_column` with the same inputs and `reflux_factor` gives 14.974, 11.836, 9.547 and 6.504. These four are computed for this post; the book does not print them |
| From 1.5 to 1.05 R_min: reflux -30 %, stages 9.5 to 15.0, vapour to condense -15 % | Ran | `shortcut.py`, the 1.05 and 1.50 lines and the last line |
| The vapour to condense scales with R + 1 | Common knowledge | balance around a total condenser: V = L + D = (R + 1) D, with D fixed by the recoveries |
| Left out: costs and stage efficiency; constant relative volatilities | Done work | module docstring: "constant relative volatilities and constant molar overflow", "N count equilibrium stages" |
| Facebook: "endlessly tall", "every real column sits between the two" | Common knowledge | plain words for the two limits above |

Cut or softened: reflux below 1.05 R_min is not shown, because the tests compare the Gilliland fit with a second fit
only for X from 0.01 to 0.9 (X = 0.020 at 1.05 R_min). No typical design multiple is stated; the post asks for it.

## 2027-01-13-ai-eng-p15 (The line my cloned voice read twice)

Work: `nms-line-reads-gate` (nghiep-motion-studio PR #156, 2200712, merged 2026-12-25T02:14Z = 2026-12-25); read with
`gh pr view 156`, `gh pr diff 156` and issue #138. Part 12 covered loudness after the encode, a different check.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| A finished video with 22 s of dead air passed the gate | Done work | PR body: "A finished video with 22 s of dead air passed it." |
| The clone of my own voice sometimes reads a short line twice or leaves a long silence | Done work | PR body, first sentence; `docs/spec.md`: "a clone of the author's own voice" |
| The tool narrates my talk videos with that clone | Done work | README: talks are "narrated" by "the owner's clone"; `docs/spec.md` on lessons: "voices are preset Kokoro voices, never the clone" |
| The gate checked duration, loudness and drift, so it saw neither | Done work | PR body: "The gate checked duration, loudness and drift, so it did not see either." The gate has other checks too (black frames, camera moves); none of them hears a line |
| Good lines up to 2.39x, double readings 1.94 to 3.58x, the silent line 6.14x | Done work | `docs/spec.md` in the diff: "the accepted lines reach 2.39 times; one line at 6.14 times held 22 s of silence", "Double readings ... lie at 1.94-3.58 times, so length alone cannot find them all" |
| Too long: over 2.5x and at least 1.5 s over | Done work | `MAX_LENGTH_RATIO = 2.5`, `MIN_EXCESS_S = 1.5` |
| Read twice: the words heard hold the line two times and the audio is at least 1.3x | Done work | `MIN_TWICE_RATIO = 1.3`, `holds_twice()` |
| No second recogniser run | Done work | PR body: "so there is no second recogniser run" |
| Six finished videos, 1,315 lines and cues, one flag (the real silence), no false alarm | Done work | PR body: "no false alarm; one hit, the real 22 s silence" |
| It flagged no double reading in those videos; the tests for the rule use synthetic lines | Done work | one hit only, the silence; `tests/test_reads.py`: "Synthetic lines only, no model." |
| The gate names the failing line (Facebook) | Done work | PR body: "It names the failing lines, so only those are voiced again" |
| A single limit cannot split overlapping ranges | Ran | `line_reads.py`, toy lines: the 2.5x limit misses the double reading, 1.9x also flags a good slow line, length and words find both faults only |

Cut or softened: how often the voice does this (not measured); the similarity limit of 80 % for a heard copy; the
rewording step after a failure. "Flagged no double reading" rests on the check's own result, not on a listener.

Corrected on 2 Jan 2027, before the post day: LinkedIn and Facebook said "lesson videos", but lessons use preset voices.

## 2027-01-15-cloud-p10 (Atomic writes, 11 lost lines)

Work: `ecosys-day-list-lock` (ecosys PR #198, 8739b57, merged 2026-12-23T01:54Z = 2026-12-23); read with
`gh pr view 198`, `gh pr diff 198` and issue #194.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Toy: 1 of 12, 1 of 12 and 12 of 12 lines kept | Ran | `append_race.py`, six runs with the same output; a barrier forces the worst case in the first two versions |
| Two Claude Code sessions share a task list; a whole-file rewrite can drop the other's line | Done work | issue #194: "one rewrote the whole file with a script and can drop the other's lines"; no actual loss is recorded, so the post says "can" |
| os.replace is one atomic step | Sourced | Python docs, os.replace: "the renaming will be an atomic operation (this is a POSIX requirement)" |
| One command: exclusive flock on a file next to the list, re-read, insert one line, swap in | Done work | `append_line()`: `fcntl.flock(..., LOCK_EX)` on `lock_path(path)`, read inside the lock, `_write_atomic` with `os.replace` |
| One test switches the lock off and expects lines to go missing | Done work | `test_without_the_lock_lines_are_lost`: "Proves the test above can fail" |
| flock is advisory; a program that never asks for the lock can still overwrite | Sourced | flock(2): "apply or remove an advisory lock on an open file" |
| An atomic write protects readers; reading inside the lock protects writers | Ran | the three versions of `append_race.py` |

Cut or softened: the block markers and the clock time of the tool (a second idea); no claim about how often the
race happens in real use.
