<!-- X post for 2026-12-09. Schedule on x.com for Wed 09 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card: how an MCP server reports failed tool calls. An unknown tool is a protocol error, JSON-RPC -32602. Invalid input, a model error and an unconverged loop are tool results with isError true, which the model can read and fix.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-09-ai-eng-p6/
-->

Raising an exception for every bad call in a Python SDK 2.x low-level MCP tool handler: the client gets a protocol error.

Fixable failures (bad input, logic errors) belong in isError results the model can read.

5 of my 25 eval cases now expect an error, not a number.
