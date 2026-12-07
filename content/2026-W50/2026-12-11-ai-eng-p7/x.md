<!-- X post for 2026-12-11. Schedule on x.com for Fri 11 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example with made-up token counts and a $0.004 cap: checked after each call, the agent ran 5 calls and spent $0.005224, over the cap; checked before each call with a max_tokens output ceiling of $0.000512, it ran 4 calls and spent $0.003924. The $0.50 per million output token price is for prompts up to 100,000 tokens.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-11-ai-eng-p7/
-->

Checking an agent's spend after each call. The call that broke the cap is already paid.

Check before: spent + max_tokens x output price > cap, then stop.

Toy run, $0.004 cap: after-check 5 calls, $0.005224. Before-check 4 calls, $0.003924.
