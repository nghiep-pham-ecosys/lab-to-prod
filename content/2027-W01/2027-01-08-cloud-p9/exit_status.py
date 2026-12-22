"""Toy example: which exit status a shell line reports when a failing command writes to a log first.

`fail` stands in for a tool that refuses its arguments: a usage message on stderr, nothing on stdout, exit 2
(argparse's usage-error code). The same shape broke a merge call in ecosys PR 171's lesson:
`merge org/repo 12 > log; cat log` exited 0, the status of cat.
A `;` list and a pipe report their last command; an `&&` list stops at the first failure and reports it.

Run: python exit_status.py   (output: exit_status.expected; needs bash)
"""

import subprocess
import tempfile

FAIL = "fail() { echo 'usage: error' >&2; return 2; }; "

lines = [
    "fail > log; cat log",
    "fail > log && cat log",
    "fail > log; rc=$?; cat log; exit $rc",
    "echo 'VERDICT: ERROR' > log; grep -q 'VERDICT: MERGED' log",
    "fail | cat",
    "set -o pipefail; fail | cat",
]

with tempfile.TemporaryDirectory() as tmp:
    for line in lines:
        run = subprocess.run(["bash", "-c", FAIL + line], cwd=tmp, capture_output=True, text=True)
        print(f"exit {run.returncode}  {line}")
