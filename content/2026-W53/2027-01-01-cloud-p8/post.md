---
date: 2027-01-01
series: cloud-devops
part: 8
title: "The symlink that walked past /tmp"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://github.com/nghiep-pham-ecosys/nghiep-motion-studio/pull/126
image_alt: "A code card, toy example: a check that resolves a path before asking if it is under tmp returns False for tmp/venv/bin/python, a symlink to the system python, so a venv in tmp passes; checking the path as written and resolved returns True."
status: approved
work: nms-tmp-guard-upload-count
card:
  layout: code
  theme: dark
  headline: "resolve() let a /tmp venv through"
  code:
    - "# toy example: tmp stands in for /tmp"
    - "p = tmp / \"venv\" / \"bin\" / \"python\""
    - "p.symlink_to(usr / \"python3.12\")"
    - "> inside(p.resolve(), tmp)                # False"
    - "inside(p, tmp) or inside(p.resolve(), tmp)  # True"
  lesson: "Check the path as written and resolved."
---

## linkedin

Resolving a path before checking whether it is under /tmp. My first guard did that, and a whole venv in /tmp would have walked through it.

nghiep-motion-studio renders my lesson videos on a WSL machine. Once, a WSL restart after an out-of-memory stop wiped /tmp in the middle of a multi-hour render, with its venv and inputs.

So pull request 126 makes long jobs refuse any input, venv or output folder under /tmp (exit 3).

The first commit resolved each path, then asked if it lay under /tmp. That looks careful: it follows symlinks to the real file.

But a venv's bin/python is a symlink to the system python. Resolve /tmp/venv/bin/python and you land outside /tmp. The check passes, and the venv still vanishes with /tmp.

The commit that addressed review checks each path twice: as written, and resolved. As written catches the venv. Resolved catches the opposite case, a link elsewhere that points into /tmp. A test builds both links and expects a refusal for each.

In a toy example next to this post, the venv's python comes out False when resolved only, and True when checked as written too.

Tests set MOTION_STUDIO_ALLOW_TMP_INPUTS=1, because their own work folder is temporary. Only "1" opts out.

The lesson: following symlinks answers "where is the real file?", not "what is lost when this folder is wiped?". Check both forms.

Which path check in your tooling has a symlink walked past?

Part 8 of my Cloud & DevOps notes.

#DevOps #Linux #Python #WSL

## x

1 symlink was enough to walk a /tmp venv past my first guard: it resolved each path before checking it was under /tmp.

A venv's bin/python is a symlink to the system python, so /tmp/venv/bin/python resolves outside /tmp and passes. Now I check each path as written and resolved.

## facebook

My video tool runs jobs that take hours. Once, the computer emptied its temporary folder in the middle of one, and the job lost its files.

So I made long jobs refuse to use that folder. My first check had a hole. It followed shortcuts to the real file before deciding. A Python setup in the temporary folder points to Python outside it, so the check let it through, even though the setup itself would still be wiped.

Now it checks each path twice: as written, and where the shortcut leads.

The lesson: ask what gets wiped, not only where a shortcut points.

Part 8 of my Cloud & DevOps notes.

## telegram

Resolving a path before checking whether it is under /tmp: my first guard did that, and a venv in /tmp would have passed.

nghiep-motion-studio pull request 126: after a WSL restart (an out-of-memory stop) wiped /tmp in the middle of a multi-hour render, long jobs now refuse inputs, venvs and output folders under /tmp (exit 3). The first commit resolved each path first. But a venv's bin/python is a symlink to the system python, so /tmp/venv/bin/python resolves outside /tmp. The fix after review checks each path as written and resolved; a test builds both kinds of link and expects a refusal for each. Tests opt out with MOTION_STUDIO_ALLOW_TMP_INPUTS=1.

Lesson: a path check that follows symlinks answers "where is the real file?", not "what is lost when the folder is wiped?". Check both.

Part 8 of my Cloud & DevOps notes.
