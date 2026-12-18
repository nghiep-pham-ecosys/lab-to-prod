"""AAC noise substitution puts noise between the channels of a mono voice. Toy example, written fresh.

nghiep-motion-studio PR #107 turned off perceptual noise substitution (PNS) in every AAC encode with -aac_pns 0.
PNS replaces some high bands with noise that the decoder makes up, separately per channel. A mono narration has
L = R exactly, so L minus R should be close to silence; with PNS the noise differs between L and R.

The signal here is a speech-like bed, the expression used in the PR's render test (voiced harmonics at 140, 280,
420 and 2300 Hz plus a little noise, under a syllable envelope), 8 s at 48 kHz, copied to both channels. It is
encoded at 192 kb/s (the renderer's default) twice, with and without -aac_pns 0, and decoded back. For each file
the script prints the peak of L minus R (ffmpeg volumedetect) and the true peak (ffmpeg ebur128, peak=true).

Needs ffmpeg on PATH. Checked with ffmpeg 6.1.1. Run:  python pns_side.py
"""

import re
import subprocess
import tempfile
from pathlib import Path

VOICE = ("(0.1*(sin(2*PI*140*t)+0.6*sin(2*PI*280*t)+0.4*sin(2*PI*420*t)+0.25*sin(2*PI*2300*t))"
         "+0.03*(2*random(0)-1))*pow(abs(sin(2*PI*3.3*t)),4)")


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-y", *args],
                          capture_output=True, text=True, check=True).stderr


def side_peak(path):
    err = ffmpeg("-i", str(path), "-af", "pan=mono|c0=c0-c1,volumedetect", "-f", "null", "-")
    return float(re.search(r"max_volume: (-?[\d.]+|-inf) dB", err).group(1))


def true_peak(path):
    err = ffmpeg("-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-")
    return float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)[-1])


with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "voice.wav"
    ffmpeg("-f", "lavfi", "-i", f"aevalsrc='{VOICE}':s=48000:d=8", "-ac", "2", str(src))
    print(f"source WAV: L minus R peak {side_peak(src)} dB, true peak {true_peak(src)} dBTP")
    for label, extra in (("PNS on (ffmpeg default)", []), ("PNS off (-aac_pns 0)", ["-aac_pns", "0"])):
        out = Path(tmp) / f"voice{len(extra)}.m4a"
        ffmpeg("-i", str(src), "-c:a", "aac", *extra, "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out))
        print(f"{label}: L minus R peak {side_peak(out)} dB, true peak {true_peak(out)} dBTP")
