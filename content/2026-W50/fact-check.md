# Fact-check, 2026-W50

Checked on 6 Dec 2026. "Ran" means the file was executed and its output matches the text and its `.expected` file.
"Sourced" means the page was fetched and the quoted words or numbers were found there. "Done work" means the claim was
found in the merged change (diff, tests or pull request text). All five source repos are public.

## 2026-12-07-sim-p5 (More passes will not fix this recycle loop)

Work: `psl-recycle-flowsheet` (process-sim-lab PR #11, merge commit 69451f6, merged 2026-11-17; read with
`gh pr view 11` and `git show 69451f6`). The pass counts were also measured with the library itself
(`solve_flowsheet(linear_spec(p))` from `tests/test_flowsheet.py`, PYTHONPATH=src): Wegstein 5, 5, 27, 60 and direct
34, 98, 199, 393 for p = 0.5, 0.2, 0.1, 0.05, the same as `recycle_loop.py`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| In November I added a recycle flowsheet; the solver tears the recycle stream, guesses it, runs every unit once, repeats | Done work | PR #11 "feat: week 3 recycle flowsheet from a json spec", merged 2026-11-17; `flowsheet.py` docstring: "the solver guesses it, runs every unit once in sequence (one pass), and compares the guess with the value the pass computes" |
| Test loop: feed, mixer, stirred tank A to B, splitter purging a fraction p | Done work | `tests/test_flowsheet.py::linear_spec(purge_fraction)`: mixer, cstr (k 0.01, V 2, Q 0.02), splitter fractions [p, 1 - p] |
| A to B keeps moles, so each pass multiplies the recycle's moles by 1 - p; the loop gain | Done work + Ran | test comment "the loop gain of the total moles is 0.8" (p = 0.2) and "With p = 1/10 the total moles converge at rate 0.9"; `recycle_loop.py` docstring derivation |
| From a zero first guess to a scaled residual of 1e-10 | Done work | docstring: "A tear stream without an "initial" guess starts at zero flow"; `TearSpec.tol = 1e-10`; residual max_i abs(g_i - x_i) / max(1, abs(x_i)) |
| p = 0.5: 34, p = 0.2: 98, p = 0.1: 199 passes (plain substitution); p = 0.05: 393 (Telegram) | Ran + Done work | `recycle_loop.py` table; test comment "Measured: 5 passes with Wegstein, 98 with direct substitution" |
| The default limit of 100 fails at p = 0.1 | Done work + Ran | `TearSpec.max_iter = 100`; `test_max_iter_guard_raises`: "100 passes of direct substitution are not enough"; script: "limit 100 passes: not converged" |
| At p = 0 nothing to converge to; every pass adds the 10 mol/s feed; no max_iter fixes it | Done work + Ran | `test_loop_without_purge_has_no_steady_state`: "the moles pile up by 10 mol/s every pass and the residual never falls" (both methods); script: 10, 20, 30 mol/s and "wegstein, 2000 passes: not converged" |
| Wegstein fits a secant to each tear variable: 5 passes at p = 0.2, 27 at p = 0.1; its step is bounded | Done work + Ran + Sourced | docstring "Wegstein fits a secant to each tear variable separately", bounds "[-5, 0]"; script table; the bound is the cause of 27: the library with q_min = -20 converges p = 0.1 in 5 passes; Wolfram Library item by a KFUPM chemical engineering author: "the Wegstein method is applied to the tear stream", "Wegstein's method requires less iteration" |
| Limits: one linear, isothermal test loop | Done work | docstring "Assumptions: the unit models of this library (isothermal, no energy balance)" |
| Card, Short, X, Facebook numbers (34/5, 98/5, 199/27, 20 % and 10 % purge, 10 mol/s) | Ran | `recycle_loop.py` output |

