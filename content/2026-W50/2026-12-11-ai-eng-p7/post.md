---
date: 2026-12-11
series: ai-engineering
part: 7
title: "Check an agent's cost cap before the call"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://platform.claude.com/docs/en/about-claude/pricing
image_alt: "A table card, toy example with made-up token counts and a $0.004 cap: checked after each call, the agent ran 5 calls and spent $0.005224, over the cap; checked before each call with a max_tokens output ceiling of $0.000512, it ran 4 calls and spent $0.003924. The $0.50 per million output token price is for prompts up to 100,000 tokens."
status: approved
work: [cfe-agents-workflows, cfe-course-cost-estimate]
card:
  layout: table
  theme: light
  headline: "The cap fires too late"
  rows:
    - ["Check after", "5 calls, $0.005224, over"]
    - ["Check before", "4 calls, $0.003924, under"]
    - ["Ceiling per call", "1024 x $0.50/MTok"]
  lesson: "Check before the call. Toy example, cap $0.004. Price for prompts up to 100k tokens."
---

## linkedin

Checking an agent's spend after each model call. By the time that check fires, the call that broke the cap is already paid for.

I built this check into the agents module of my Claude course in Vietnamese. Its agent loop has three stop conditions: the model's stop_reason, a turn limit and a cost cap. The cost cap is checked before each call, not after.

The check: does the money spent so far, plus the output ceiling of the next call, pass the cap? Then stop. The ceiling is max_tokens times the output price.

With Claude Haiku 5.5 at $0.50 per million output tokens (prompts up to 100,000 tokens) and max_tokens = 1024, that is $0.000512 per call.

A toy run with made-up token counts and a $0.004 cap:

check after: 5 calls, $0.005224, over the cap
check before: 4 calls, $0.003924, under the cap

It is a lower bound. The check leaves out the input, which grows every turn as the history goes back in. Counting input tokens first would tighten it.

The same arithmetic works before the first real call. Summed by module, running every course script against the real API costs at most about $0.072 with Haiku 5.5 and max_tokens = 1024. The agents module is $0.041 of it.

That is an estimate from list prices, not a measured bill. The module itself runs in mock mode, with no API call.

The lesson: max_tokens turns cost into a number you know before the call. Check the cap there.

How do you cap what one agent run can spend?

Part 7 of my AI Engineering notes.

#AIEngineering #AIAgents #LLM #LLMOps

## x

Checking an agent's spend after each call. The call that broke the cap is already paid.

Check before: spent + max_tokens x output price > cap, then stop.

Toy run, $0.004 cap: after-check 5 calls, $0.005224. Before-check 4 calls, $0.003924.

## facebook

An AI agent calls the model again and again until the job is done. Each call costs a little money.

It is tempting to check the total after each call. When the check finally says "too much", the expensive call has already happened.

In my Claude course, the agent checks before each call instead. The longest possible answer has a known price, so it asks: would one more call go over the limit? In a toy run with a small limit, checking after went over; checking before stopped just under.

The lesson: check the budget before you spend, not after.

Part 7 of my AI Engineering notes.

## telegram

Checking an agent's spend after each model call means the call that broke the cap is already paid.

The agent loop in my Claude course (Vietnamese) stops on stop_reason, a turn limit or a cost cap, and checks the cap before each call: spent + max_tokens x output price > cap means stop. Haiku 5.5, $0.50 per million output tokens (prompts up to 100,000 tokens), max_tokens = 1024: $0.000512 per call.

Toy run with made-up tokens and a $0.004 cap: check after, 5 calls and $0.005224; check before, 4 calls and $0.003924. It is a lower bound: the check leaves the input out.

Same arithmetic for the whole course: at most about $0.072 for every script against the real API, an estimate from list prices, not a bill.

Part 7 of my AI Engineering notes.
