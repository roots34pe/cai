"""Regression coverage for parallel and out-of-order tool-call histories."""

from copy import deepcopy

from cai.util.terminal import sanitize_message_list


def _tool_call(call_id: str, name: str) -> dict:
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": "{}"},
    }


def _assert_every_tool_result_has_a_matching_call(messages, expected_ids):
    calls = [
        call["id"]
        for message in messages
        if message.get("role") == "assistant"
        for call in message.get("tool_calls", [])
    ]
    results = [
        message["tool_call_id"]
        for message in messages
        if message.get("role") == "tool"
    ]
    assert set(calls) == set(expected_ids)
    assert set(results) == set(expected_ids)
    assert len(calls) == len(expected_ids)
    assert len(results) == len(expected_ids)


def test_scrambled_parallel_tool_results_are_retained_and_reordered():
    source = [
        {"role": "user", "content": "run three checks"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                _tool_call("call-a", "scan_a"),
                _tool_call("call-b", "scan_b"),
                _tool_call("call-c", "scan_c"),
            ],
        },
        {"role": "tool", "tool_call_id": "call-c", "content": "result c"},
        {"role": "assistant", "content": "intermediate note"},
        {"role": "tool", "tool_call_id": "call-a", "content": "result a"},
        {"role": "tool", "tool_call_id": "call-b", "content": "result b"},
        {"role": "user", "content": "summarize"},
    ]
    original = deepcopy(source)

    sanitized = sanitize_message_list(source)

    _assert_every_tool_result_has_a_matching_call(sanitized, {"call-a", "call-b", "call-c"})
    assert source == original
    assert {m.get("content") for m in sanitized if m.get("role") == "tool"} == {
        "result a", "result b", "result c"
    }


def test_long_history_with_multiple_scrambled_tool_batches_makes_forward_progress():
    messages = []
    expected_ids = set()
    for index in range(35):
        messages.append({"role": "user", "content": f"request {index}"})
        messages.append({"role": "assistant", "content": f"analysis {index}"})
    for batch in range(8):
        ids = [f"batch-{batch}-tool-{index}" for index in range(4)]
        expected_ids.update(ids)
        messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [_tool_call(call_id, f"tool_{index}") for index, call_id in enumerate(ids)],
        })
        for call_id in reversed(ids):
            messages.append({"role": "tool", "tool_call_id": call_id, "content": f"ok:{call_id}"})
        messages.append({"role": "assistant", "content": f"batch {batch} done"})

    sanitized = sanitize_message_list(messages)

    _assert_every_tool_result_has_a_matching_call(sanitized, expected_ids)
    for call_id in expected_ids:
        assert sum(
            1 for message in sanitized
            if message.get("role") == "tool" and message.get("tool_call_id") == call_id
        ) == 1
