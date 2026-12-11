---
date: 2026-12-16
series: ai-engineering
part: 9
title: "A mock that hides an agent loop bug"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-17T19:00:00+07:00
sources: []
image_alt: "A table card, toy example with two tools: a mock that asks for every tool in its first turn ends the agent loop in 2 turns and a buggy loop passes; a mock that asks for one pending tool per turn needs 3 turns and the buggy loop is caught."
status: approved
work: cfe-multistep-mock
card:
  layout: table
  theme: dark
  headline: "Make the mock need two rounds"
  rows:
    - ["All tools in turn one", "2 turns, buggy loop passes"]
    - ["One pending tool per turn", "3 turns, buggy loop caught"]
  lesson: "Test the second round of tool calls. Toy example."
---

## linkedin

Testing an agent loop with a mock that asks for every tool in its first turn. The loop never runs a second round, so a bug there stays hidden.

My course repo claude-for-everyone-vi runs its exercises offline, against a mock of the model API. By default the mock asks for every tool at once, then answers as soon as it sees tool results. Any agent loop finishes in 2 turns.

In November I added a multi_step mode. Each turn, the mock asks for one tool that has no result yet, in the order of the tools list, and answers only when every tool has one. The course test checks both: 2 turns with both tools in one round by default, 3 turns with one tool per round in multi-step mode.

To see why it matters, I wrote a toy loop with a common bug: it handles one round of tool calls, then treats the next reply as the final answer without reading stop_reason.

Default mock: that reply is end_turn. The bug passes.
multi_step=True: that reply is tool_use. The bug shows.

The limit: the mock picks tools in list order. A real model may ask for several at once, in any order. The mock tests my loop, not the model.

The lesson: give your mock a task that needs more than one round. Treat only stop_reason as done; keep a turn cap as a safety stop, not as the finish line.

How do you test the multi-step path of an agent without calling the API?

Part 9 of my AI Engineering notes.

#AIAgents #AIEngineering #Testing #Python

## x

Testing an agent loop with a mock that asks for every tool in turn one. The loop never runs a second round.

Toy run: default mock, 2 turns, a loop that ignores stop_reason passes. One pending tool per turn: 3 turns, same bug caught.

## facebook

An AI agent works in turns: it asks for a tool, gets the result, then decides whether to ask again or answer.

My course tests these agents offline, with a fake model. The fake asked for every tool at once and then answered. So the agent never had to go round a second time, and a mistake in that part could hide.

Now the fake can ask for one tool at a time. In my toy example, a loop that stops too early passes the old test and fails the new one.

The lesson: make your test take the path you want to check.

Part 9 of my AI Engineering notes.

## telegram

Testing an agent loop with a mock that asks for every tool in its first turn: the loop never runs a second round.

The offline mock in my claude-for-everyone-vi course did that, so every loop ended in 2 turns. Its new multi_step mode asks for one tool with no result yet per turn, in tools order, and answers when all have results: 3 turns for two tools. Tests check both modes.

Toy example in the post folder: a loop that handles one round, then takes the next reply as final without reading stop_reason. Default mock: end_turn, the bug passes. multi_step: tool_use, the bug shows.

Limit: a real model may call several tools at once, in any order.

Lesson: make the mock need two rounds, and treat only stop_reason as done.

Part 9 of my AI Engineering notes.

## youtube

Agent Loop Testing: A Mock That Hides a Bug #Shorts
A toy agent loop tested with two mocks: one asks for every tool in its first turn and hides a stop_reason bug, one asks for one tool per turn and catches it.
Part 9 of my AI Engineering notes.
