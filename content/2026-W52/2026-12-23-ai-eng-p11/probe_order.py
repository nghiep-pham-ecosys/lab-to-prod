"""A library that asks for a GPU at import time sees the environment of that moment. Toy example, written fresh.

nghiep-motion-studio PR #118 found three places where a run asked for the CPU still asked torch about a GPU
(under WSL that question opens the GPU device /dev/dxg):
  1. the pipeline's voice step got no --device, so the engine picked auto and asked;
  2. each engine's close() called torch.cuda.is_available() to free the cache;
  3. a library under the text-to-phoneme step asks when it is imported. The PR names device_count(); in torch 2.11
     that returns 0 with CUDA_VISIBLE_DEVICES empty, and the call that starts CUDA is is_available(), which thinc
     also makes at import (through torch.cuda.amp.common.amp_definitely_not_available()).

No torch here and no GPU. fake_torch only counts the questions and records the environment each one saw, so the
script shows the two ideas of the fix, not what torch does inside:
  - close() asks is_initialized(), which never probes, instead of is_available();
  - the environment is set before the first import, because a library may ask at import time:
        CUDA_VISIBLE_DEVICES=""
        PYTORCH_NVML_BASED_CUDA_CHECK=1
    With the second one, torch 2.11's is_available() counts visible devices instead of starting CUDA.

Run (Python 3.12, stdlib only):  python probe_order.py
"""

import os
import sys
import types

CPU_ENV = {"CUDA_VISIBLE_DEVICES": "", "PYTORCH_NVML_BASED_CUDA_CHECK": "1"}  # as in cpuonly.py of PR #118
probes = []


def probe(name):
    probes.append((name, os.environ.get("CUDA_VISIBLE_DEVICES"), os.environ.get("PYTORCH_NVML_BASED_CUDA_CHECK")))
    return 0


fake_torch = types.SimpleNamespace(cuda=types.SimpleNamespace(
    is_available=lambda: probe("is_available") > 0,
    device_count=lambda: probe("device_count"),
    is_initialized=lambda: False,  # reads a flag, asks nothing
))


def import_library():
    """Stands in for a library that calls device_count() and is_available() at import time."""
    sys.modules.pop("fake_library", None)
    fake_torch.cuda.device_count()
    fake_torch.cuda.is_available()
    sys.modules["fake_library"] = types.ModuleType("fake_library")


def close_old():
    if fake_torch.cuda.is_available():
        pass  # empty_cache()


def close_new():
    if fake_torch.cuda.is_initialized():
        pass  # empty_cache()


for key in CPU_ENV:
    os.environ.pop(key, None)

print("before: import, then set the environment, then close() with is_available()")
import_library()
os.environ.update(CPU_ENV)
close_old()
for p in probes:
    print("  probe", p)

probes.clear()
for key in CPU_ENV:
    os.environ.pop(key, None)

print("after: set the environment first, then import, then close() with is_initialized()")
os.environ.update(CPU_ENV)
import_library()
close_new()
for p in probes:
    print("  probe", p)
print("probes in close():", len(probes) - 2)
