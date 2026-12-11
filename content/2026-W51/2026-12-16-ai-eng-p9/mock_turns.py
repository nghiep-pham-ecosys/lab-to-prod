"""A mock that calls every tool in turn one cannot test an agent loop. Toy example, written fresh for this note.

It copies the idea of the multi_step mode added to the course mock in claude-for-everyone-vi (commit 81d3b15):
by default the mock asks for every tool in its first turn and answers once it sees tool results; with
multi_step=True it asks for ONE tool that has no result yet per turn, in the order of `tools`, and answers when
every tool has a result. The real tests check the same counts: 2 turns and [["tra_aqi", "tra_gio"]] by default,
3 turns and [["tra_aqi"], ["tra_gio"]] in multi-step mode.

buggy_agent() is a made-up loop with a common bug: it handles one round of tool calls, then treats the next
reply as the final answer without checking stop_reason.

Run (Python 3.12, stdlib only):  python mock_turns.py
"""

TOOLS = ["air_quality", "local_time"]


def mock_reply(messages, multi_step):
    called = [name for m in messages if m["role"] == "assistant" for name in m.get("tool_use", [])]
    todo = [t for t in TOOLS if t not in called]
    if multi_step and todo:
        return {"stop_reason": "tool_use", "tool_use": todo[:1]}
    if not called:
        return {"stop_reason": "tool_use", "tool_use": list(TOOLS)}
    return {"stop_reason": "end_turn", "text": "answer from " + ", ".join(called)}


def agent(multi_step, max_turns=10):
    messages, rounds = [{"role": "user"}], []
    for turn in range(1, max_turns + 1):
        reply = mock_reply(messages, multi_step)
        if reply["stop_reason"] != "tool_use":
            return turn, rounds, reply["stop_reason"]
        rounds.append(reply["tool_use"])
        messages += [{"role": "assistant", **reply}, {"role": "user", "tool_result": reply["tool_use"]}]
    raise RuntimeError("no end_turn")


def buggy_agent(multi_step):
    messages = [{"role": "user"}]
    reply = mock_reply(messages, multi_step)
    messages += [{"role": "assistant", **reply}, {"role": "user", "tool_result": reply["tool_use"]}]
    final = mock_reply(messages, multi_step)  # bug: no check of stop_reason, no second round
    return final["stop_reason"]


for multi_step in (False, True):
    turns, rounds, stop = agent(multi_step)
    print(f"multi_step={multi_step!s:5}  loop: {turns} turns, tool rounds {rounds}, ends with {stop}")
    print(f"multi_step={multi_step!s:5}  buggy loop returns a reply with stop_reason={buggy_agent(multi_step)}")
