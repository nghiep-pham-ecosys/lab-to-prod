<!-- X post for 2027-01-06. Schedule on x.com for Wed 06 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A stat card, toy example: input_tokens is 3 on a reply whose prompt was 212,003 tokens, 212,000 of them read from the cache. The lesson line: context = cache read + cache creation + input_tokens.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-06-ai-eng-p14/
-->

3 input_tokens on a reply that re-read 212,000 tokens from the prompt cache (toy example).

With caching, input_tokens counts only what comes after the last cache breakpoint. Context = cache read + cache creation + input_tokens. My context warning sums all three.
