# X posts to schedule by hand: 2026-W50

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 07 Dec, 08:30

Image: `2026-12-07-sim-p5/image.png`  
Alt text: A table card: passes to converge a recycle loop by plain substitution against Wegstein. Purge 0.5: 34 against 5. Purge 0.2: 98 against 5. Purge 0.1: 199 against 27. No purge: no steady state, never converges.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-07-sim-p5/

```text
Raising max_iter on a recycle loop that will not converge: check the purge first.

Plain substitution: 98 passes at 20% purge, 199 at 10%. Wegstein: 5 and 27.

With no purge, the recycle gains 10 mol/s every pass. No limit fixes a loop with no steady state.
```

## Tue 08 Dec, 08:30

Image: `2026-12-08-ai-eng-p5/image.png`  
Alt text: A table card, toy example of a CSTR tool call: flow 0.004 m3/s is accepted with conversion 0.8333; volume -2 is rejected with the path $.volume; flow typed as 4 litres per second is accepted too, with conversion 0.0050.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-08-ai-eng-p5/

```text
Writing "volume: number" in a tool schema and trusting the validator. Mine rejects volume -2 with "$.volume: must be > 0".

It accepts a flow of 4 meant as L/s instead of 0.004 m3/s. Conversion drops from 0.83 to 0.005. No error.

The unit has to be in the description.
```

## Wed 09 Dec, 08:30

Image: `2026-12-09-ai-eng-p6/image.png`  
Alt text: A table card: how an MCP server reports failed tool calls. An unknown tool is a protocol error, JSON-RPC -32602. Invalid input, a model error and an unconverged loop are tool results with isError true, which the model can read and fix.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-09-ai-eng-p6/

```text
Raising an exception for every bad call in a Python SDK 2.x low-level MCP tool handler: the client gets a protocol error.

Fixable failures (bad input, logic errors) belong in isError results the model can read.

5 of my 25 eval cases now expect an error, not a number.
```

## Thu 10 Dec, 08:30

Image: `2026-12-10-cloud-p4/image.png`  
Alt text: A table card: the LinkedIn PDF document publisher passed 3 tests with a fake HTTP client; live, 2 of 2 document posts were published and 0 of 2 first comments were accepted, an item the pull request had listed as unverified.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-10-cloud-p4/

```text
Calling an API integration done when only a fake HTTP client has tested it.

My LinkedIn PDF publisher: 3 tests passed. Live: 2 of 2 document posts published, 0 of 2 first comments accepted.

The PR had listed that comment as unverified. Read the first live run against that list.
```

## Fri 11 Dec, 08:30

Image: `2026-12-11-ai-eng-p7/image.png`  
Alt text: A table card, toy example with made-up token counts and a $0.004 cap: checked after each call, the agent ran 5 calls and spent $0.005224, over the cap; checked before each call with a max_tokens output ceiling of $0.000512, it ran 4 calls and spent $0.003924. The $0.50 per million output token price is for prompts up to 100,000 tokens.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-11-ai-eng-p7/

```text
Checking an agent's spend after each call. The call that broke the cap is already paid.

Check before: spent + max_tokens x output price > cap, then stop.

Toy run, $0.004 cap: after-check 5 calls, $0.005224. Before-check 4 calls, $0.003924.
```