Cut or softened: the draft hook "it was the wrong fix both times I tried it" claimed an experience the work does not
show; it now says the tests show two cases. Judge round 1: "two cases where it is the wrong fix" was too strong (at p = 0.1 a higher limit does converge, slowly); the hook now says one case where it is the slow fix and one where it cannot work, and the Short no longer says "often". The p = 0.05 row was cut from LinkedIn (kept in Telegram and the script).

## 2026-12-08-ai-eng-p5 (A tool schema checks the range, not the unit)

Work: `psl-tool-schemas` (process-sim-lab PR #20, 886a0f7, merged 2026-11-18) and `psl-tool-runner-evals` (PR #22,
f3bf178, merged 2026-11-18); read with `gh pr view` and `git show`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| One JSON Schema per operation, 9 tools | Done work | PR #20 text: "one JSON Schema per tool — cstr, pfr, mixer, splitter, flash_drum, heat_exchanger_area, antoine_vapour_pressure, antoine_saturation_temperature, solve_flowsheet" (9 names) |
| The validator names the bad field, "$.volume: must be > 0, got -2.0" | Done work + Ran | PR #20: "errors carry the field path (`$.volume: must be > 0, got -1.0`)"; eval case 22 (PR #37) expects "$.volume must be > 0, got -2.0"; `unit_slip.py` prints the same format |
| Toy CSTR call k = 0.01 1/s, V = 2 m3, Q = 0.004 m3/s gives X = 0.8333 | Ran + Done work | `unit_slip.py`; eval case 01: "X = 5/6", same k, V, Q |
| Flow written as 4 (meant L/s) is accepted, X = 0.0050; drops from 0.83 to 0.005; "more than 100 times" (Facebook) | Ran | `unit_slip.py`: "accepted: X = 0.0050"; 0.8333 / 0.005 = 167 |
| Every property description states its SI unit: "volumetric flow Q, m3/s, > 0" | Done work | `schemas.py` module docstring "Every property states its SI unit in its description"; `_reactor_params`: "volumetric flow Q, m3/s, > 0 (constant density)" (quoted without the parenthesis) |
| A runner that validates, runs and returns plain JSON or a typed error | Done work | PR #22: "`run_tool(name, arguments)` validates and calls the operation and returns `{ok, tool, result}` or a structured error (unknown_tool, invalid_input with paths, model_error, convergence_error)" |
| 10 fixed evaluation cases, each tied to its source test and tolerance; 10/10 with no LLM call | Done work | PR #22: "runs 10 cases in `evals/cases/`; each names its source test and tolerance", "evaluate prints `10/10 cases passed`", "No LLM call" |
| Not tested yet: whether a model reads the units | Done work | no model call anywhere in PR #20 or #22 |
| JSON Schema keywords (exclusiveMinimum) | Sourced | json-schema.org draft 2020-12, the validation vocabulary cited in the `schemas.py` docstring |

Cut or softened: "I know the tool was right" became "the tool is not the first suspect" (10 cases do not prove every input).
"The conversion is off by a factor of 167" became "drops from 0.83 to 0.005". Judge round 1: Facebook "the only defence" became "the first defence" (unit-bearing names or plausibility bounds also help).

## 2026-12-09-ai-eng-p6 (Two kinds of MCP tool errors)

