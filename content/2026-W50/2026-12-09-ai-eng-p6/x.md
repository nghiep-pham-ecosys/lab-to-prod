<!-- X post for 2026-12-09. Schedule on x.com for Wed 09 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card: how an MCP server reports failed tool calls. An unknown tool is a protocol error, JSON-RPC -32602. Invalid input, a model error and an unconverged loop are tool results with isError true, which the model can read and fix.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-09-ai-eng-p6/
-->

Raising an exception for every bad call in a low-level MCP tool handler.

The spec has two paths: protocol errors (unknown tool, -32602) and tool results with isError (bad input, logic failures) that the model can fix.

5 of my 25 eval cases now expect an error, not a number.
