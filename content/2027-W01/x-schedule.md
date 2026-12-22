# X posts to schedule by hand: 2027-W01

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 04 Jan, 08:30

Image: `2027-01-04-sim-p7/image.png`  
Alt text: A table card about sizing a vertical flash drum by the Souders-Brown velocity: doubling the vapour from 2.5 to 5 mol/s at 330 K and 2 bar keeps the allowed velocity at 1.03 m/s; the diameter grows from 0.206 m to 0.291 m, 1.414 times; at a fixed height-to-diameter ratio of 4 the volume grows from 0.0274 to 0.0775 m3, 2.83 times.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-04-sim-p7/

```text
1.41, not 2: how much wider a flash drum gets when its vapour flow doubles.

Souders-Brown caps the vapour velocity, so the area follows the flow and D its square root: 0.206 m, then 0.291 m. At a fixed H/D the volume still grows 2.83 times.
```

## Wed 06 Jan, 08:30

Image: `2027-01-06-ai-eng-p14/image.png`  
Alt text: A stat card, toy example: input_tokens is 3 on a reply whose prompt was 212,003 tokens, 212,000 of them read from the cache. The lesson line: context = cache read + cache creation + input_tokens.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-06-ai-eng-p14/

```text
3 input_tokens on a reply that re-read 212,000 tokens from the prompt cache (toy example).

With caching, input_tokens counts only what comes after the last cache breakpoint. Context = cache read + cache creation + input_tokens. My context warning sums all three.
```

## Fri 08 Jan, 08:30

Image: `2027-01-08-cloud-p9/image.png`  
Alt text: A code card, toy example in bash: fail is a command that exits 2 and writes nothing to stdout. fail > log; cat log exits 0. fail > log && cat log exits 2. fail > log; rc=$?; cat log; exit $rc exits 2. fail | cat exits 0, and with set -o pipefail it exits 2. Lesson: a ; list or a pipe exits with its last command's status.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-08-cloud-p9/

```text
0 was the exit status of a merge call that merged nothing.

merge org/repo 12 > log; cat log: the tool failed with a usage error (exit 2), then cat printed the empty log and exited 0. A ; line reports its last command's status. Now the line must end on the verdict.
```