Work: `psl-mcp-server` (process-sim-lab PR #36, 97a11d6, merged 2026-11-25) and `psl-evals-25` (PR #37, 1715754,
merged 2026-11-25); read with `gh pr view` and `git show`.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Last month I put an MCP server around the tool runner; it lists every tool with its JSON schema and hands each call to the runner | Done work | PR #36: "An MCP server exposes every runner tool with its JSON schema"; `mcp_server.py` docstring: "`tools/call` hands the name and arguments to `run_tool`" |
| MCP has two error paths: protocol errors (JSON-RPC, e.g. unknown tool) and tool execution errors (result with isError, for invalid input and business logic); clients should pass the second kind to the model | Sourced | MCP spec 2025-11-25, Tools, Error Handling: "Protocol Errors: Standard JSON-RPC errors for issues like: Unknown tools"; "Tool Execution Errors: Reported in tool results with `isError: true`: ... Input validation errors ... Business logic errors"; "Clients SHOULD provide tool execution errors to language models to enable self-correction"; protocol errors are "less likely to result in successful recovery" |
| Unknown tool: protocol error -32602 with the known tool names attached | Done work + Sourced | `mcp_server.py`: `raise MCPError(INVALID_PARAMS, ..., data={"known_tools": ...})`, `INVALID_PARAMS = -32602`; spec example error code -32602 "Unknown tool" |
| Missing field or negative volume: result with isError and the path of each bad field | Done work | docstring "A bad call (invalid input, a model error, a recycle loop that does not converge) is a tool result with `is_error` set"; eval case 22 checks the issue paths |
| Temperature cross or unconverged loop: result with isError | Done work | same docstring; eval cases 23 (model_error) and 25 (convergence_error) |
| The evaluation set grew from 11 to 25; 5 of the new ones expect a structured error (1 unknown tool, 1 invalid input, 2 model errors, 1 convergence); 25/25 pass | Done work + Ran | PR #36 "evaluate 11/11"; PR #37 "Adds 14 evaluation cases (12-25)", "evaluate 25/25"; `expected_error` read from every case at 1715754: 21 unknown_tool, 22 invalid_input, 23 and 24 model_error, 25 convergence_error; `error_split.py` |
| The 25 cases call the runner directly; only the client tests go through the server | Done work | `evaluate.py` imports `run_tool`; `tests/test_mcp_server.py` client tests use the SDK client and a stdio subprocess |
| Short: "My server maps the runner's four error types like this" | Done work | `call_tool` / `on_call_tool` mapping in `mcp_server.py` |

Cut or softened: "and they build one flowsheet" was cut for length. The Short's "The model reads it and fixes the call"
became "can read it and fix the call": no model recovery was tested. Judge round 1: the hook now says "in a low-level MCP tool handler" (that is the handler type this server uses; high-level SDK servers usually turn a raised exception into an isError result), and Facebook says the 25 cases check the runner's error type.

## 2026-12-10-cloud-p4 (A PDF on LinkedIn is not an image post)

