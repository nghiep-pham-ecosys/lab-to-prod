<!-- X post for 2026-12-08. Schedule on x.com for Tue 08 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example of a CSTR tool call: flow 0.004 m3/s is accepted with conversion 0.8333; volume -2 is rejected with the path $.volume; flow typed as 4 litres per second is accepted too, with conversion 0.0050.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-08-ai-eng-p5/
-->

Writing "volume: number" in a tool schema and trusting the validator. Mine rejects volume -2 with "$.volume: must be > 0".

It accepts a flow of 4 meant as L/s instead of 0.004 m3/s. Conversion drops from 0.83 to 0.005. No error.

The unit has to be in the description.
