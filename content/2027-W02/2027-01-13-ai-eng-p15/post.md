---
date: 2027-01-13
series: ai-engineering
part: 15
title: "The line my cloned voice read twice"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://github.com/nghiep-pham-ecosys/nghiep-motion-studio/pull/156
image_alt: "A table card about checking a cloned voice line by line, as audio length against expected length: good lines reach 2.39 times, lines read twice lie at 1.94 to 3.58 times, so the two overlap, and a line with 22 seconds of silence was at 6.14 times. Lesson: length finds the silence, the words heard find the repeat."
status: approved
work: nms-line-reads-gate
card:
  layout: table
  theme: yellow
  headline: "One length limit cannot split these"
  rows:
    - ["Audio length", "against expected length"]
    - ["Good lines", "up to 2.39 x"]
    - ["Lines read twice", "1.94 to 3.58 x"]
    - ["22 s of silence", "6.14 x"]
  lesson: "Length finds silence. Words heard find repeats."
---

## linkedin

22 seconds of dead air sat in a finished video, and my quality gate passed it.

nghiep-motion-studio makes my lesson videos with a clone of my own voice. Sometimes the clone reads a short line twice, or leaves a long silence after it. The gate checked duration, loudness and subtitle drift, so it saw neither.

The obvious fix is a length limit: compare each line's audio with the time its text should need. The measurements say that is not enough.

Good lines: up to 2.39 times the expected length
Lines read twice: 1.94 to 3.58 times
The silent one: 6.14 times

The first two ranges overlap, so no single limit separates them.

Pull request 156 uses two signals per line:

Too long: over 2.5 times the expected length and at least 1.5 s over it. That finds the silence.
Read twice: the words a speech recogniser heard hold the line two times, and the audio is at least 1.3 times the expected length.

The recogniser already runs for the subtitle check, so there is no second run.

On six finished videos (1,315 lines and cues) it raised one flag, the real silence, and no false alarm. It flagged no double reading there. The tests for that rule use synthetic lines.

The lesson: put good and bad cases on the same axis before you pick a threshold. If they overlap, add a second signal.

Which of your checks has good and bad cases that overlap, and what second signal split them?

Part 15 of my AI Engineering notes.

#AIEngineering #TextToSpeech #SpeechRecognition #Python

## x

22 seconds of dead air sat in a finished video, and my quality gate passed it.

A length limit finds silence, but can miss a line the cloned voice read twice: good lines run up to 2.39x the expected length, double ones start at 1.94x. So the gate also checks the words heard.

## facebook

My lesson videos use a copy of my own voice. Sometimes the copy reads a short line twice, or goes silent after it. One finished video had 22 seconds of silence, and my automatic check let it through.

Measuring how long each line takes finds the silence. It does not reliably find the repeats, because some good lines are slow too.

So the check now also looks at the words a speech recogniser heard. If the same line is there twice, it fails and names the line.

The lesson: when good and bad look alike on one measure, add a second one.

Part 15 of my AI Engineering notes.

## telegram

22 seconds of dead air sat in a finished video, and my quality gate passed it.

nghiep-motion-studio pull request 156 checks each line of the cloned voice. Length alone is not enough: good lines reach 2.39 times the expected length, lines read twice lie at 1.94 to 3.58 times. The silent line was at 6.14 times.

So there are two rules. Too long: over 2.5 times the expected length and at least 1.5 s over it. Read twice: the words a speech recogniser heard hold the line two times, and the audio is at least 1.3 times the expected length.

On six finished videos (1,315 lines and cues): one flag, the real silence, and no false alarm. The read-twice rule is tested on synthetic lines.

Lesson: if good and bad cases overlap on one measure, add a second signal.

Part 15 of my AI Engineering notes.