Work: `l2p-linkedin-document` (lab-to-prod PR #48, 42b357e, merged 2026-11-18); read with `gh pr view 48` and
`publish/linkedin.py` on main.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Merged with 3 tests on a fake HTTP client; live it got 0 of 2 first comments through | Done work + Repo record | PR #48 "3 new tests with a fake HTTP client"; `published.json` rows below |
| Image posts use the older v2 ugcPosts flow | Done work | `publish/linkedin.py` docstring: "POST /v2/assets?action=registerUpload -> upload the binary to uploadUrl -> POST /v2/ugcPosts" |
| One week's experiment with multi-page PDF posts | Done work | `content/calendar.yaml` W49 experiment: "LinkedIn multi-page PDF document instead of one image, on two posts" |
| The three calls: initializeUpload with the person URN as owner, PUT the bytes to the upload URL, POST /rest/posts with the document URN in content.media.id | Done work + Sourced | PR #48: "rest/documents initializeUpload (person owner) -> PUT bytes -> rest/posts (person author, content.media = document URN)"; LinkedIn Documents API page, "Initialize Document Upload", "Upload the Document", "Create Document content" (`"content": {"media": {"id": "urn:li:document:..."}}`) |
| Both rest calls need LinkedIn-Version (YYYYMM) and X-Restli-Protocol-Version 2.0.0 | Done work + Sourced | PR #48 "LinkedIn-Version in one constant (202610), X-Restli-Protocol-Version 2.0.0"; Documents API: "All APIs require the request headers `Linkedin-Version: {Version in YYYYMM format}` and `X-Restli-Protocol-Version: 2.0.0`" |
| LinkedIn caps a document at 100 MB and 300 pages; the publisher refuses a PDF over 100 MB before any call | Sourced + Done work | Documents API: "The file size can't exceed 100MB and 300 pages"; PR #48 "PDF over 100 MB fails before any call" |
| The PR listed what stayed open: person-authored document posts, the version value, the first comment on a rest/posts post | Done work | PR #48 "3 new tests with a fake HTTP client"; "## Not verified - Live: person-authored document posts have no official example ... the first comment on a rest/posts post are unverified live" |
| On 30 Nov and 1 Dec both document posts went out; on both the first comment was refused; on the image posts before and after it went through | Repo record | `published.json` on the publish-state branch (765193a): keys 2026-11-30 and 2026-12-01 have linkedin `media: document`, `comment: false`; 2026-11-23 to 2026-11-27 and 2026-12-02 are image posts with `comment: true` |
| The publisher records the refusal and moves on because the post is live | Done work | `publish/linkedin.py`: "a refusal is recorded (comment: false)"; `except ... # the post itself is live; never fail the channel for the comment` |
| I do not know the cause yet | Opinion | no merged fix or diagnosis in the ledger |

Cut or softened: no cause for the refused comments is given; the post says it is unknown. Judge round 1 (3 on accuracy and on one idea): the hook "a document has its own upload and its own post endpoint" and "does not work that way" were cut (/rest/posts also serves image posts; a PDF through the v2 path was never tried), "a common mistake" was cut from Telegram, and the post was rebuilt around one idea: the unverified list in the PR and the live record that answered it.

## 2026-12-11-ai-eng-p7 (Check an agent's cost cap before the call)

Work: `cfe-agents-workflows` (claude-for-everyone-vi commit e3825e3, merged 2026-11-18) and `cfe-course-cost-estimate`
(commit bafc376, merged 2026-11-18); read with `git show` in the local clone. The course text is Vietnamese; it is
paraphrased here.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| The agents module's loop has three stop conditions: stop_reason, a turn limit, a cost cap | Done work | `modules/08-agents-workflows/python/07_vong_lap_agent.py` docstring and `chay_agent` (stops on stop_reason, after the last turn, or on the cost cap) |
| The cap is checked before each call: spent + output ceiling of the next call > cap means stop; the ceiling is max_tokens x output price | Done work | `chay_agent`: `if so.usd + tran_mot_loi_goi > tran_usd` before `client.create`; `phong_thi_nghiem.tran_output_usd`: `max_tokens * gia["output"] / 1_000_000` |
| It is a lower bound: the check leaves the input out, and input grows each turn | Done work | comment in `chay_agent` (input not known yet, so a lower bound); final print of the script (input grows every turn) |
| Haiku 5.5 at $0.50 per million output tokens; max_tokens 1024 gives $0.000512 | Sourced + Ran | Claude pricing page, Haiku 5.5 (prompts up to 100,000 tokens): "$0.10 / MTok" input, "$0.50 / MTok" output; `cost_cap.py` |
| Toy run, $0.004 cap: after-check 5 calls $0.005224 over; before-check 4 calls $0.003924 under | Ran | `cost_cap.py` (made-up token counts, labelled toy) |
| Whole course at most about $0.072 with Haiku 5.5 and max_tokens 1024; agents module $0.041 of it; estimate from list prices, not a bill | Done work + Ran | `scripts/chay_that.py` at bafc376: module sums "= khoảng $0,072 cho cả repo", module 08 "$0,041", "Đây là ước tính, chưa đo bằng API thật" (an estimate, not measured); `cost_cap.py` sums to $0.072 |
| The module runs in mock mode, with no API call | Done work | script docstring: run with `CLAUDE_MOCK=1`; ledger entry "in mock mode" |

Judge round 1: "the input of the next call is unknown until it is sent" was wrong (the request is known before the call and its tokens can be counted); the post now says the check leaves the input out, and "I met this" became "I built this check into". "A common mistake" was cut from Facebook and Telegram.

Cut or softened: "graded by 31 tests" was cut (the file has 18 test functions; the ledger count was not reproduced).
"57 %" was cut from LinkedIn for length; it stays in `cost_cap.py`.
