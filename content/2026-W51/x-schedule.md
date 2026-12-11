# X posts to schedule by hand: 2026-W51

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 14 Dec, 08:30

Image: `2026-12-14-ai-eng-p8/image.png`  
Alt text: A table card, toy example of a stirred-tank tool call: k = 0, V = 1e308 and Q = 1e-300 each pass the schema; tau = V / Q overflows to infinity; Da = k times tau is 0 times infinity, NaN; the old runner still answered ok: true.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-14-ai-eng-p8/

```text
Returning ok: true because the tool raised no exception.

k = 0, V = 1e308, Q = 1e-300 pass my schema. tau = V / Q = inf, k * tau = NaN.

My runner said ok: true. Now it checks every number in the result and returns model_error with the path of the first NaN or infinity.
```

## Tue 15 Dec, 08:30

Image: `2026-12-15-cloud-p5/image.png`  
Alt text: A table card about a GitHub Pages docs workflow: the build job runs pip install with contents: read only; the deploy job alone has pages: write and id-token: write; a pull request builds with --strict and never deploys.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-15-cloud-p5/

```text
Putting pages: write at the top of a docs workflow: every job gets it, even the one running pip install.

Mine: workflow default contents: read. Only the deploy job gets pages: write and id-token: write. A pull request builds with --strict and never deploys.
```

## Wed 16 Dec, 08:30

Image: `2026-12-16-ai-eng-p9/image.png`  
Alt text: A table card, toy example with two tools: a mock that asks for every tool in its first turn ends the agent loop in 2 turns and a buggy loop passes; a mock that asks for one pending tool per turn needs 3 turns and the buggy loop is caught.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-16-ai-eng-p9/

```text
Testing an agent loop with a mock that asks for every tool in turn one. The loop never runs a second round.

Toy run: default mock, 2 turns, a loop that ignores stop_reason passes. One pending tool per turn: 3 turns, same bug caught.
```

## Thu 17 Dec, 08:30

Image: `2026-12-17-cloud-p6/image.png`  
Alt text: A table card, toy example of a convention test that loops over a glob: with the right folder and a misspelled Sorce: line it fails; with a wrong folder name it finds 0 unit modules and passes; with a guard that asserts at least 7 modules it fails again.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-17-cloud-p6/

```text
Trusting a test that loops over a glob. Wrong folder name: 0 files found, test green.

My convention test asserts at least 7 modules. Wrong folder: "2 not greater than or equal to 7". And before merging I typed "Sorce:" once to watch it fail.
```

## Fri 18 Dec, 08:30

Image: `2026-12-18-ai-eng-p10/image.png`  
Alt text: A table card, toy example of the work check on a content calendar: a post with no work ref fails; a post whose work was merged a day after the post date fails; a post whose work id is not in the ledger fails; a post backed by work merged by its date passes.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-18-ai-eng-p10/

```text
Planning posts from topics and letting an AI agent draft them.

When my check landed, none of the 66 planned items from week 48 on had merged work behind it.

Now every post points to a ledger entry of merged work, dated on or before the post, or validation fails.
```
