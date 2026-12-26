---
date: 2027-01-15
series: cloud-devops
part: 10
title: "Atomic writes, 11 lost lines"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://docs.python.org/3/library/os.html
  - https://man7.org/linux/man-pages/man2/flock.2.html
image_alt: "A table card, toy example: 12 processes each append one line to the same file. With os.replace and no lock, 1 of 12 lines is kept. Reading first and locking only the write keeps 1 of 12. Taking the lock, then reading and writing, keeps 12 of 12. Lesson: read inside the lock."
status: approved
work: ecosys-day-list-lock
card:
  layout: table
  theme: light
  headline: "Atomic writes, 11 lost lines"
  rows:
    - ["Toy example", "12 writers, 1 line each"]
    - ["os.replace, no lock", "1 of 12 kept"]
    - ["Read, then lock the write", "1 of 12 kept"]
    - ["Lock, then read and write", "12 of 12 kept"]
  lesson: "Read inside the lock."
---

## linkedin

1 line of 12 survived when 12 processes each added a line to the same file. Every write was atomic.

That is a toy example, but the risk was real. Two of my Claude Code sessions share one task list for the day, and a session that rewrites the whole file can drop a line the other has just added.

os.replace alone does not fix it. It swaps a finished file in as one atomic step, so a reader never sees half a file. But each writer still starts from the copy it read earlier. The last swap wins.

A lock in the wrong place does not fix it either. In my toy script, all writers in the first two versions read before anyone writes:

os.replace, no lock: 1 of 12 lines kept
Read, then lock the write: 1 of 12 kept
Lock, then read and write: 12 of 12 kept

Pull request 198 in my ecosys repo does the third. One command takes an exclusive flock on a small file next to the list, reads the list again, inserts one line and swaps the file in.

One test switches the lock off and expects lines to go missing. That shows the real test can fail.

The limit: flock is advisory. A program that never asks for the lock can still overwrite the list.

The lesson: an atomic write protects readers. To protect other writers, read inside the lock.

Which file do two of your jobs, scripts or agents both write to, and what stops them from losing each other's changes?

Part 10 of my Cloud & DevOps notes.

#DevOps #Python #Linux #Concurrency

## x

1 line of 12 survived when 12 processes each added a line to one file (toy example). Every write was atomic.

os.replace protects readers from half a file. It does not stop a writer from saving an old copy. Take the lock first, then read, then write: 12 of 12.

## facebook

Two of my AI coding sessions share one to-do list for the day. If both save it at the same moment, one can wipe out the line the other just added.

I tried the problem in a small test: 12 programs, each adding one line to the same file. Only 1 line survived. Each had read the old list, added its own line and saved over the others.

The fix is to take turns. Each program waits for its turn, reads the newest list, adds its line and saves. Then all 12 lines were there.

The lesson: read the file again once it is your turn, not before.

Part 10 of my Cloud & DevOps notes.

## telegram

1 line of 12 survived when 12 processes each added a line to the same file (toy example). Every write was atomic.

os.replace swaps a finished file in as one step, so a reader never sees half a file. But each writer starts from the copy it read earlier, and the last swap wins. Locking only the write does not help: still 1 of 12 when all writers have read first. Lock, then read and write: 12 of 12.

ecosys pull request 198 does that for a task list two Claude Code sessions share: an exclusive flock on a file next to the list, a fresh read, one inserted line, os.replace. One test switches the lock off and expects lost lines. The limit: flock is advisory, so a program that never asks for the lock can still overwrite the list.

Lesson: an atomic write protects readers. To protect other writers, read inside the lock.

Part 10 of my Cloud & DevOps notes.
