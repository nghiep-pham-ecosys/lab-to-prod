---
date: 2026-12-25
series: ai-engineering
part: 12
title: "Measure the file you ship"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://ffmpeg.org/ffmpeg-codecs.html
  - https://www.itu.int/rec/R-REC-BS.1770
image_alt: "A table card about the audio of a narrated video: loudnorm reported a true peak of -2.0 dBTP for the mix; after the AAC encode it measures +0.9 dBTP, over the gate limit of -1; in a toy test, turning off AAC noise substitution moves the peak of left minus right from -31.4 to -66.2 dB; re-rendered and measured on the encoded file, the video is at -14.3 LUFS and -1.5 dBTP."
status: approved
work: nms-aac-pns-true-peak
card:
  layout: table
  theme: dark
  headline: "The encoder moved the peak"
  rows:
    - ["loudnorm reported", "-2.0 dBTP"]
    - ["After the AAC encode", "+0.9 dBTP, limit -1"]
    - ["Toy: L minus R peak", "PNS on -31.4, off -66.2 dB"]
    - ["Re-rendered, measured", "-14.3 LUFS, -1.5 dBTP"]
  lesson: "Measure the encoded file, as the gate does."
---

## linkedin

1 dB of headroom was not enough. loudnorm reported -2.0 dBTP for my narration; the AAC file measured +0.9 dBTP.

nghiep-motion-studio renders my lesson videos with an AI voice. Its gate wants -14 LUFS and at most -1 dBTP true peak on the finished file. loudnorm aims 1 dB lower, at -2 dBTP, because an encode raises peaks.

On 15 December one quiet lesson failed the gate anyway. Pull request 107 fixed it in three layers.

First, ffmpeg's built-in AAC encoder turns on perceptual noise substitution (PNS) by default: some high bands become noise the decoder makes up, per channel.

My narration is mono, so left and right should match. PNS put noise between them. In a toy test in the post folder, the left-minus-right peak is -31.4 dB with PNS and -66.2 dB with -aac_pns 0.

Second, isolated clicks are limited before loudnorm. With PNS off and the clicks limited, the lesson re-rendered at -14.3 LUFS and -1.5 dBTP, gate 8 of 8.

Third, a safety net. A synthetic burst still measured +0.14 dBTP; loudnorm had reported -2.0.

So the render measures the encoded file the way the gate does. Above -1.2 dBTP, it runs loudnorm again with a lower peak target, at most twice. One pass brought that test to -1.49 dBTP.

Not checked: whether PNS on a voice is audible. I only measured it.

The lesson: measure the file you ship, the way your gate does.

Where in your media pipeline do you measure loudness: before the encode, or on the delivered file?

Part 12 of my AI Engineering notes.

#AIEngineering #AudioEngineering #FFmpeg #Python

## x

1 dB of headroom was not enough. loudnorm reported -2.0 dBTP for my narration; the AAC file measured +0.9 (gate limit -1).

One cause: ffmpeg's AAC noise substitution, on by default, adds noise between L and R of a mono voice. Fix: -aac_pns 0, then measure the encoded file.

## facebook

My videos have a check that the voice is not too loud. I made the sound a little quieter than the limit, to leave room. One video still failed.

The step that compresses the sound into the final file made the loudest moments louder. One reason: by default it fills some high sounds with made-up noise, different in the left and right ear, even when the voice is the same in both.

I turned that off. And the tool now measures the finished file, and fixes it if needed, instead of trusting the sound before compression.

The lesson: check what you deliver, not what you started with.

Part 12 of my AI Engineering notes.

## telegram

1 dB of headroom was not enough. loudnorm reported -2.0 dBTP for my narration; the AAC file measured +0.9 dBTP (the gate allows -1 dBTP).

nghiep-motion-studio pull request 107, three layers. ffmpeg's AAC encoder has perceptual noise substitution on by default: on a mono voice it put noise between left and right (in a toy test at 192 kb/s the left-minus-right peak is -31.4 dB, and -66.2 dB with -aac_pns 0). Isolated clicks are now limited before loudnorm: with both, the lesson re-rendered at -14.3 LUFS, -1.5 dBTP, gate 8 of 8. And a safety net: a synthetic burst still measured +0.14 dBTP after the encode (loudnorm had reported -2.0), so the render measures the encoded file as the gate does and, above -1.2 dBTP, runs loudnorm again with a lower peak target, at most twice.

Lesson: measure the file you ship, not the mix before the encoder.

Part 12 of my AI Engineering notes.
