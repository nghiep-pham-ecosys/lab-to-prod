---
date: 2026-12-14
series: ai-engineering
part: 8
title: "ok: true with NaN inside"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-15T19:00:00+07:00
sources:
  - https://www.rfc-editor.org/rfc/rfc8259
  - https://docs.python.org/3/library/json.html
image_alt: "A table card, toy example of a stirred-tank tool call: k = 0, V = 1e308 and Q = 1e-300 each pass the schema; tau = V / Q overflows to infinity; Da = k times tau is 0 times infinity, NaN; the old runner still answered ok: true."
status: approved
work: psl-runner-overflow
card:
  layout: table
  theme: yellow
  headline: "No exception, still wrong"
  rows:
    - ["k = 0, V = 1e308, Q = 1e-300", "each passes the schema"]
    - ["tau = V / Q", "inf"]
    - ["Da = k * tau", "0 * inf = NaN"]
    - ["Old runner", "ok: true"]
  lesson: "Check every number is finite. Toy example."
---

## linkedin

Returning ok: true because the tool raised no exception. My tool runner did that with NaN inside the result.

The runner sits between a model and process-sim-lab, my process simulation library. It validates each call, runs it, and returns ok: true with the result, or a typed error.

The input that broke it, now a test: a stirred tank with k = 0 1/s, V = 1e308 m3, Q = 1e-300 m3/s. Each value passes the schema. Then:

tau = V / Q = inf (overflow)
Da = k * tau = 0 * inf = NaN
conversion = NaN

No exception anywhere. Python's json.dumps writes NaN and Infinity by default, and JSON does not permit them, so a strict parser can reject the whole reply.

The fix in pull request 39 has two parts. The runner walks the result and returns a model_error with the path of the first NaN or infinity. And an integer too long for a float, such as a 400-digit volume, no longer crashes the validator with OverflowError. It is invalid_input at $.volume.

What I have not tested: how a model reacts to these errors.

A correction to part 5: when it went out, the runner had 10 tools, not 9.

The lesson: before you return ok: true, check that every number in the result is finite.

How do your tools report a computation that finished but produced nonsense?

Part 8 of my AI Engineering notes.

#AIEngineering #AIAgents #Python #LLM

## x

Returning ok: true because the tool raised no exception.

k = 0, V = 1e308, Q = 1e-300 pass my schema. tau = V / Q = inf, k * tau = NaN.

My runner said ok: true. Now it checks every number in the result and returns model_error with the path of the first NaN or infinity.

## facebook

My simulation tools answer an AI model with "ok" and a result, or with an error.

A review found a gap. Three valid-looking inputs made the maths overflow: a number too big to store became infinity, and zero times infinity became "not a number". Nothing crashed, so the tool still said "ok".

Now it checks every number in the result before it says "ok". If one is not a real number, it returns an error that names the field.

The lesson: no crash does not mean a correct answer.

Correction to part 5: my runner had 10 tools when that post went out, not 9.

Part 8 of my AI Engineering notes.

## telegram

Returning ok: true because the tool raised no exception.

My process-sim-lab tool runner got a stirred-tank call with k = 0, V = 1e308 m3, Q = 1e-300 m3/s. Each passes the schema. tau = V / Q overflows to inf, Da = k * tau = 0 * inf = NaN, conversion = NaN. No exception, so the old runner answered ok: true. json.dumps writes NaN and Infinity by default; RFC 8259 does not permit them.

Pull request 39: the runner walks the result and returns model_error with the path of the first non-finite number, and a 400-digit integer is invalid_input at $.volume instead of an OverflowError.

Correction to part 5: the runner had 10 tools when that post went out, not 9.

Lesson: check that every number is finite before you return ok: true.

Part 8 of my AI Engineering notes.

## youtube

Tool Calls: ok true With NaN Inside #Shorts
A toy stirred-tank tool call where three valid inputs overflow to infinity and NaN, and the tool still answers ok: true.
The fix: check every number in the result and return an error with its path. Part 8 of my AI Engineering notes.
