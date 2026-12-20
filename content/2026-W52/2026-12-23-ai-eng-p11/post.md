---
date: 2026-12-23
series: ai-engineering
part: 11
title: "CPU only, checked at the device"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-24T19:00:00+07:00
sources:
  - https://github.com/pytorch/pytorch/blob/v2.11.0/torch/cuda/__init__.py
image_alt: "A table card listing three places where a voice job asked to run on the CPU still asked torch about a GPU under WSL: the pipeline passed no --device to the voice step; each engine's close() called is_available(), now is_initialized(); a library asks is_available() at import. The fix for the last one is PYTORCH_NVML_BASED_CUDA_CHECK=1 set before the first import."
status: approved
work: [nms-cpu-run-off-gpu, ecosys-lesson-cpu-device-check]
card:
  layout: table
  theme: light
  headline: "Three ways a CPU run asked for a GPU"
  rows:
    - ["Pipeline", "voice step got no --device: auto"]
    - ["close()", "is_available() -> is_initialized()"]
    - ["Import", "a library asks is_available()"]
    - ["Fix", "PYTORCH_NVML_BASED_CUDA_CHECK=1"]
  lesson: "Check CPU only at the device, not the flag."
---

## linkedin

Setting CUDA_VISIBLE_DEVICES="" and trusting that the job stays off the GPU. Mine still opened the GPU device.

After a machine crash during a GPU job, I run my video pipeline's voice step on the CPU only. Under WSL, torch.cuda.is_available() starts CUDA, and that opens the GPU device, /dev/dxg, even with that variable empty. A run asked for the CPU still asked, in three places:

1. The pipeline gave the voice step no --device, so the engine picked auto and asked.
2. Each voice engine's close() called is_available() to free the cache. It now calls is_initialized(), which never probes.
3. A library under the text-to-phoneme step asks at import time.

For the third, pull request 118 sets one more variable before the first import of torch: PYTORCH_NVML_BASED_CUDA_CHECK=1. In torch 2.11, is_available() then counts the visible devices instead of starting CUDA. With CUDA_VISIBLE_DEVICES="" that count is 0.

A correction: the pull request names device_count() as the import-time call. Reading the torch and thinc source later, that call already returns 0 with the variable empty. The call that starts CUDA is is_available(), which thinc also makes at import.

The change has 8 new tests and 3 changed ones. On the machine, one voice engine made a line on the CPU with the device closed.

A check that watches the job's processes for an open /dev/dxg stopped two runs.

The lesson: check "CPU only" at the device, not at the flag.

How do you prove a job that should run on the CPU never touches the GPU?

Part 11 of my AI Engineering notes.

#AIEngineering #PyTorch #MLOps #Python

## x

3 places where my CPU-only voice run still opened the GPU device under WSL, with CUDA_VISIBLE_DEVICES="": no --device passed on, is_available() in close(), and is_available() again at import.

I now check the open device, not the flag.

## facebook

I asked my video tool to make a voice track on the processor only, without the graphics card. It still touched the graphics card.

Three small things did it. One step forgot to pass on the setting. Another asked "is there a graphics card?" just to clean up, and on my system the question alone wakes the card. A third asked the same question the moment it loaded.

I fixed all three and now check the card directly while the job runs, instead of trusting the setting.

The lesson: check what a program does, not what you told it to do.

Part 11 of my AI Engineering notes.

## telegram

Setting CUDA_VISIBLE_DEVICES="" and trusting that the job stays off the GPU.

Under WSL, torch.cuda.is_available() starts CUDA and opens /dev/dxg, even with that variable empty. My CPU-only voice run still asked in 3 places: the pipeline passed no --device, so the engine chose auto; each engine's close() called is_available(), now is_initialized(); and a library under the text-to-phoneme step asks at import. For that one, the command sets PYTORCH_NVML_BASED_CUDA_CHECK=1 before the first torch import: in torch 2.11, is_available() then counts visible devices instead of starting CUDA, and the count is 0.

nghiep-motion-studio pull request 118 has 8 new tests and 3 changed ones. A check that watches the job's processes for an open /dev/dxg stopped two runs.

Lesson: check "CPU only" at the device, not at the flag.

Part 11 of my AI Engineering notes.

## youtube

PyTorch CPU Only: CUDA_VISIBLE_DEVICES Is Not Enough #Shorts
Three places where a CPU-only voice run under WSL still asked torch about a GPU: no --device passed on, is_available() in close(), and a library that asks at import.
The fix: is_initialized() in close(), and PYTORCH_NVML_BASED_CUDA_CHECK=1 set before the first import. Check CPU only at the device, not at the flag. Part 11 of my AI Engineering notes.
