"""Where each failed tool call lands in MCP: a protocol error or a tool result with isError.

Toy example, written fresh for this note. It follows the split in process-sim-lab PR #36
(src/process_sim_lab/mcp_server.py) and in the MCP specification, "Server features: Tools",
Error Handling: an unknown tool is a JSON-RPC protocol error (-32602, invalid params); input
validation and business logic errors are tool results with isError true, so the model can read
them and correct the call.

The five calls are the five error-path cases of the evaluation set in PR #37 (cases 21 to 25),
reduced to the error type the runner returns for each.

Run (Python 3.12, stdlib only):  python error_split.py
"""

INVALID_PARAMS = -32602   # JSON-RPC 2.0 "Invalid params"


def to_mcp(runner_output):
    """Map the runner's JSON to what an MCP client receives."""
    if runner_output["ok"]:
        return {"result": {"structuredContent": runner_output, "isError": False}}
    if runner_output["error"]["type"] == "unknown_tool":
        return {"error": {"code": INVALID_PARAMS, "message": runner_output["error"]["message"]}}
    return {"result": {"structuredContent": runner_output, "isError": True}}


cases = {
    "21 unknown tool": "unknown_tool",
    "22 missing field, negative volume": "invalid_input",
    "23 exchanger temperature cross": "model_error",
    "24 reflux given twice": "model_error",
    "25 loop not converged in 100 passes": "convergence_error",
}
for label, kind in cases.items():
    reply = to_mcp({"ok": False, "tool": "t", "error": {"type": kind, "message": kind}})
    where = f"protocol error {reply['error']['code']}" if "error" in reply else "tool result, isError true"
    print(f"{label:37} {kind:18} -> {where}")
