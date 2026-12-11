---
date: 2026-12-17
series: cloud-devops
part: 6
title: "A green test over an empty glob"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources: []
image_alt: "A table card, toy example of a convention test that loops over a glob: with the right folder and a misspelled Sorce: line it fails; with a wrong folder name it finds 0 unit modules and passes; with a guard that asserts at least 7 modules it fails again."
status: approved
work: psl-source-convention-test
card:
  layout: table
  theme: yellow
  headline: "Count what the test checked"
  rows:
    - ["Right folder, Sorce: typo", "FAILED"]
    - ["Wrong folder, no guard", "OK, 0 units checked"]
    - ["Wrong folder, count >= 7", "FAILED, 2 found"]
  lesson: "Assert the count. Toy example."
---

## linkedin

Trusting a test that loops over a glob. If the glob finds nothing, the loop runs zero times and the test is green.

process-sim-lab, my process simulation library, has a rule: every model module names its source in its docstring and has its own test file. In November I added a test for it. It globs units/*.py, adds antoine.py and flowsheet.py, and checks each module for a "Source:" line and a matching tests/test_<module>.py.

A test like that can pass for the wrong reason. Two things guard it.

First, a count. The first test asserts at least 7 modules; there were 8. Point the glob at a folder that does not exist and it finds 0 units. The 2 fixed modules still pass, so only the count fails: "2 not greater than or equal to 7".

Second, I watched it fail once. Before merging, I changed "Source:" to "Sorce:" in the stirred-tank module and got "cstr.py: no 'Source:' line in the module docstring", FAILED (failures=1). Then I reverted it.

A toy script in the post folder replays all three cases with made-up modules.

The limit: 7 is a floor. It catches an empty glob, not one missing module.

The lesson: when a test loops over files, assert how many it found, and break it once on purpose before you trust it.

How do you check that a new test can actually fail before you merge it?

Part 6 of my Cloud & DevOps notes.

#Testing #Python #CICD #DevOps

## x

Trusting a test that loops over a glob. Wrong folder name: 0 files found, test green.

My convention test asserts at least 7 modules. Wrong folder: "2 not greater than or equal to 7". And before merging I typed "Sorce:" once to watch it fail.

## facebook

I wrote an automatic check: every part of my simulation library must say where its equations come from.

Such a check reads a list of files. If the list is empty, for example because of a typo in a folder name, there is nothing to check, and it reports success.

So my check also counts the files, and fails if there are fewer than expected. And before I trusted it, I broke one file on purpose to see the check go red, then fixed it again.

The lesson: a test you have never seen fail has not been tested.

Part 6 of my Cloud & DevOps notes.

## telegram

Trusting a test that loops over a glob: if the glob finds nothing, the loop runs zero times and the test is green.

The process-sim-lab convention test globs units/*.py, adds antoine.py and flowsheet.py, and checks each module for a "Source:" line and a test file. Its first test asserts at least 7 modules (there were 8). With a wrong folder name, the glob finds 0 units, the 2 fixed modules pass, and only the count fails: "2 not greater than or equal to 7". Changing "Source:" to "Sorce:" in cstr.py fails it too (FAILED, failures=1), then revert.

A toy script with made-up modules replays the three cases.

Lesson: assert how many files a test checked, and watch it fail once.

Part 6 of my Cloud & DevOps notes.
