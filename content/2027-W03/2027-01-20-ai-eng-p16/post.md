---
date: 2027-01-20
series: ai-engineering
part: 16
title: "A new setting, and no cached line lost"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://github.com/nghiep-pham-ecosys/nghiep-motion-studio/pull/165
  - https://github.com/nghiep-pham-ecosys/nghiep-motion-studio/pull/171
image_alt: "A table card, toy example with 3 scenes of one cached voice line each: with a new field in the hash, 3 of 3 are made again although nobody uses the field. With the seed in its old place, 0 of 3 are made again when nobody uses it, and 1 of 3 when one scene does. Lesson: pin old cache keys in a test."
status: approved
work: [nms-voice-seed-cache-key, nms-voice-seed-in-talks]
card:
  layout: table
  theme: dark
  headline: "Add a setting, keep the cache"
  rows:
    - ["Toy example, 3 scenes", "made again"]
    - ["New field, nobody uses it", "3 of 3"]
    - ["Seed in place, nobody uses it", "0 of 3"]
    - ["Seed in place, 1 scene does", "1 of 3"]
  lesson: "Pin old cache keys in a test."
---

## linkedin

9,912 cached line names, and not one changed when I added a new setting to the voice step of nghiep-motion-studio. That check ran on the first commit of pull request 165.

The tool narrates my talk videos with a clone of my voice. Each spoken line is a file, named after a hash of its text, engine, voice, language and settings, including one random seed, 1234.

Sometimes a line comes out wrong. Delete its file, and the same seed gives the same take. Change the seed, and every line is made again. So I wanted a seed per scene.

The trap: if the new field always goes into the hash, even as null, every old name changes. A toy script, 3 scenes of one line:

New field in the hash, nobody uses it: 3 of 3 made again
Seed in its old place, nobody uses it: 0 of 3
Seed in its old place, one scene uses it: 1 of 3

The pull request puts a scene's own seed where 1234 stood.

One test holds three file names made by the old code. For this post I put a null into the hash in a copy of the repo. Of 147 tests, only that test failed.

The limits: no real voice model ran, so nobody has heard such a retake. The daily talk files could not carry the seed until pull request 171.

The lesson: before you touch a cache key, pin a few old keys in a test.

What was the last change that emptied one of your caches, and how did you notice?

Part 16 of my AI Engineering notes.

#AIEngineering #Caching #TextToSpeech #Python

## x

9,912 cached line names, 0 changed, after I added a per-scene voice seed to my TTS step (checked on the first commit).

The trap: a new field in the hash, even as null, renames every old file. Put the new value where the old one stood, and pin old keys in a test.

## facebook

My talk videos use a copy of my own voice. Every spoken line is saved, so an unchanged line is never made twice.

Sometimes a line comes out wrong, and I want a new take of its scene only. But each file name depends on all the settings. Add a new setting carelessly, and every saved line looks new and is made again.

So lines without the new setting keep their old names. In a check of 9,912 names, on the first version of the change, none was different.

The lesson: before you change how saved work is named, write a test that remembers a few old names.

Part 16 of my AI Engineering notes.

## telegram

9,912 cached line names, and not one changed when I added a new setting to the voice step of nghiep-motion-studio.

Each spoken line is a file named after a hash of its text, voice and settings, including one seed. Pull request 165 lets a scene carry its own seed, so that scene can be made again without the others. The check of the 9,912 names ran on its first commit.

The trap: if the new field always goes into the hash, even as null, every old name changes. In a toy script with 3 scenes that makes 3 of 3 again. With the new seed in the place of the old one it is 0 of 3, and 1 of 3 when one scene uses it.

One test holds three file names made by the old code. I put a null into the hash in a copy of the repo: of the 147 tests around it, only that one failed.

The limits: no real voice model ran, and the daily talk files could not carry the seed until pull request 171.

Lesson: before you touch a cache key, pin a few old keys in a test.

Part 16 of my AI Engineering notes.
