"""Toy example: 12 processes each append one line to the same file, in three ways.

Every version swaps the new file in with os.replace, so no reader ever sees half a file. Only the version that reads
inside the lock keeps every line. A barrier makes the bad case happen every time: in the first two versions all
writers read the file before any of them writes.
A fresh, smaller version of the append in ecosys PR 198 (tools/session/_daylistlib.py) and its concurrency tests.

Run: python append_race.py   (output: append_race.expected; run on Linux; needs fcntl)
"""

import fcntl
import multiprocessing as mp
import os
import tempfile
from pathlib import Path

WRITERS = 12


def swap_in(path, text):
    """Atomic replace: write a temporary file next to the target, then rename it over the target."""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def no_lock(path, line, barrier):
    text = path.read_text()
    barrier.wait()  # everyone has read
    swap_in(path, text + line)


def lock_the_write(path, line, barrier):
    text = path.read_text()
    barrier.wait()  # everyone has read
    with open(path.with_name("list.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        swap_in(path, text + line)


def lock_then_read(path, line, barrier):
    barrier.wait()  # everyone starts together
    with open(path.with_name("list.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        text = path.read_text()
        swap_in(path, text + line)


def run(append):
    ctx = mp.get_context("fork")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "list.md"
        path.write_text("")
        barrier = ctx.Barrier(WRITERS, timeout=30)
        writers = [ctx.Process(target=append, args=(path, f"line {i}\n", barrier)) for i in range(WRITERS)]
        for p in writers:
            p.start()
        for p in writers:
            p.join()
        assert all(p.exitcode == 0 for p in writers)
        return len(path.read_text().splitlines())


if __name__ == "__main__":
    for name, append in (("os.replace, no lock", no_lock), ("read, then lock the write", lock_the_write),
                         ("lock, then read and write", lock_then_read)):
        print(f"{name:<26} {run(append):>2} of {WRITERS} lines kept")
