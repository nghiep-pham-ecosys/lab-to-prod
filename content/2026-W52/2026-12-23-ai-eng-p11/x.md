<!-- X post for 2026-12-23. Schedule on x.com for Wed 23 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card listing three places where a voice job asked to run on the CPU still asked torch about a GPU under WSL: the pipeline passed no --device to the voice step; each engine's close() called is_available(), now is_initialized(); a library asks is_available() at import. The fix for the last one is PYTORCH_NVML_BASED_CUDA_CHECK=1 set before the first import.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-23-ai-eng-p11/
-->

3 places where my CPU-only voice run still opened the GPU device under WSL, with CUDA_VISIBLE_DEVICES="": no --device passed on, is_available() in close(), and is_available() again at import.

I now check the open device, not the flag.
