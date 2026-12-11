---
date: 2026-12-18
series: ai-engineering
part: 10
title: "No merged work, no post"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources: []
image_alt: "A table card, toy example of the work check on a content calendar: a post with no work ref fails; a post whose work was merged a day after the post date fails; a post whose work id is not in the ledger fails; a post backed by work merged by its date passes."
status: approved
work: [l2p-work-ledger, l2p-work-link-checks]
card:
  layout: table
  theme: light
  headline: "The calendar answers to the ledger"
  rows:
    - ["No work ref", "error"]
    - ["Work merged after the post", "error"]
    - ["Work not in the ledger", "error"]
    - ["Merged by the post date", "ok"]
  lesson: "No work, no post: a check that fails. Toy example."
---

## linkedin

Planning posts from a list of topics, then letting an AI agent draft them. When I added a check against that, none of the 66 planned items from week 48 on had merged work behind it.

These notes are drafted each week by an agent in this repo, from a content calendar. The calendar had topics. Nothing tied a topic to work I had actually done.

In November, pull request 41 added a work ledger: one entry per piece of merged work, with its merge date and one sentence on what it does. It started with 11 entries.

Then validate.py, the check that gates every pull request here, began to fail:

an item from week 48 on with no work: ref
a work id that is not in the ledger, or work merged after the post date
a post whose work: differs from its calendar item

So in the same pull request, all 66 moved to a parked list, without dates.

Pull request 43 also put the rule into the review, and the judge now opens each merged change.

The fact-check got a "Done work" outcome: a claim about what I built, measured or fixed must show in the diff, a test or the pull request text, or it is cut.

The cost: a week with less merged work gets fewer posts.

The lesson: when an AI drafts about your work, make "no work, no post" a check that fails, not a line in a prompt.

If you use AI to help you write about your work, what stops it from describing work you did not do?

Part 10 of my AI Engineering notes.

#AIEngineering #LLM #AIAgents #LearningInPublic

## x

Planning posts from topics and letting an AI agent draft them.

When my check landed, none of the 66 planned items from week 48 on had merged work behind it.

Now every post points to a ledger entry of merged work, dated on or before the post, or validation fails.

## facebook

An AI helper drafts these posts for me each week, from a calendar of topics.

The problem: a topic is not proof of work. Nothing stopped a post about something I had not built.

So I added a list of my finished, merged work, and a check that fails any planned post that does not point to it. When the check went in, none of the 66 planned posts had finished work behind it, so all went back on the shelf.

Now a claim about what I built must show up in the code change, or it is cut.

The lesson: turn your honesty rule into a test.

Part 10 of my AI Engineering notes.

## telegram

Planning posts from topics and letting an AI agent draft them.

Lab-to-prod pull request 41 added a work ledger (11 entries at first, each with a merge date) and made validate.py fail: an item from week 48 on with no work: ref, an id not in the ledger, work merged after the post date, a post whose work: differs from the calendar. None of the 66 planned items from week 48 on had merged work, so all moved to a parked list.

Pull request 43 also put the rule into the review: the fact-check cuts any claim about built, measured or fixed work that the diff, a test or the pull request text does not show, and the judge opens each merged change.

Toy example of the check in the post folder.

Lesson: make "no work, no post" a failing check, not a prompt line.

Part 10 of my AI Engineering notes.
