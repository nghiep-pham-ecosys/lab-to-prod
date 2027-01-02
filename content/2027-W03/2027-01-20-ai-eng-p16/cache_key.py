"""Toy example: give one scene its own voice seed without making every other scene again.

A small rewrite of the idea of nghiep-motion-studio PR 165 (src/motion_studio/narrate.py): the file name of a narration
line is a hash of everything that shapes its sound, and a scene may now carry its own voice seed.
Each scene here has one line; in the real tool a seed retakes every line of its scene.
No voice model runs: the script only counts which scenes would need a new file.

Run: python cache_key.py   (output: cache_key.expected)
"""

import hashlib
import json

ENGINE_SEED = 1234
SCENES = {"a": "The first line.", "b": "The second line.", "c": "The third line."}


def digest(parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def old_key(text):
    return digest([f"voice-1;seed={ENGINE_SEED}", text])


def key_with_new_field(text, voice_seed=None):
    """The trap: the optional field is always part of the hash, also when nobody set it."""
    return digest([f"voice-1;seed={ENGINE_SEED}", text, voice_seed])


def key_with_seed_in_place(text, voice_seed=None):
    """The fix: the scene's own seed takes the place of the engine's seed."""
    seed = ENGINE_SEED if voice_seed is None else voice_seed
    return digest([f"voice-1;seed={seed}", text])


cache = {old_key(text) for text in SCENES.values()}


def made_again(key, seeds):
    return [name for name, text in SCENES.items() if key(text, seeds.get(name)) not in cache]


for label, key in (("new field in the hash", key_with_new_field), ("seed in its old place", key_with_seed_in_place)):
    print(f"{label}, no scene has a seed:   {len(made_again(key, {}))} of {len(SCENES)} made again")
    print(f"{label}, scene b has seed 1237: {len(made_again(key, {'b': 1237}))} of {len(SCENES)} made again")
