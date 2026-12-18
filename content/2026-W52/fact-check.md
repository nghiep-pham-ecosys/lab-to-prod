# Fact-check, 2026-W52

Checked on 18 Dec 2026. "Ran" means the file was executed (Python 3.12) and its output matches the text and its
`.expected` file. "Sourced" means the page was fetched and the quoted words were found there. "Done work" means the
claim was found in the merged change (diff, tests or pull request text). All source repos are public. Merge dates
are in Asia/Ho_Chi_Minh.

## 2026-12-21-sim-p6 (Two right answers, one NaN)

Work: `psl-cstr-skeleton` (process-sim-lab PR #2, merged 2026-11-13: the CSTR model and its formula) and
`psl-runner-overflow` (process-sim-lab PR #39, merge commit 1bc957d, merged 2026-12-03T23:50Z = 2026-12-04;
read with `gh pr view 39` and `gh pr diff 39`). The same work backed ai-eng-p8 (14 Dec, published), which was about
the runner's check; this part is about the model's formula at the float64 edge and says so. The library itself was
run with PYTHONPATH=src at 1bc957d and at its parent (from `git archive`), with V = 1e308, Q = 1e-300 and k = 0 or
k = 0.01.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| The model is the isothermal CSTR in process-sim-lab: tau = V / Q, Da = k * tau, X = Da / (1 + Da) | Done work | `units/cstr.py` at 1bc957d: `tau = volume / volumetric_flow`, `damkohler = rate_constant * tau`, `conversion = damkohler / (1.0 + damkohler)` |
| It is the textbook design equation for a first-order reaction | Sourced | Rawlings and Ekerdt, ch. 4 slides 53 and 59: "cAs = cAf / (1 + kτ)" and "τ = VR/Qf"; X = 1 - cA/cAf = kτ/(1 + kτ). `cstr.py` docstring: "Source: H. S. Fogler, ... ch. 5" |
| PR 39 added a test with k = 0 1/s, V = 1e308 m3, Q = 1e-300 m3/s | Done work | `tests/test_runner.py::test_non_finite_result_is_a_model_error`: `"rate_constant": 0.0, "volume": 1e308, "volumetric_flow": 1e-300`; units from the `cstr.py` docstring (k 1/s, V m3, Q m3/s) |
| On paper tau is 1e608 s | Ran (arithmetic) | 1e308 / 1e-300 = 1e608; `limits.py` prints "V / Q on paper: 1e608 s" |
| The largest float64 is about 1.8e308, so tau becomes inf | Sourced + Ran | Python docs, sys.float_info.max: "DBL_MAX The maximum representable positive finite float"; `limits.py`: `largest float64: 1.7976931348623157e+308`, `tau = inf` |
| k = 0: Da = 0 * inf = NaN, X = NaN | Ran | `limits.py`: `k = 0.0: tau = inf, Da = nan, X = nan`; old library run (parent of 1bc957d): `"conversion": NaN, "space_time": Infinity, "damkohler": NaN` |
| No reaction means X = 0 at any residence time | Common knowledge + formula | X = kτ/(1 + kτ) = 0 for k = 0 and any finite τ |
| k = 0.01 1/s with the same V and Q (my run, not a test): Da = inf, X = inf / inf = NaN | Ran | `limits.py`: `k = 0.01: tau = inf, Da = inf, X = nan`, `inf / inf = nan`; old library run: `"damkohler": Infinity`, `"conversion": NaN` |
| Here the physics says X tends to 1 | Formula | X = Da/(1 + Da) tends to 1 as Da grows; on paper Da = 1e606 |
| The runner checks every number in the result and refuses with model_error: "the inputs are outside the range the model can compute" | Done work + Ran | diff: `_non_finite_path(result)` and `f"the result is not finite at {bad}; the inputs are outside the range the model can compute"`; library run at 1bc957d gives `model_error` for both k = 0 and k = 0.01 |
| The fix does not guess the limit; I did not special-case k = 0 or Da = inf | Done work | the diff changes only `runner.py` and `schemas.py`; `units/cstr.py` is not in the PR's files |
| Part 8 of my AI Engineering notes covered that check | Done work | `content/2026-W51/2026-12-14-ai-eng-p8/post.md`, `work: psl-runner-overflow` |
| Facebook: "their ratio was too big for the computer to store, so it became infinity" | Ran | plain form of tau overflowing float64 |

Cut or softened: no claim that the test covers k = 0.01 (the post says it is "the fast-reaction case the test does
not cover"). "Code the limit" is advice; the post says the author did not code the limits.

Judge round 1 (passed, 4.6 mean, one_clear_idea 3): the post now opens on the new case (k = 0.01, physics 1, float
NaN) and gives the k = 0 case one line, so it reads less like a rerun of ai-eng-p8; "toy example" left the card and
the alt text, because the numbers are the real model's behaviour reproduced by a stand-in script (the script says
so). Judged again.

## 2026-12-23-ai-eng-p11 (CPU only, checked at the device)

Work: `nms-cpu-run-off-gpu` (nghiep-motion-studio PR #118, ad77deb, merged 2026-12-17T15:53Z = 2026-12-17) and
`ecosys-lesson-cpu-device-check` (ecosys PR #137, af5efd2, merged 2026-12-17T16:34Z = 2026-12-17); read with
`gh pr view` and `gh pr diff` for both. No GPU was used for this check: `probe_order.py` is a toy with a fake torch.

| Claim | Outcome | Evidence |
| --- | --- | --- |
| Setting CUDA_VISIBLE_DEVICES="" does not keep the job off the GPU device | Done work | PR #118: "asking torch whether a GPU exists opens `/dev/dxg`, even with `CUDA_VISIBLE_DEVICES` empty"; lesson: "`CUDA_VISIBLE_DEVICES=\"\"` alone does not stop any of these" |
| After a machine crash during a GPU job, I run the voice step on the CPU only | Author context | the author's own reason for the CPU runs; no hardware or private detail is given |
| Under WSL, torch.cuda.is_available() starts CUDA, and that opens /dev/dxg | Done work + source read | PR #118 body (quoted above); torch 2.11.0 `torch/cuda/__init__.py` (the TTS venv), `is_available()`: "This uses the CUDA Runtime API `cudaGetDeviceCount` which in turn initializes the CUDA Driver API via `cuInit`" |
| 1. The pipeline gave the voice step no --device, so the engine picked auto and asked | Done work | PR body: "the voice step ran `narrate` without `--device`, so the clone engine chose auto and called `torch.cuda.is_available()`"; `pipeline.py` diff adds `"--device", self.device` |
| 2. Each voice engine's close() called torch.cuda.is_available(); now is_initialized(), which never probes | Done work | diff of `chatterbox_backend.py`, `kokoro_tts.py`, `vieneu_tts.py`: `is_available()` replaced by `is_initialized()`; PR body: "which never probes" |
| 3. A library under the text-to-phoneme step asks at import time | Done work + source read | PR body: "`import spacy` (thinc, under Kokoro's G2P) calls `torch.cuda.device_count()` at import"; thinc 8.3.14 `thinc/compat.py` (TTS venv): `has_torch_cuda_gpu = torch.cuda.device_count() != 0` and `not torch.cuda.amp.common.amp_definitely_not_available()`, which is `not (torch.cuda.is_available() or ...)` |
| PR 118 sets PYTORCH_NVML_BASED_CUDA_CHECK=1 before the first import of torch | Done work | `cpuonly.py`: `CPU_ENV = {"CUDA_VISIBLE_DEVICES": "", "PYTORCH_NVML_BASED_CUDA_CHECK": "1"}`; `cli.py`: `stay_on_cpu(args.device)  # before any import of torch` |
| In torch 2.11, is_available() then counts the visible devices instead of starting CUDA; with CUDA_VISIBLE_DEVICES="" that count is 0 | Source read | torch 2.11.0 `is_available()`: `if _nvml_based_avail(): return device_count() > 0`; `_device_count_nvml()`: `visible_devices = _parse_visible_devices(); if not visible_devices: return 0` |
| Correction: the PR names device_count(); that call already returns 0 with the variable empty; the call that starts CUDA is is_available(), which thinc also makes at import | Source read | `device_count()` uses `_device_count_nvml()` and calls `_cuda_getDeviceCount()` only when it is negative; the empty variable returns 0 first; thinc line quoted above. Static reading only: torch was not imported and no GPU was used |
| The change has 8 new tests and 3 changed ones | Done work | diff: new `test_cpu_device_reaches_the_voice_and_subtitle_steps` and 7 tests in `tests/test_tts_cpu.py`; changed `test_device_auto_reaches_the_voice_and_subtitles_steps` (renamed), `test_device_choice_and_a_bad_device`, `test_steps_run_in_order_with_the_right_python`. The PR body says "9 new or changed tests"; the diff shows 11 |
| On the machine, one voice engine made a line on the CPU with the device closed | Done work | PR body: "Kokoro makes a line on the CPU with `/dev/dxg` closed and CUDA uninitialised" |
| Found all three by watching the job for an open /dev/dxg in its first seconds; that check stopped two runs | Done work | lesson (ecosys #137): "watch the job's processes for an open `/dev/dxg` in the first seconds"; "Seen: ... (two runs stopped by the device check)" |
| The lesson: check "CPU only" at the device, not at the flag | Done work | lesson title: "Check \"CPU only\" at the device, not at the flag" |

Cut or softened: the toy script says it shows the order of operations, not torch internals. No hardware, path or
crash detail.

Judge round 1 (failed, technical_accuracy 2): item 3 named device_count() as the import-time call that opens the
device, as the PR and `cpuonly.py` do. Reading torch 2.11.0 and thinc 8.3.14 in the TTS venv shows device_count()
returns 0 with CUDA_VISIBLE_DEVICES empty, and the probe is is_available(), which thinc also calls at import. The
post, card, X, Telegram and `probe_order.py` now name is_available() and say what PYTORCH_NVML_BASED_CUDA_CHECK=1
does; the post states the correction to the PR's wording. The unshare bind (a recommendation in the lesson, not shown
as run) and the 709-test count left the LinkedIn text. Judged again.

## 2026-12-25-ai-eng-p12 (Measure the file you ship)

Work: `nms-aac-pns-true-peak` (nghiep-motion-studio PR #107, 11bf0fe, merged 2026-12-15T11:04Z = 2026-12-15; read
with `gh pr view 107` and `gh pr diff 107`). `pns_side.py` was run twice with ffmpeg 6.1.1 (same output both times).

| Claim | Outcome | Evidence |
| --- | --- | --- |
| The gate wants -14 LUFS and at most -1 dBTP true peak on the finished file; loudnorm aims 1 dB lower, at -2 dBTP, because the encode raises peaks | Done work | `docs/spec.md` table: "the gate allows at most -1 dBTP on the finished AAC file; the encode raises peaks, so `loudnorm` aims 1 dB lower"; README: "-14 LUFS and -2 dBTP true peak" |
| The renders use an AI voice | Done work | the pipeline's voice step runs TTS engines (Kokoro, Chatterbox, VieNeu; `src/motion_studio/tts/`) |
| On 15 December a quiet lesson left loudnorm at -2.0 dBTP and measured +0.9 dBTP after the AAC encode | Done work | spec: "a quiet lesson (-26.4 LUFS in, -2.0 dBTP out of loudnorm) measuring +0.9 dBTP after the encode"; PR body: "The 15/12 lesson re-rendered" |
| ffmpeg's built-in AAC encoder has PNS on by default; it replaces some high bands with noise the decoder makes up | Sourced + Done work | ffmpeg codecs doc, aac_pns: "Uses perceptual noise substitution to replace low entropy high frequency bands with imperceptible white noise during the decoding process. By default, it's enabled"; `ffmpeg -h encoder=aac`: "Perceptual noise substitution (default true)" |
| per channel; on a mono narration it put noise between left and right | Done work | spec: "PNS replaces high bands with random noise per channel, so on a mono narration it puts bursts between L and R" |
| side peak -18.7 dB, and -38.8 dB with -aac_pns 0 | Done work | PR body: "side peak -18.7 dB, now -38.8 dB" |
| Toy test: -31.4 dB with PNS, -66.2 dB without | Ran | `pns_side.py`: `PNS on (ffmpeg default): L minus R peak -31.4 dB`, `PNS off (-aac_pns 0): L minus R peak -66.2 dB` (speech-like bed from the PR's render test, 192 kb/s) |
| PNS off was not enough: in a synthetic test the true peak still rose from -2.0 to +0.14 dBTP | Done work | spec table: "the synthetic burst test -2.0 to +0.14 dBTP"; test comment: "the first encode still measures about +0.1 dBTP (loudnorm reports -2.0)" with PNS off and the burst limited |
| Second layer: isolated clicks are limited before loudnorm; with PNS off and the clicks limited, the lesson re-rendered at -14.3 LUFS, -1.5 dBTP, gate 8 of 8 | Done work | spec step 2 ("Clicks are limited first"); spec: "the same lesson re-rendered with PNS off and step 2 measured -1.47 dBTP"; PR body: "-14.3 LUFS, -1.5 dBTP, gate 8/8" |
| One safety-net pass brought the synthetic test to -1.49 dBTP | Done work | spec table: "after one step 6 pass (TP target -3.64) -3.64 to -1.49 dBTP" |
| The render measures the encoded file the way the gate does; above -1.2 dBTP it runs loudnorm again with a lower peak target, at most twice | Done work | spec step 6: "the encoded file is measured as the gate measures it. If its true peak is above -1.2 dBTP ... At most 2 passes"; `MAX_PEAK_PASSES = 2` |
| Re-rendered: -14.3 LUFS, -1.5 dBTP, gate 8 of 8 | Done work | PR body: "The 15/12 lesson re-rendered: -14.3 LUFS, -1.5 dBTP, gate 8/8" |
| Not checked whether PNS on a voice is audible | Done work | nothing in the PR measures audibility |
| True peak is the BS.1770 measure | Sourced | ITU-R BS.1770 (loudness and true-peak level); spec names the BS.1770 gate |

Cut or softened: "two causes" became "three layers". The toy number is labelled as a toy test, separate from the
PR's measured numbers.

Judge round 1 (passed, 4.4 mean, technical_accuracy 3): the post implied the safety net fixed the real lesson. It now
says PNS off plus the click limiter brought the lesson to -1.5 dBTP, and the safety net is for the synthetic burst
(-2.0 to +0.14 dBTP, one pass to -1.49). Judged again.

## Judge round 2 and the edits after it

Round 2 passed all three (sim-p6 4.4, ai-eng-p11 4.2, ai-eng-p12 4.8). Two corrections were made after it, and those
two posts were judged a third time with a new subagent:

- ai-eng-p11: "9 new or changed tests" (copied from the PR body) became "8 new tests and 3 changed ones", the count in
  the diff.
- sim-p6: the quoted error is marked as the end of the message (LinkedIn) or quoted in full (Telegram); Facebook says
  the tool refuses a broken result, not the inputs (the inputs pass the schema); `psl-cstr-skeleton` (the CSTR
  formula) joins `work:` in the post and the calendar.
