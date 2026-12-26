"""Toy example: find the narration lines a cloned voice read twice, or left silent, with two signals.

A small rewrite of the idea of nghiep-motion-studio PR 156 (src/motion_studio/reads.py) on four synthetic lines:
the length of the audio against the length the text should need, and the words a speech recogniser heard.
The lines and their lengths are made up to sit near what the PR measured: accepted lines reach 2.39 times the expected
length, double readings lie at 1.94 to 3.58 times, and one line with 22 s of silence was at 6.14 times.
Simpler than the real check: the expected length does not spell out numbers or acronyms, and a copy must match the
text exactly (the real one accepts a copy that is 80 % alike).

Run: python line_reads.py   (output: line_reads.expected)
"""

import re

TWICE_RATIO, LONG_RATIO, LONG_EXTRA_S = 1.3, 2.5, 1.5  # the PR's limits


def expected_s(text):
    """0.4 s plus 0.065 s per character, the constants of the PR."""
    return 0.4 + 0.065 * len(text)


def words(text):
    return re.findall(r"\w+", text.lower())


def twice(text, heard):
    return words(heard) == 2 * words(text)


lines = [  # name, text, seconds of audio, words heard
    ("normal", "Open the valve slowly.", 2.0, "Open the valve slowly."),
    ("slow", "Then we wait.", 2.8, "Then we wait."),
    ("read twice", "First, the pump.", 2.9, "First the pump, first the pump."),
    ("silence", "It works.", 6.0, "It works."),
]

found = {}
for name, text, audio, heard in lines:
    usual = expected_s(text)
    ratio = audio / usual
    too_long = ratio > LONG_RATIO and audio - usual >= LONG_EXTRA_S
    read_twice = ratio >= TWICE_RATIO and twice(text, heard)
    found[name] = (ratio, too_long, read_twice)
    verdict = " and ".join(w for w, hit in (("too long", too_long), ("read twice", read_twice)) if hit) or "ok"
    print(f"{name:<10}  {ratio:.2f}x expected  -> {verdict}")

print("length alone, limit 2.5x:", [n for n, (r, _, _) in found.items() if r > 2.5])
print("length alone, limit 1.9x:", [n for n, (r, _, _) in found.items() if r > 1.9])
print("length and words:        ", [n for n, (_, a, b) in found.items() if a or b])
