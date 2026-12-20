---
date: 2026-12-28
series: cloud-devops
part: 7
title: "84 of 84 files identical"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-29T19:00:00+07:00
sources:
  - https://github.com/nghiep-pham-ecosys/lab-to-prod/pull/94
  - https://github.com/nghiep-pham-ecosys/lab-to-prod/pull/92
image_alt: "A table card about two dependency patches in the lab-to-prod repo: CI was green for both; the blog patch built 42 pages with 84 of 84 output files identical; the video renderer patch closed 6 alerts and a published Short rendered again matched with SSIM 0.99997 over 1,320 frames; 3 alerts stay open because svgo does not accept their fix yet."
status: approved
work: [l2p-gitleaks-pr-title, l2p-render-short-patches, l2p-blog-xml-parser-patch]
card:
  layout: table
  theme: yellow
  headline: "Green CI, then diff the output"
  rows:
    - ["CI", "validate + gitleaks: green"]
    - ["Blog patch", "84 of 84 files identical"]
    - ["Video patch", "SSIM 0.99997, 1,320 frames"]
    - ["Still open", "3 alerts, svgo blocks the fix"]
  lesson: "Compare the build output before and after."
---

## linkedin

84 of 84 build files identical, before and after. That, not the green CI run, is how I checked a dependency patch on my blog.

lab-to-prod builds my blog and renders the short videos for these posts. On 17 December I merged three changes to it.

Pull request 91 added the gate. A gitleaks job scans the full history for secrets (151 commits, no leaks), and ci-result fails unless both validate and gitleaks pass. A pr-title check came with it.

Then two patches for Dependabot alerts went through that gate, green.

Pull request 94 moved fast-xml-parser from 5.12.0 to 5.12.1 in the blog. I built the site locally before and after: 42 pages, and all 84 output files were identical.

Pull request 92 closed six alerts in the video renderer. Remotion went from 4.0.543 to 4.0.550.

I rendered a published Short again and compared it with the original: SSIM mean 0.99997 over 1,320 frames, lowest 0.9998. Close, not identical, and I have not looked at which pixels moved.

Three css-what alerts stay open. Their fix is 8.1.0, and the newest svgo still asks for ^7.

Green checks say the tests pass, the blog builds and no secret leaked. The output diff says readers will see the same thing. Both numbers come from my local runs and are in the pull request text.

The lesson: for a dependency patch, compare the build output before and after, not only the tests.

How do you check that a dependency bump changed nothing your users see?

Part 7 of my Cloud & DevOps notes.

#DevOps #CICD #GitHubActions #Security

## x

84 of 84 build files identical, before and after. That, not green CI, is how I checked a dependency patch on my blog.

A second patch, in my video renderer, closed 6 alerts. A published Short rendered again: SSIM 0.99997 over 1,320 frames. Close, not identical.

## facebook

Tools that build my blog get small security updates. An automatic check runs on each one, and it was green.

Green only means the tests pass. So I also built the whole site before and after the update and compared every file: 84 of 84 were the same.

For the tool that makes my short videos, I made one published video again and compared it with the original, frame by frame. They were almost identical.

Three warnings stay open: another tool the blog uses does not accept their fix yet.

The lesson: after an update, compare what your users get, not only the test results.

Part 7 of my Cloud & DevOps notes.

## telegram

84 of 84 build files identical, before and after: that, not the green CI run, is how I checked a dependency patch on my blog.

lab-to-prod, 17 December. Pull request 91 added a full-history gitleaks scan (151 commits, no leaks) and a ci-result gate over validate and gitleaks. Pull request 94 moved fast-xml-parser 5.12.0 to 5.12.1: the site built 42 pages before and after, all 84 output files identical. Pull request 92 closed six Dependabot alerts in the video renderer (1 critical, 3 high, 2 medium), Remotion 4.0.543 to 4.0.550; a published Short rendered again matched at SSIM mean 0.99997 over 1,320 frames, lowest 0.9998. Three css-what alerts stay open: the fix is 8.1.0 and the newest svgo asks for ^7.

Lesson: for a dependency patch, compare the build output, not only the tests.

Part 7 of my Cloud & DevOps notes.

## youtube

Dependency Patch Check: 84 of 84 Build Files Identical #Shorts
Two patches for Dependabot alerts passed CI. Then the check that matters for readers: the blog built before and after, 42 pages and 84 of 84 output files identical, and a published Short rendered again, SSIM mean 0.99997 over 1,320 frames.
The rule: compare the build output before and after, not only the tests. Part 7 of my Cloud & DevOps notes.
