<!-- X post for 2026-12-16. Schedule on x.com for Wed 16 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example with two tools: a mock that asks for every tool in its first turn ends the agent loop in 2 turns and a buggy loop passes; a mock that asks for one pending tool per turn needs 3 turns and the buggy loop is caught.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-16-ai-eng-p9/
-->

Testing an agent loop with a mock that asks for every tool in turn one. The loop never runs a second round.

Toy run: default mock, 2 turns, a loop that ignores stop_reason passes. One pending tool per turn: 3 turns, same bug caught.
