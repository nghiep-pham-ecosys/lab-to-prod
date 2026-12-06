---
date: 2026-12-09
series: ai-engineering
part: 6
title: "Two kinds of MCP tool errors"
channels: [linkedin, facebook, telegram, x_manual, youtube]
short_publish_at: 2026-12-10T19:00:00+07:00
sources:
  - https://modelcontextprotocol.io/specification/2025-11-25/server/tools
image_alt: "A table card: how an MCP server reports failed tool calls. An unknown tool is a protocol error, JSON-RPC -32602. Invalid input, a model error and an unconverged loop are tool results with isError true, which the model can read and fix."
status: approved
work: [psl-mcp-server, psl-evals-25]
card:
  layout: table
  theme: dark
  headline: "Let the model see the fixable errors"
  rows:
    - ["Unknown tool", "protocol error -32602"]
    - ["Invalid input", "result, isError true"]
    - ["Model error", "result, isError true"]
    - ["No convergence", "result, isError true"]
  lesson: "Return fixable failures as tool results."
---

## linkedin

Raising an exception for every bad call in a low-level MCP tool handler. The model then gets a protocol error, and the MCP specification says those are less likely to end in a fix.

Last month I put an MCP server around the tool runner of process-sim-lab, my process simulation library. It lists every tool with its JSON schema and hands each call to the runner.

The specification has two error paths. A protocol error is a JSON-RPC error, for problems like an unknown tool. A tool execution error is a normal result with isError set, for invalid input and business logic failures. Clients should pass those to the model so it can correct the call.

So my server splits them:

unknown tool name: protocol error -32602, with the known tool names attached
missing field or negative volume: result with isError, and the path of each bad field
heat exchanger temperature cross, or a recycle loop that did not converge: result with isError

Then the evaluation set grew from 11 to 25 cases. 5 of the new ones expect a structured error instead of a number: one unknown tool, one invalid input, two model errors, one convergence error. 25/25 pass.

The limits: the 25 cases call the runner directly. Only the client tests go through the MCP server. Not tested here: whether a model actually recovers from these errors.

The lesson: decide which failures a model can fix, return them as tool results, and test them like answers.

When a tool call fails in your agents, does the model see the error, and does it recover?

Part 6 of my AI Engineering notes.

#MCP #AIEngineering #AIAgents #LLM

## x

Raising an exception for every bad call in a low-level MCP tool handler.

The spec has two paths: protocol errors (unknown tool, -32602) and tool results with isError (bad input, logic failures) that the model can fix.

5 of my 25 eval cases now expect an error, not a number.

## facebook

An AI model can call tools, like a calculator. Sometimes it calls them wrong.

The standard I build on, MCP, has two ways to report that. If the model asks for a tool that does not exist, it gets a protocol error. If it fills in a tool wrongly, it gets a normal reply marked as an error, with the reason, so it can try again.

I built my server that way, and 5 of my 25 test cases now check that a wrong call gets the right error type from my tool runner.

The lesson: an error the model can read is part of the answer. Test it.

Part 6 of my AI Engineering notes.

## telegram

Raising an exception for every bad call in a low-level MCP tool handler sends the model a protocol error.

The MCP specification has two error paths: protocol errors (JSON-RPC, for example an unknown tool, -32602) and tool execution errors, returned as a result with isError true, for invalid input and business logic failures. Clients should pass the second kind to the model so it can correct the call.

My MCP server around the process-sim-lab tool runner follows that split. The evaluation set grew from 11 to 25 cases; 5 expect a structured error (unknown tool, invalid input, two model errors, no convergence). 25/25 pass. The cases call the runner directly; only the client tests go through the server.

Lesson: return fixable failures as tool results, and test them like answers.

Part 6 of my AI Engineering notes.

## youtube

MCP Tool Errors: Protocol Error or isError Result #Shorts
How an MCP server should report a failed tool call: an unknown tool as a JSON-RPC protocol error, bad input or a failed computation as a tool result with isError.
Five of 25 evaluation cases check the error path. Part 6 of my AI Engineering notes.
