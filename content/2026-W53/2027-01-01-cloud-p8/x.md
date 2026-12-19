<!-- X post for 2027-01-01. Schedule on x.com for Fri 01 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A code card, toy example: a check that resolves a path before asking if it is under tmp returns False for tmp/venv/bin/python, a symlink to the system python, so a venv in tmp passes; checking the path as written and resolved returns True.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-01-cloud-p8/
-->

1 symlink was enough to walk a /tmp venv past my first guard: it resolved each path before checking it was under /tmp.

A venv's bin/python is a symlink to the system python, so /tmp/venv/bin/python resolves outside /tmp and passes. Now I check each path as written and resolved.
