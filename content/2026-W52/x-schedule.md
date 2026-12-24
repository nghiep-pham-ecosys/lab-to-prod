# X posts to schedule by hand: 2026-W52

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 21 Dec, 08:30

Image: `2026-12-21-sim-p6/image.png`  
Alt text: A table card about a stirred-tank model at the float64 edge: with V = 1e308 m3 and Q = 1e-300 m3/s the space time V / Q becomes infinity; with no reaction the physics gives conversion 0 and the float gives NaN; with a fast reaction the physics gives a conversion that tends to 1 and the float again gives NaN.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-21-sim-p6/

```text
1 is the right conversion for a fast reaction in a huge stirred tank. My model said NaN.

V = 1e308 m3, Q = 1e-300 m3/s: tau = V / Q overflows to inf, so X = inf / inf = NaN. With no reaction the answer is 0, and the float says 0 * inf = NaN.
```

## Wed 23 Dec, 08:30

Image: `2026-12-23-ai-eng-p11/image.png`  
Alt text: A table card listing three places where a voice job asked to run on the CPU still asked torch about a GPU under WSL: the pipeline passed no --device to the voice step; each engine's close() called is_available(), now is_initialized(); a library asks is_available() at import. The fix for the last one is PYTORCH_NVML_BASED_CUDA_CHECK=1 set before the first import.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-23-ai-eng-p11/

```text
3 places where my CPU-only voice run still opened the GPU device under WSL, with CUDA_VISIBLE_DEVICES="": no --device passed on, is_available() in close(), and is_available() again at import.

I now check the open device, not the flag.
```

## Fri 25 Dec, 08:30

Image: `2026-12-25-ai-eng-p12/image.png`  
Alt text: A table card about the audio of a narrated video: loudnorm reported a true peak of -2.0 dBTP for the mix; after the AAC encode it measures +0.9 dBTP, over the gate limit of -1; in a toy test, turning off AAC noise substitution moves the peak of left minus right from -31.4 to -66.2 dB; re-rendered and measured on the encoded file, the video is at -14.3 LUFS and -1.5 dBTP.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-25-ai-eng-p12/

```text
1 dB of headroom was not enough. loudnorm reported -2.0 dBTP for my narration; the AAC file measured +0.9 (gate limit -1).

One cause: ffmpeg's AAC noise substitution, on by default, adds noise between L and R of a mono voice. Fix: -aac_pns 0, then measure the encoded file.
```
