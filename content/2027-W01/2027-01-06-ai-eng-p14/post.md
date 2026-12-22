---
date: 2027-01-06
series: ai-engineering
part: 14
title: "input_tokens is not your context"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://platform.claude.com/docs/en/build-with-claude/prompt-caching
  - https://github.com/nghiep-pham-ecosys/ecosys/pull/185
image_alt: "A stat card, toy example: input_tokens is 3 on a reply whose prompt was 212,003 tokens, 212,000 of them read from the cache. The lesson line: context = cache read + cache creation + input_tokens."
status: approved
work: [ecosys-context-watch, ecosys-context-watch-400k]
card:
  layout: stat
  theme: light
  headline: "input_tokens is not the context"
  stat:
    value: "3"
    label: "input_tokens; context = 212,003"
    note: "toy example: 212,000 tokens read from the cache"
  lesson: "Context = cache read + cache creation + input_tokens."
---

## linkedin

Reading input_tokens as the size of the prompt is a mistake once prompt caching is on. That field can say 3 while the model re-reads 212,000 tokens.

I wanted a warning when my main Claude Code session grows large, because every call re-reads the whole context. Pull request 185 in my ecosys repo adds it as a hook that runs before each prompt I send.

The usage block of a reply has three input fields. Anthropic's prompt caching docs say input_tokens counts only the tokens after the last cache breakpoint, and give the total as:

cache_read_input_tokens + cache_creation_input_tokens + input_tokens

A toy record shaped like the hook's test fixtures: input_tokens 3, cache creation 0, cache read 212,000. input_tokens alone says 3. The context is 212,003.

So the hook sums all three fields of the last main-thread reply in the transcript, skips subagent records, and warns once per 50k-token step past a threshold. It never blocks a prompt.

(The threshold started at 150k; pull request 191 moved it to 400k.)

What I have not measured: whether the warning makes me compact or restart any sooner.

The lesson: to know how big a prompt was, add all three input fields. For cost, keep them apart, because cache reads and writes are priced differently from plain input.

How do you track context size in your own agent runs: from the usage fields, a tokenizer, or not at all?

Part 14 of my AI Engineering notes.

#AIEngineering #LLM #PromptCaching #ClaudeCode

## x

3 input_tokens on a reply that re-read 212,000 tokens from the prompt cache (toy example).

With caching, input_tokens counts only what comes after the last cache breakpoint. Context = cache read + cache creation + input_tokens. My context warning sums all three.

## facebook

AI models report how much text they read for each answer. I wanted a warning when my coding sessions grow too big, so I wrote one.

The catch: the obvious number misleads. When most of the conversation is reused from a cache, the "input" count shows only the newest bit. In my test example it says 3 while the model reads over 200,000 tokens, the pieces of text it counts in.

So my warning adds three numbers: the new input, what was saved to the cache, and what was read from it.

The lesson: before you trust a number, read what it counts.

Part 14 of my AI Engineering notes.

## telegram

Reading input_tokens as the size of the prompt is a mistake once prompt caching is on: the field counts only the tokens after the last cache breakpoint.

Anthropic's prompt caching docs give the total input as cache_read_input_tokens + cache_creation_input_tokens + input_tokens. A toy record shaped like my test fixtures: input_tokens 3, cache creation 0, cache read 212,000. input_tokens says 3; the context is 212,003.

ecosys pull request 185 adds a Claude Code hook that runs before each prompt: it sums the three fields of the last main-thread reply, skips subagent records and warns once per 50k-token step past a threshold. It never blocks; the threshold is 400k since pull request 191.

Lesson: for context size, add all three input fields. For cost, keep them apart: cache reads and writes are priced differently.

Part 14 of my AI Engineering notes.
