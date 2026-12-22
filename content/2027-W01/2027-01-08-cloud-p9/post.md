---
date: 2027-01-08
series: cloud-devops
part: 9
title: "The exit status was cat's"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://www.gnu.org/software/bash/manual/html_node/Lists.html
  - https://github.com/nghiep-pham-ecosys/ecosys/pull/171
image_alt: "A code card, toy example in bash: fail is a command that exits 2 and writes nothing to stdout. fail > log; cat log exits 0. fail > log && cat log exits 2. fail > log; rc=$?; cat log; exit $rc exits 2. fail | cat exits 0, and with set -o pipefail it exits 2. Lesson: a ; list or a pipe exits with its last command's status."
status: approved
work: ecosys-merge-exit-status
card:
  layout: code
  theme: dark
  headline: "The line's status was cat's"
  code:
    - "# toy example: fail exits 2"
    - "> fail > log; cat log                   # exit 0"
    - "fail > log && cat log                 # exit 2"
    - "fail > log; rc=$?; cat log; exit $rc  # exit 2"
    - "fail | cat                            # exit 0"
    - "set -o pipefail; fail | cat           # exit 2"
  lesson: "A ; list or a pipe exits with its last command's status."
---

## linkedin

0 was the exit status of a merge call that merged nothing.

My coding agent ships pull requests through a small merge tool in my ecosys repo. In one session it ran it in the background:

merge org/repo 12 > log; cat log

The tool takes the repo as a --repo flag, so argparse refused the positional one: a usage message on stderr, exit 2, an empty log. Then cat printed the empty log and exited 0. The background task reported success.

The Bash manual says it plainly: in commands joined by ';', the return status is the exit status of the last command executed. A pipe works the same way, unless pipefail is on.

Pull request 171 adds two guards. A hook on the agent's shell tool blocks a merge call whose stdout goes to a file when the line ends on something else, such as cat log. The line must end on grep -q 'VERDICT: MERGED' log or on the merge itself, or keep $? right after the merge.

And a usage error now also prints a VERDICT: ERROR line on stdout, so a log of stdout alone says why nothing merged.

In a toy script next to this post, fail > log; cat log exits 0, while fail > log && cat log exits 2: && stops at the failure.

The lesson: a ; list or a pipe reports the status of its last command, not the one you care about. End on the command whose result you trust, or save $? before you read the log.

Which line in your scripts or CI ends on a cat, a tee or an echo?

Part 9 of my Cloud & DevOps notes.

#DevOps #Bash #Shell #CICD

## x

0 was the exit status of a merge call that merged nothing.

merge org/repo 12 > log; cat log: the tool failed with a usage error (exit 2), then cat printed the empty log and exited 0. A ; line reports its last command's status. Now the line must end on the verdict.

## facebook

My coding assistant once reported a successful merge that never happened.

It ran two steps on one line: the merge, which saved its output to a file, then a step that showed the file. The merge failed at once: one setting was given the wrong way. The second step worked fine. Steps chained that way only report how the last one went, so the whole line looked like a success.

Now a check refuses that line, and the merge tool writes its error into the log.

The lesson: when you chain steps one after another, make sure the last one is the step whose result you care about.

Part 9 of my Cloud & DevOps notes.

## telegram

0 was the exit status of a merge call that merged nothing.

My coding agent ran my merge tool in the background as merge org/repo 12 > log; cat log. The tool takes the repo as a --repo flag, so argparse refused it: usage message on stderr, exit 2, empty log. cat then exited 0 and the task reported success. The Bash manual: in a ';' list, the return status is the exit status of the last command executed; a pipe is the same unless pipefail is on.

ecosys pull request 171: a hook on the agent's shell tool blocks a merge call with stdout to a file unless the line ends on grep -q 'VERDICT: MERGED' log or on the merge itself, or keeps $? right after it. A usage error now also prints VERDICT: ERROR on stdout.

Lesson: a ; list or a pipe reports its last command's status (an && list stops at the first failure). End on the command whose result you trust, or save $? before you read the log.

Part 9 of my Cloud & DevOps notes.
