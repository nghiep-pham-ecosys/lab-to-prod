---
date: 2027-01-22
series: cloud-devops
part: 11
title: "The redirect that hid a merge"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://man7.org/linux/man-pages/man1/bash.1.html
  - https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html
  - https://github.com/nghiep-pham-ecosys/ecosys/pull/227
image_alt: "A code card with three shell lines that all run the same merge: gh pr merge 1, which the old guard blocked; gh >/dev/null pr merge 1, highlighted, which got past it; and gh pr 2>&1 merge 1, which got past it too. Lesson: let the real shell check your parser."
status: approved
work: ecosys-guard-redirects
card:
  layout: code
  theme: yellow
  headline: "Three lines, one merge, one block"
  code:
    - "gh pr merge 1              # blocked"
    - "> gh >/dev/null pr merge 1   # got past"
    - "gh pr 2>&1 merge 1         # got past"
  lesson: "Let the real shell check your parser."
---

## linkedin

Reading the first words of a shell command is not enough. This line got past the guard that stops my coding agents from merging:

gh >/dev/null pr merge 1

The guard is a hook in my ecosys repo. It reads each command before it runs and blocks a raw merge. It looked for gh, then pr, then merge. Here the second word is a redirect.

To bash, nothing is odd. Its manual says a redirect may come before, inside or after a simple command. The shell takes it out and runs the merge.

Pull request 227 fixes this in one place. The shared reader moves every redirect to the end of its command before any guard reads it. Moved, not dropped, because other guards check which files a command writes to.

Is the new reader right? Ask the real shell. In review, 9,000 random lines ran in real shells with stub programs, so nothing was merged. The old hooks missed about 2,760 merges, the new ones 5, and 4 of those are fixed since.

The pull request describes this run; its script is not in the repo. A replay of 42,219 past commands through 7 guards blocked nothing new.

The limits: a few rare shell forms are still misread. A text guard stops slips, not someone who wants to get around it.

The lesson: if your check parses a language, let the real interpreter say what each test line does.

Which of your checks reads shell, SQL or YAML as plain text, and what has slipped past it?

Part 11 of my Cloud & DevOps notes.

#DevOps #Bash #AIAgents #Testing

## x

Reading the first words of a shell line is not enough: "gh >/dev/null pr merge 1" got past my merge guard.

In review, 9,000 random lines ran in real shells with stub programs. The old guards missed about 2,760 merges, the new ones 5. Let the real shell check your parser.

## facebook

My AI coding agents are not allowed to merge code on their own. A small guard reads each command first and stops a merge.

It looked at the first words of the command. But the shell lets you put "send the output over there" in the middle of a command, and then the first words look different. The merge still runs, and my guard did not see it.

To test the fix, 9,000 random commands ran in real shells with harmless stand-in programs. The old guard missed about 2,760 merges. The new one missed 5, and 4 of those are fixed since.

The lesson: let the real program check your checker.

Part 11 of my Cloud & DevOps notes.

## telegram

Reading the first words of a shell command is not enough. This line got past the guard that stops my coding agents from merging:

gh >/dev/null pr merge 1

Bash allows a redirect before, inside or after a simple command, takes it out and runs the rest. ecosys pull request 227 moves every redirect to the end of its command before any guard reads it.

The check was the real shell: 9,000 random lines with stub programs. The old hooks missed about 2,760 merges, the new ones 5, and 4 of those are fixed since. The pull request describes this run; its script is not in the repo. A replay of 42,219 past commands blocked nothing new.

A few rare shell forms are still misread.

Lesson: if your check parses a language, let the real interpreter say what each test line does.

Part 11 of my Cloud & DevOps notes.
