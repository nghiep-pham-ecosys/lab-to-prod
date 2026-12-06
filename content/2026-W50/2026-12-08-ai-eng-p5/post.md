---
date: 2026-12-08
series: ai-engineering
part: 5
title: "A tool schema checks the range, not the unit"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://json-schema.org/draft/2020-12
image_alt: "A table card, toy example of a CSTR tool call: flow 0.004 m3/s is accepted with conversion 0.8333; volume -2 is rejected with the path $.volume; flow typed as 4 litres per second is accepted too, with conversion 0.0050."
status: approved
work: [psl-tool-schemas, psl-tool-runner-evals]
card:
  layout: table
  theme: light
  headline: "Valid input, wrong unit"
  rows:
    - ["Q = 0.004 m3/s", "accepted, X = 0.8333"]
    - ["V = -2 m3", "rejected: $.volume > 0"]
    - ["Q = 4, meant L/s", "accepted, X = 0.0050"]
  lesson: "Put the unit in every description. Toy example."
---

## linkedin

Writing "volume: number" in a tool schema and trusting the validator to catch bad calls. Mine rejects a negative volume. It accepts a flow typed in litres per second.

In November I gave process-sim-lab, my small process simulation library, an agent layer: one JSON Schema per operation, 9 tools in all. A small validator checks each call and names the bad field, for example "$.volume: must be > 0, got -2.0".

A toy CSTR call (k = 0.01 1/s, V = 2 m3, Q = 0.004 m3/s):

right units: X = 0.8333
volume -2: rejected, with the field path
flow written as 4, meaning litres per second: accepted, X = 0.0050

4 is a valid positive number. The schema cannot know it meant 0.004 m3/s. The conversion drops from 0.83 to 0.005, and nothing fails.

So every property description states its SI unit: "volumetric flow Q, m3/s, > 0". That text is all the model ever sees of the unit.

The other half: a runner that validates, runs and returns plain JSON or a typed error, plus 10 fixed evaluation cases, each tied to the hand-checked test it came from and its tolerance. 10/10 pass with no LLM call. If a model later gets a wrong answer, the tool is not the first suspect.

Not tested yet: whether a model actually reads the units.

The lesson: a schema checks type and range. Write the unit into the description, and test the tools without the model first.

How do you tell an agent which units a tool expects?

Part 5 of my AI Engineering notes.

#AIEngineering #LLM #AIAgents #JSONSchema

## x

Writing "volume: number" in a tool schema and trusting the validator. Mine rejects volume -2 with "$.volume: must be > 0".

It accepts a flow of 4 meant as L/s instead of 0.004 m3/s. Conversion drops from 0.83 to 0.005. No error.

The unit has to be in the description.

## facebook

I give an AI model tools it can call, like "size this reactor". Each tool has a form the model fills in, and a checker rejects bad entries.

The checker caught a negative volume at once, and said which field was wrong. It did not catch a flow written in litres per second where the tool expected cubic metres per second. The number was positive, so it passed, and the answer was wrong by more than 100 times.

The first defence is to write the unit next to every field, in words the model reads.

Part 5 of my AI Engineering notes.

## telegram

Writing "volume: number" in a tool schema and trusting the validator.

My agent layer for process-sim-lab has one JSON Schema per operation (9 tools) and a small validator whose errors name the field: "$.volume: must be > 0, got -2.0".

Toy CSTR call, k = 0.01 1/s, V = 2 m3: with Q = 0.004 m3/s, X = 0.8333. With Q typed as 4, meaning litres per second, the call is still valid and X = 0.0050. No error.

So every property description states its SI unit. The runner also returns typed errors instead of exceptions, and 10 fixed evaluation cases, each tied to a hand-checked test, pass 10/10 with no LLM call. Not tested yet: whether a model reads the units.

Lesson: a schema checks type and range; the unit belongs in the description.

Part 5 of my AI Engineering notes.
