# X posts to schedule by hand: 2026-W53

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 28 Dec, 08:30

Image: `2026-12-28-cloud-p7/image.png`  
Alt text: A table card about two dependency patches in the lab-to-prod repo: CI was green for both; the blog patch built 42 pages with 84 of 84 output files identical; the video renderer patch closed 6 alerts and a published Short rendered again matched with SSIM 0.99997 over 1,320 frames; 3 alerts stay open because svgo does not accept their fix yet.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-28-cloud-p7/

```text
84 of 84 build files identical, before and after. That, not green CI, is how I checked a dependency patch on my blog.

A second patch, in my video renderer, closed 6 alerts. A published Short rendered again: SSIM 0.99997 over 1,320 frames. Close, not identical.
```

## Wed 30 Dec, 08:30

Image: `2026-12-30-ai-eng-p13/image.png`  
Alt text: A table card about a hook that checks an AI coding agent's brief before it starts: it blocks a missing Test line or a just recipe or npm script the repo lacks; it only warns on a command no README or CI holds; a replay of 95 stored prompts found 24 agent briefs, and 20 would block, 16 of them only for the new Checked line.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-30-ai-eng-p13/

```text
20 of my 24 old AI-agent briefs would be blocked by my new guard. 16 only for a line I had just added to the template.

The rule I kept: block what a file on disk can prove (no Test line, a missing just recipe or npm script). Warn on the rest.
```

## Fri 01 Jan, 08:30

Image: `2027-01-01-cloud-p8/image.png`  
Alt text: A code card, toy example: a check that resolves a path before asking if it is under tmp returns False for tmp/venv/bin/python, a symlink to the system python, so a venv in tmp passes; checking the path as written and resolved returns True.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-01-cloud-p8/

```text
1 symlink was enough to walk a /tmp venv past my first guard: it resolved each path before checking it was under /tmp.

A venv's bin/python is a symlink to the system python, so /tmp/venv/bin/python resolves outside /tmp and passes. Now I check each path as written and resolved.
```
