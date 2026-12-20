---
date: 2026-12-30
series: ai-engineering
part: 13
title: "Block what a file can prove"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-31T19:00:00+07:00
sources:
  - https://github.com/nghiep-pham-ecosys/ecosys/pull/157
image_alt: "A table card about a hook that checks an AI coding agent's brief before it starts: it blocks a missing Test line or a just recipe or npm script the repo lacks; it only warns on a command none of the repo's files hold; a replay of 95 stored prompts found 24 agent briefs, and 20 would block, 16 of them only for the new Checked line."
status: approved
work: ecosys-lane-brief-guard
card:
  layout: table
  theme: light
  headline: "Block what a file can prove"
  rows:
    - ["Block", "no Test line, missing recipe or script"]
    - ["Warn", "a command no repo file holds"]
    - ["Replay", "95 stored prompts, 24 agent briefs"]
    - ["Would block", "20, of which 16 for the new line"]
  lesson: "Block what a file proves. Warn on the rest."
---

## linkedin

20 of my 24 old agent briefs would be blocked by my new guard. 16 of them only for a line that did not exist when I wrote them.

I hand coding tasks to AI agents, one task each, in its own git worktree. Each gets a written brief: the task, the folder, the test command, and "do not push". Twice, a brief had a test command that did not fit the repo, such as "just ci" in a repo with no justfile.

So pull request 157 in my ecosys repo added a Claude Code hook that reads the brief before the agent starts.

The first version blocked any test command it could not find in the repo's justfile, package.json, README or CI files. In review I changed that: a repo may run a command in a way the hook does not read, so a command the hook cannot place now only warns. After three review passes:

Block, because a file on disk decides: no Test line, a just recipe the justfile does not define, an npm script missing from package.json, or a feat or fix brief without a Checked line (how I searched the repo first).

Warn, because the hook cannot know: any other command the repo's files do not hold.

I replayed 95 stored prompts. 24 were agent briefs. 20 would block: 16 only for the new Checked line, 4 for a missing Test line. None blocked on its test command.

The lesson: let a guard block only what a file can prove, and replay old inputs to see what it catches.

When you put a guard in front of an AI agent, what decides block or warn?

Part 13 of my AI Engineering notes.

#AIEngineering #AIAgents #ClaudeCode #DevTools

## x

20 of my 24 old AI-agent briefs would be blocked by my new guard. 16 only for a line I had just added to the template.

The rule I kept: block what a file on disk can prove (no Test line, a missing just recipe or npm script). Warn on the rest.

## facebook

I give small coding jobs to AI helpers. Each job comes with written instructions, including the command that tests the work. Twice, that command did not fit the project.

So I added a check that reads the instructions before the helper starts. At first it stopped anything it could not find. That was too strict: a project can run a command in ways the check does not see.

Now it stops only what a file can prove wrong, and gives a warning for the rest. I tested it on my old instructions: 20 of 24 would stop, mostly for a line I had just added.

The lesson: block only what you can prove.

Part 13 of my AI Engineering notes.

## telegram

20 of my 24 old AI-agent briefs would be blocked by my new guard, 16 of them only for a line that did not exist when I wrote them.

ecosys pull request 157 adds a Claude Code hook that reads an agent's brief before it starts. The first version blocked any test command it could not find in the repo's justfile, package.json, README or CI. After three review passes it blocks only what a file on disk decides: no Test line, a just recipe or npm script the repo lacks, a feat or fix brief without a Checked line. Any other command the repo's files do not hold only warns.

A replay of 95 stored prompts found 24 agent briefs. 20 would block: 16 only for the new Checked line, 4 for a missing Test line. None blocked on its test command.

Lesson: block what a file can prove, warn on the rest, and replay old inputs to see what the guard catches.

Part 13 of my AI Engineering notes.

## youtube

AI Agent Guardrails: Block Only What a File Can Prove #Shorts
A hook reads an AI coding agent's brief before it starts. It blocks what a file on disk decides, warns on the rest, and a replay of 95 stored prompts shows 20 of 24 old briefs would block.
The rule: let a guard block only what a file can prove, and replay old inputs. Part 13 of my AI Engineering notes.
