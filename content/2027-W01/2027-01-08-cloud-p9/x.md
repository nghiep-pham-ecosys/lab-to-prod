<!-- X post for 2027-01-08. Schedule on x.com for Fri 08 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A code card, toy example in bash: fail is a command that exits 2 and writes nothing to stdout. fail > log; cat log exits 0. fail > log && cat log exits 2. fail > log; rc=$?; cat log; exit $rc exits 2. fail | cat exits 0, and with set -o pipefail it exits 2. Lesson: a ; list or a pipe exits with its last command's status.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-08-cloud-p9/
-->

0 was the exit status of a merge call that merged nothing.

merge org/repo 12 > log; cat log: the tool failed with a usage error (exit 2), then cat printed the empty log and exited 0. A ; line reports its last command's status. Now the line must end on the verdict.
