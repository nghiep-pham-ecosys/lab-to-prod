"""Toy example: the context size of one reply from its usage block, with and without the cache fields.

The two records have the shape of the synthetic fixtures in ecosys PR 185 (.claude/hooks/tests/test_context_watch.py):
a reply that read almost all of its prompt from the cache, and one that wrote part of it to the cache.
Anthropic's prompt caching docs: total_input_tokens = cache_read_input_tokens + cache_creation_input_tokens
+ input_tokens.

Run: python context_size.py   (output: context_size.expected)
"""

INPUT_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")

replies = {
    "mostly cached": {"input_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 212_000,
                      "output_tokens": 50},
    "partly written": {"input_tokens": 10_000, "cache_creation_input_tokens": 40_000,
                       "cache_read_input_tokens": 100_000, "output_tokens": 50},
}

for name, usage in replies.items():
    context = sum(usage[k] for k in INPUT_KEYS)
    print(f"{name}: input_tokens = {usage['input_tokens']:,}, context = {context:,}")
