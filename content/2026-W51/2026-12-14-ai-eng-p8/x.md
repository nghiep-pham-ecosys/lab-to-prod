<!-- X post for 2026-12-14. Schedule on x.com for Mon 14 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example of a stirred-tank tool call: k = 0, V = 1e308 and Q = 1e-300 each pass the schema; tau = V / Q overflows to infinity; Da = k times tau is 0 times infinity, NaN; the old runner still answered ok: true.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-14-ai-eng-p8/
-->

Returning ok: true because the tool raised no exception.

k = 0, V = 1e308, Q = 1e-300 pass my schema. tau = V / Q = inf, k * tau = NaN.

My runner said ok: true. Now it checks every number in the result and returns model_error with the path of the first NaN or infinity.
